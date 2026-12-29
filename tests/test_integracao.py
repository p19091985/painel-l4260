"""Integrações em ambiente descartável, sem servidor de impressão nem impressora."""

import hashlib
import os
import time
import tkinter as tk
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pikepdf

import impressora as imp
from app.controllers.controle import Controle
from app.drivers import cups_linux as cups
from app.drivers import ipp
from app.models.preferencias import PADRAO, Capacidades, iniciais, validar_layout
from app.services import testes_pdf as pdf
from app.services.documento import dimensionar


def fila():
    return cups.Fila("Laboratorio", "ESC/P-R", "socket://impressora.local:9100", "")


def atributos():
    return {
        "media-supported": ["iso_a4_210x297mm", "om_a-4.borderless_210x297mm"],
        "media-type-supported": ["stationery", "photographic"],
        "print-quality-supported": [3, 4, 5],
        "print-quality-default": 4,
        "print-color-mode-supported": ["color", "monochrome"],
        "sides-supported": ["one-sided", "two-sided-long-edge"],
    }


class Integracao(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        ambiente = patch.dict(os.environ, {"XDG_DATA_HOME": pasta.name})
        ambiente.start()
        self.addCleanup(ambiente.stop)
        self.cap = imp.obter(fila(), True)

    def test_pdf_preservado(self):
        self.assertEqual(
            hashlib.sha256(imp.TESTE.read_bytes()).hexdigest(),
            "69e697c43dacaca4ee8056347b9e2fa1d8fcb4506700df16ffd66775a4fd1834",
        )

    def test_preferencias_reabertas_por_fila(self):
        c = Controle(False)
        c.selecionar(([fila()], fila(), self.cap, None))
        inicial = self.cap.atuais.copy()
        d = dict(inicial, Ink="MONO")
        c.salvo(d, dict(PADRAO, copias="3"))
        c.fechar()
        c = Controle(False)
        self.addCleanup(c.fechar)
        c.selecionar(([fila()], fila(), self.cap, None))
        self.assertEqual(c.layout["copias"], "3")
        self.assertEqual(c.antes, {**inicial, **PADRAO})
        self.assertEqual(len(c.repo.nomes()), 9)

    def test_validar_documento(self):
        for k, v in (
            ("copias", "0"),
            ("escala", "401"),
            ("paginas", "3"),
            ("orientacao", "x"),
            ("ajuste", "x"),
        ):
            with self.assertRaises(ValueError):
                validar_layout(dict(PADRAO, **{k: v}))
        with self.assertRaises(ValueError):
            self.cap.perfil(dict(iniciais()["Fotografia"], destino="outro"))
        for d in iniciais().values():
            self.cap.perfil(d)

    def test_restricoes(self):
        self.cap.regras = [("PageSize", "TA4", "Duplex", "DuplexTumble")]
        with self.assertRaisesRegex(ValueError, "combinar"):
            self.cap.validar(dict(self.cap.atuais, PageSize="TA4", Duplex="DuplexTumble"))

    @patch("impressora.os.geteuid", return_value=1000)
    @patch("impressora.executar")
    def test_alteracao_externa(self, executar, _):
        with patch.object(imp, "obter", return_value=self.cap):
            with self.assertRaisesRegex(RuntimeError, "mudou"):
                imp.aplicar(self.cap.atuais, dict(self.cap.atuais, Ink="MONO"), fila())
            executar.assert_not_called()

    @patch("impressora.os.geteuid", return_value=0)
    def test_nao_escrever_como_root(self, _):
        with self.assertRaises(RuntimeError):
            imp.padrao(fila())
        with self.assertRaises(RuntimeError):
            imp.aplicar({}, {})

    def test_ipp_sem_ppd(self):
        driver = ipp.adaptar(
            atributos(), "print-quality=5 print-color-mode=monochrome media-type=photographic"
        )
        self.assertNotIn("Brightness", driver.opcoes)
        self.assertEqual(driver.atuais["MediaType"], "PMPHOTO_HIGH")
        self.assertEqual(driver.atuais["Ink"], "MONO")
        cap = Capacidades(driver.opcoes, driver.atuais, [], driver)
        for d in iniciais().values():
            op, _ = cap.perfil(d)
            self.assertIn("print-color-mode", cap.traduzir(op))
        with self.assertRaises(ValueError):
            cap.validar(dict(cap.atuais, Duplex="DuplexNoTumble"))
        with self.assertRaises(RuntimeError):
            ipp.adaptar({}, "")

    def test_escala_em_copia(self):
        with dimensionar(
            imp.TESTE, dict(PADRAO, ajuste="Escala personalizada", escala="80")
        ) as tmp:
            self.assertNotEqual(imp.TESTE, tmp)
            with pikepdf.open(tmp) as doc:
                pagina = doc.pages[0]
                self.assertAlmostEqual(float(pagina.mediabox[2]), 595.276, places=2)
                self.assertIn(b"0.800000", pagina.Contents[0].read_bytes())
        self.assertFalse(tmp.exists())

    @patch("impressora.executar")
    def test_impressoes_simuladas(self, executar):
        executar.return_value = "request id is Laboratorio-14 (1 file(s))"
        ctrl = Controle(False)
        self.addCleanup(ctrl.fechar)
        ctrl.fila = fila()
        with patch.object(imp, "obter", return_value=self.cap):
            for k in pdf.TESTES:
                ctrl.enviar(self.cap.atuais, dict(PADRAO, copias="5"), imp.TESTE, k)
                args = executar.call_args.args
                self.assertEqual(args[:5], ("lp", "-d", fila().nome, "-n", "1"))
                self.assertIn("print-scaling=none", args)
                self.assertIn("number-up=1", args)
                self.assertIn("Duplex=DuplexNoTumble" if k == "duplex" else "Duplex=None", args)
                self.assertIn("page-ranges=1-2" if k == "duplex" else "page-ranges=1", args)
                if k in pdf.MONO:
                    self.assertIn("Ink=MONO", args)
            ctrl.enviar(
                self.cap.atuais,
                dict(
                    PADRAO,
                    copias="4",
                    orientacao="Paisagem",
                    paginas="2",
                    ajuste="Ajustar à página",
                ),
                imp.TESTE,
                False,
            )
            self.assertEqual(executar.call_args.args[4], "4")
            self.assertTrue(
                {"print-scaling=fit", "number-up=2", "orientation-requested=4"}
                <= set(executar.call_args.args)
            )
            ctrl.demo = True
            with self.assertRaises(ValueError):
                ctrl.enviar({}, {}, imp.TESTE, False)
            self.assertEqual(executar.call_count, 17)

    @patch("app.drivers.cups_linux.conexao")
    def test_filas_e_trabalhos(self, conexao):
        c = conexao.return_value
        c.getPrinters.return_value = {
            "Outra": {"device-uri": "implicitclass://Outra/"},
            "Alvo": {
                "printer-make-and-model": "L4260 ESC/P-R",
                "device-uri": "socket://impressora.local:9100",
            },
        }
        c.getDests.return_value = {}
        c.getDefault.return_value = "Outra"
        self.assertEqual(cups.descobrir()[0].nome, "Alvo")
        job = {"job-printer-uri": "ipp://servidor.example/printers/Alvo", "job-state": 3}
        c.getJobs.return_value = {
            1: job,
            2: dict(job, **{"job-printer-uri": "ipp://servidor.example/printers/Outra"}),
        }
        self.assertEqual(len(cups.fila_atual("Alvo")[1]), 1)
        c.getJobAttributes.return_value = job
        with self.assertRaises(ValueError):
            cups.gerenciar("Outra", 1, "Cancelar")
        c.cancelJob.assert_not_called()
        cups.gerenciar("Alvo", 1, "Pausar")
        c.setJobHoldUntil.assert_called_with(1, "indefinite")
        job["job-state"] = 4
        cups.gerenciar("Alvo", 1, "Retomar")
        c.setJobHoldUntil.assert_called_with(1, "no-hold")
        cups.gerenciar("Alvo", 1, "Cancelar")
        c.cancelJob.assert_called_once_with(1)

    @unittest.skipUnless(os.getenv("DISPLAY"), "Necessita de Xvfb ou sessão gráfica")
    def test_telas_demo(self):
        from app.views.gramatura import AssistenteGramatura
        from painel import Painel

        with (
            patch.object(cups, "conexao", side_effect=AssertionError),
            patch.object(imp, "executar", side_effect=AssertionError),
        ):
            r = tk.Tk()
            self.addCleanup(r.destroy)
            erros = []
            r.report_callback_exception = lambda *a: erros.append(a)
            app = Painel(r, True)
            self.addCleanup(app.controle.fechar)

            def aguardar(condicao):
                limite = time.monotonic() + 5
                while not condicao() and time.monotonic() < limite:
                    r.update()
                    time.sleep(0.02)
                self.assertTrue(condicao(), erros)

            aguardar(lambda: not app.ocupado)
            app.alternar()
            r.geometry("700x500")
            for n in range(6):
                app.abrir(n)
                r.update()
                self.assertTrue(app.seletor.winfo_viewable())
            app.abrir(4)
            app.lista_pdf.selection_set("duplex")
            aguardar(lambda: app.codigo == "duplex" and app.miniatura is not None)
            app.outra_pagina()
            aguardar(lambda: app.pagina == 2 and app.miniatura is not None)
            app.abrir(0)
            inicial = app.dados()
            assistente = AssistenteGramatura(app)
            assistente.peso.set("75")
            assistente.qualidade.current(assistente.niveis.index("ECO"))
            assistente.usar.invoke()
            self.assertEqual(app.documento()["economia"], "1")
            self.assertEqual(app.campos["qualidade"].get(), "Econômica (painel)")
            self.assertEqual(app.dados(), inicial)
            self.assertTrue(app.mudou())
            app.campos["PageSize"].current(app.menus["PageSize"].index("A5"))
            app.escolher("PageSize")
            self.assertNotIn("ECO", app.menus["qualidade"])
            self.assertEqual(app.documento()["economia"], "0")
            app.desfazer()
            app.campos["qualidade"].current(app.menus["qualidade"].index("ECO"))
            app.escolher("qualidade")
            self.assertEqual(app.documento()["economia"], "1")
            app.desfazer()
            assistente = AssistenteGramatura(app)
            assistente.peso.set("120")
            self.assertEqual(assistente.usar["state"], "disabled")
            assistente.destroy()
            self.assertFalse(app.mudou())
            assistente = AssistenteGramatura(app)
            assistente.papel.current(assistente.tipos.index("LCPP"))
            assistente.papel.event_generate("<<ComboboxSelected>>")
            r.update()
            assistente.peso.set("180")
            self.assertEqual(assistente.usar["state"], "disabled")
            self.assertIn("DRAFT", assistente.niveis)
            assistente.confirmacao.invoke()
            assistente.usar.invoke()
            self.assertEqual(app.dados()["MediaType"], "LCPP_HIGH")
            self.assertEqual(app.documento()["gramatura"], "180")
            self.assertEqual(app.base, inicial)
            app.campos["papel"].current(app.menus["papel"].index("PLAIN"))
            app.escolher("papel")
            self.assertEqual(app.documento()["gramatura"], "")
            app.desfazer()
            self.assertFalse(app.mudou())
            app.layout["orientacao"].set("Paisagem")
            for n in ("2", "4", "6", "9", "16"):
                app.layout["paginas"].set(n)
                r.update()
            self.assertFalse(app.online)
            self.assertEqual(app.imprime_pdf["state"], "disabled")
            self.assertFalse(erros)
