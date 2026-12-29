"""Economia local de PDFs, sem gerar trabalho no CUPS."""

import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pikepdf
from reportlab.pdfgen.canvas import Canvas

import impressora as imp
from app.controllers.controle import Controle
from app.drivers import ipp
from app.models.gramatura import niveis_painel, sugerir
from app.models.preferencias import PADRAO, Capacidades, iniciais
from app.services.documento import dimensionar
from app.services.testes_pdf import visualizar


class Economia(unittest.TestCase):
    def setUp(self):
        self.cap = imp.obter(imp._legada(), True)
        self.eco = dict(PADRAO, economia="1")

    def test_exige_a4_comum_e_normal(self):
        op = self.cap.opcoes
        self.assertIn("ECO", niveis_painel(op, "PLAIN", "A4"))
        for tipo, tamanho in (("PLAIN", "TA4"), ("PLAIN", "Letter"), ("PMPHOTO", "A4")):
            self.assertNotIn("ECO", niveis_painel(op, tipo, tamanho))
        self.assertIn("DRAFT", niveis_painel(op, "PMPHOTO", "A4"))
        op["MediaType"].remove("PLAIN_NORMAL")
        self.assertNotIn("ECO", niveis_painel(op, "PLAIN", "A4"))

    def test_assistente_e_perfis(self):
        conf = dict(self.cap.atuais, MediaType="PLAIN_HIGH", Ink="MONO", Duplex="DuplexTumble")
        proposta = sugerir(self.cap, conf, "75", "PLAIN", "ECO")
        self.assertEqual(proposta, dict(conf, MediaType="PLAIN_NORMAL"))
        with self.assertRaises(ValueError):
            sugerir(self.cap, conf, "180", "LCPP", "ECO")
        antigo = iniciais()["Documento normal"]
        del antigo["economia"]
        self.assertEqual(self.cap.perfil(antigo)[1]["economia"], "0")
        perfil = dict(antigo, economia="1")
        self.assertEqual(self.cap.perfil(perfil)[1], self.eco)
        for troca in (dict(PageSize="A5"), dict(MediaType="PMPHOTO_NORMAL"), dict(economia="2")):
            with self.assertRaises(ValueError):
                self.cap.perfil({**perfil, **troca})

    def test_persistencia_e_alteracao_externa(self):
        c = Controle(True)
        self.addCleanup(c.fechar)
        resultado = c.buscar(None)
        c.selecionar(resultado)
        c.salvo(self.cap.atuais, self.eco)
        c.selecionar(resultado)
        self.assertEqual(c.layout["economia"], "1")
        c.cap.atuais = dict(c.cap.atuais, PageSize="A5")
        c.selecionar(resultado)
        self.assertEqual(c.layout["economia"], "0")

    def test_copia_mais_clara_vetorial(self):
        with TemporaryDirectory() as pasta:
            original = Path(pasta) / "paginas.pdf"
            c = Canvas(str(original), pagesize=(200, 300))
            for angulo in (0, 90):
                c.setPageRotation(angulo)
                c.rect(40, 40, 100, 100, fill=1)
                c.drawString(50, 160, "Exemplo")
                c.showPage()
            c.save()
            conteudo = original.read_bytes()
            for escala in ("100", "80"):
                layout = dict(self.eco, ajuste="Escala personalizada", escala=escala)
                with dimensionar(original, layout) as copia:
                    self.assertNotEqual(copia, original)
                    for n in (1, 2):
                        antes = visualizar(original, n, 300)
                        depois = visualizar(copia, n, 300)
                        self.assertEqual(antes.size, depois.size)
                        self.assertEqual(antes.getextrema()[0], (0, 255))
                        minimo, maximo = depois.getextrema()[0]
                        self.assertTrue(40 <= minimo <= 50)
                        self.assertEqual(maximo, 255)
                    with pikepdf.open(copia) as doc, pikepdf.open(original) as fonte:
                        self.assertEqual(len(doc.pages), 2)
                        for a, b in zip(doc.pages, fonte.pages):
                            self.assertEqual(list(a.mediabox), list(b.mediabox))
                            self.assertEqual(a.obj.Rotate, b.obj.Rotate)
                    texto = subprocess.check_output(["pdftotext", str(copia), "-"])
                    self.assertEqual(texto.count(b"Exemplo"), 2)
                self.assertFalse(copia.exists())
            self.assertEqual(original.read_bytes(), conteudo)

    @patch("impressora.executar")
    def test_comando_e_testes_originais(self, executar):
        with patch.object(imp, "obter", return_value=self.cap):
            imp.imprimir(self.cap.atuais, imp.TESTE, layout=self.eco)
            args = executar.call_args.args
            self.assertIn("MediaType=PLAIN_NORMAL", args)
            self.assertNotIn("PLAIN_DRAFT", " ".join(args))
            self.assertNotIn("economia=", " ".join(args))
            self.assertNotEqual(args[-1], str(imp.TESTE))
            self.assertFalse(Path(args[-1]).exists())
            imp.imprimir(self.cap.atuais, imp.TESTE, teste=True, layout=self.eco)
            self.assertEqual(executar.call_args.args[-1], str(imp.TESTE))

    @patch("impressora.executar")
    def test_ipp_respeita_normal_mesmo_com_rascunho_na_fila(self, executar):
        driver = ipp.adaptar(
            {
                "media-supported": ["iso_a4_210x297mm"],
                "media-type-supported": ["stationery"],
                "print-quality-supported": [3, 4, 5],
                "print-quality-default": 4,
                "print-color-mode-supported": ["color"],
                "sides-supported": ["one-sided"],
            },
            "",
        )
        cap = Capacidades(driver.opcoes, driver.atuais, [], driver)
        with patch.object(imp, "obter", return_value=cap):
            dados = sugerir(cap, cap.atuais, "75", "PLAIN", "ECO")
            imp.imprimir(dados, imp.TESTE, layout=self.eco)
        args = executar.call_args.args
        self.assertIn("print-quality=4", args)
        self.assertNotIn("print-quality=3", args)
