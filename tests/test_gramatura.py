"""O assistente usa as capacidades da fila e mantém o peso fora do trabalho."""

import unittest
from pathlib import Path
from unittest.mock import patch

import impressora as imp
from app.controllers.controle import Controle
from app.models.gramatura import qualidades, sugerir, validar_peso
from app.models.preferencias import PADRAO, iniciais


class Gramatura(unittest.TestCase):
    def setUp(self):
        self.cap = imp.obter(imp._legada(), True)
        self.atual = dict(self.cap.atuais, Duplex="DuplexNoTumble", Ink="MONO", Brightness="8")

    def test_papel_comum(self):
        for peso in ("64", "75", "83", "90"):
            self.assertEqual(sugerir(self.cap, self.atual, peso, "PLAIN", "NORMAL"), self.atual)
        for peso in ("63", "91", "120", "180"):
            with self.assertRaisesRegex(ValueError, "64 a 90"):
                sugerir(self.cap, self.atual, peso, "PLAIN", "HIGH")
        self.assertEqual(self.atual["MediaType"], "PLAIN_NORMAL")

    def test_entrada_invalida(self):
        for valor in ("", "0", "075", "-90", "1.2", "75g", "１２", "1000", "7" * 5000, None):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                validar_peso(valor, "PMPHOTO")

    def test_qualidades_da_fila(self):
        self.assertEqual(qualidades(self.cap.opcoes, "PLAIN"), ["HIGH", "NORMAL"])
        with self.assertRaises(ValueError):
            sugerir(self.cap, self.atual, "75", "PLAIN", "DRAFT")
        self.cap.opcoes["MediaType"] = ["PLAIN_DRAFT"]
        self.cap.ipp = True
        self.assertEqual(qualidades(self.cap.opcoes, "PLAIN"), ["DRAFT"])
        self.assertEqual(
            sugerir(self.cap, self.atual, "80", "PLAIN", "DRAFT")["MediaType"], "PLAIN_DRAFT"
        )

    def test_envelope(self):
        for peso in ("75", "100"):
            d = sugerir(self.cap, self.atual, peso, "ENV", "NORMAL")
            self.assertEqual((d["Duplex"], d["PageSize"]), ("None", "ENV10"))
            self.assertEqual(sugerir(self.cap, d, "75", "PLAIN", "NORMAL")["PageSize"], "A4")
        for peso in ("74", "101"):
            with self.assertRaisesRegex(ValueError, "75 a 100"):
                sugerir(self.cap, self.atual, peso, "ENV", "HIGH")
        self.cap.opcoes["PageSize"].remove("ENV10")
        with self.assertRaises(ValueError):
            sugerir(self.cap, self.atual, "90", "ENV", "HIGH")

    def test_margens_verso_e_restricoes(self):
        dados = dict(self.atual, PageSize="TA4")
        foto = sugerir(self.cap, dados, "180", "LCPP", "DRAFT")
        self.assertEqual(foto, dict(dados, MediaType="LCPP_DRAFT", Duplex="None"))
        self.assertEqual(sugerir(self.cap, foto, "75", "PLAIN", "HIGH")["PageSize"], "A4")
        d = sugerir(self.cap, dict(self.atual, PageSize="A6"), "90", "PLAIN", "HIGH")
        self.assertEqual(d["Duplex"], "None")
        self.cap.regras = [("PageSize", "TA4", "MediaType", "LCPP_DRAFT")]
        with self.assertRaises(ValueError):
            sugerir(self.cap, dados, "180", "LCPP", "DRAFT")

    def test_perfil_novo_e_legado(self):
        perfil = iniciais()["Documento normal"]
        del perfil["gramatura"]
        self.assertEqual(self.cap.perfil(perfil)[1]["gramatura"], "")
        with self.assertRaises(ValueError):
            self.cap.perfil(dict(perfil, gramatura="120"))
        c = Controle(True)
        self.addCleanup(c.fechar)
        c.repo.salvar("Minha folha", dict(perfil, gramatura="80"))
        arquivo = Path(c.temp.name) / "perfil.json"
        c.repo.exportar("Minha folha", arquivo)
        _, dados = c.repo.importar(arquivo)
        self.assertEqual(self.cap.perfil(dados)[1]["gramatura"], "80")

    def test_memoria_por_fila_e_tipo(self):
        c = Controle(True)
        self.addCleanup(c.fechar)
        resultado = c.buscar(None)
        legado = dict(PADRAO, copias="2")
        del legado["gramatura"]
        c.repo.definir("layout/" + c.fila.nome, legado)
        c.selecionar(resultado)
        self.assertEqual(c.layout, dict(PADRAO, copias="2"))
        c.salvo(self.atual, dict(c.layout, gramatura="75"))
        c.selecionar(resultado)
        self.assertEqual(c.layout["gramatura"], "75")
        c.cap.atuais = dict(self.atual, MediaType="LCPP_HIGH")
        c.selecionar(resultado)
        self.assertEqual(c.layout["gramatura"], "")
        self.assertEqual(c.layout["copias"], "2")

    def test_sem_argumento_de_gramatura(self):
        with (
            patch.object(imp, "obter", return_value=self.cap),
            patch.object(imp, "executar") as cmd,
        ):
            imp.imprimir(self.atual, imp.TESTE, layout=PADRAO)
            original = cmd.call_args
            imp.imprimir(self.atual, imp.TESTE, layout=dict(PADRAO, gramatura="75"))
            self.assertEqual(original, cmd.call_args)
