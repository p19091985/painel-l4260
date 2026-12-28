"""Testes sem gravações no CUPS e sem comunicação física."""

import plistlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.services import estado_ipp as ipp
from app.services import testes_pdf as pdf


class TestesIPP(unittest.TestCase):
    def test_destino_associado_por_host(self):
        uri = "socket://impressora.example:9100"
        outras = ["ipp://outra.example/fila", "ipps://impressora.example/ipp"]
        self.assertEqual(ipp.destino_ipp(uri, outras), outras[1])
        self.assertEqual(ipp.destino_ipp(uri), "ipp://impressora.example:631/ipp/print")
        self.assertEqual(ipp.destino_ipp("implicitclass://fila"), "")
        self.assertEqual(ipp.destino_ipp("usb://EPSON/Modelo"), "")
        self.assertEqual(ipp.destino_ipp("ipp://nome@impressora.example"), "")

    @patch("app.services.estado_ipp.subprocess.run")
    def test_leitura(self, executar):
        dados = {
            "printer-state": 3,
            "marker-names": ["Cyan ink", "Black ink"],
            "marker-levels": [50, -3],
            "printer-impressions-completed": 0,
            "printer-state-reasons": ["none"],
            "printer-firmware-string-version": "teste",
        }
        executar.return_value.stdout = plistlib.dumps(
            {"Tests": [{"Successful": True, "ResponseAttributes": [{}, dados]}]}
        )
        estado = ipp.consultar("ipp://impressora.example/ipp/print")
        self.assertEqual(estado.niveis, (("Ciano", 50),))
        self.assertEqual(estado.contadores, (("Impressões", 0),))
        self.assertEqual(estado.avisos, ())
        self.assertEqual(estado.firmware, "teste")
        self.assertIn("OPERATION Get-Printer-Attributes", ipp.CONSULTA.read_text())
        self.assertEqual(ipp.CONSULTA.read_text().count("OPERATION"), 1)
        self.assertIn("timeout", executar.call_args.kwargs)

    def test_sem_opcionais(self):
        estado = ipp.interpretar(
            {"printer-state": 5, "printer-state-reasons": "media-empty-error"}
        )
        self.assertEqual(estado.avisos, ("Sem papel",))
        self.assertFalse(estado.contadores or estado.niveis or estado.firmware)

    @patch("app.services.estado_ipp.subprocess.run")
    def test_desligada(self, executar):
        executar.side_effect = subprocess.TimeoutExpired("ipptool", 7)
        with self.assertRaisesRegex(RuntimeError, "Sem resposta"):
            ipp.consultar("ipp://impressora.example/")
        with self.assertRaises(ValueError):
            ipp.consultar("socket://impressora.example/")
        executar.assert_called_once()


class TestesGraficos(unittest.TestCase):
    def test_renderizar_todas_as_paginas(self):
        with tempfile.TemporaryDirectory() as d:
            for codigo in pdf.TESTES:
                with self.subTest(codigo=codigo):
                    arquivo = pdf.gerar(codigo, Path(d) / "saida.pdf")
                    if codigo == "original":
                        self.assertEqual(
                            arquivo.read_bytes(), pdf.ORIGINAL.read_bytes()
                        )
                    for pagina in range(1, 3 if codigo == "duplex" else 2):
                        imagem = pdf.visualizar(arquivo, pagina, pixels=420)
                        self.assertAlmostEqual(
                            imagem.width / imagem.height, 210 / 297, places=2
                        )
                        self.assertLess(imagem.convert("L").getextrema()[0], 100)

    def test_proteger_original(self):
        with self.assertRaises(ValueError):
            pdf.gerar("cor", pdf.ORIGINAL)


class TestesPerfis(unittest.TestCase):
    def setUp(self):
        from app.repositories.perfis import Repositorio

        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.raiz = Path(self.pasta.name)
        self.repo = Repositorio(self.raiz / "perfis.db")
        self.addCleanup(self.repo.fechar)

    def test_criar_editar_duplicar_excluir(self):
        iniciais = {"Teste": {"Ink": "COLOR"}}
        self.repo.iniciar(iniciais)
        self.repo.salvar("Cópia", self.repo.abrir("Teste"))
        with self.assertRaises(ValueError):
            self.repo.salvar("Teste", {"Ink": "MONO"}, "Cópia")
        self.repo.salvar("Documento", {"Ink": "MONO"}, "Cópia")
        self.repo.excluir("Teste")
        self.repo.iniciar(iniciais)
        self.assertEqual(self.repo.nomes(), ["Documento"])
        self.assertEqual(self.repo.abrir("Documento"), {"Ink": "MONO"})

    def test_json(self):
        perfil = ("Novo", {"PageSize": "A4"})
        arq = self.raiz / "perfil.json"
        self.repo.salvar(*perfil)
        self.repo.exportar("Novo", arq)
        self.assertEqual(self.repo.importar(arq), perfil)
        for dados in ("{}", '{"versao":1,"nome":"X","opcoes":[]}', "[" * 70000):
            arq.write_text(dados)
            with self.assertRaises(ValueError):
                self.repo.importar(arq)

    def test_reabrir(self):
        from app.repositories.perfis import Repositorio

        self.repo.definir("preferencias", {"Ink": "MONO"})
        self.repo.registrar("Fila", 20, "Enviado")
        outro = Repositorio(self.raiz / "perfis.db")
        self.addCleanup(outro.fechar)
        self.assertEqual(outro.historico("Fila")[0][1:], (20, "Enviado"))
        self.assertEqual(outro.ler("preferencias"), {"Ink": "MONO"})
        self.assertEqual(outro.historico("Outra"), [])
