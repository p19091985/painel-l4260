"""Coordena a seleção de filas, os perfis, a persistência e o envio dos testes."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory

import impressora as imp
from app.drivers import cups_linux as cups
from app.models.gramatura import dividir
from app.models.preferencias import PADRAO, iniciais, validar_layout
from app.repositories.perfis import Repositorio
from app.services import testes_pdf as pdf


class Controle:
    def __init__(self, demo):
        self.demo = demo
        self.temp = TemporaryDirectory(prefix="painel-")
        self.repo = Repositorio(Path(self.temp.name) / "demo.db" if demo else None)
        self.repo.iniciar(iniciais())
        self.fila = imp._legada()
        self.filas = [self.fila]
        self.cap = imp.obter(self.fila, True)
        self.layout = PADRAO.copy()
        self.antes = None

    def fechar(self):
        self.repo.fechar()
        self.temp.cleanup()

    def buscar(self, nome):
        filas = [imp._legada()] if self.demo else cups.descobrir()
        fila = next((f for f in filas if f.nome == nome), filas[0])
        try:
            cap = imp.obter(fila, self.demo)
        except Exception as exc:
            return filas, fila, None, str(exc)
        return filas, fila, cap, None

    def selecionar(self, resultado):
        self.filas, self.fila, cap, erro = resultado
        self.antes = None
        self.layout = PADRAO.copy()
        self.cap = cap or imp.obter(self.fila, True)
        if erro:
            raise RuntimeError(erro)
        self.layout.update(self.repo.ler("layout/" + self.fila.nome, {}))
        if self.cap.atuais["PageSize"] != "A4" or self.cap.atuais["MediaType"] != "PLAIN_NORMAL":
            self.layout["economia"] = "0"
        tipo = dividir(self.cap.atuais["MediaType"])[0]
        self.layout["gramatura"] = self.repo.ler(f"gramatura/{self.fila.nome}/{tipo}", "")
        self.antes = self.repo.ler("anterior/" + self.fila.nome)
        if self.antes:
            try:
                self.cap.perfil(self.antes)
            except ValueError:
                self.antes = None

    def salvo(self, opcoes, layout):
        self.antes = {**self.cap.atuais, **self.layout}
        self.repo.definir("anterior/" + self.fila.nome, self.antes)
        tipo = dividir(opcoes["MediaType"])[0]
        documento = layout.copy()
        self.repo.definir(f"gramatura/{self.fila.nome}/{tipo}", documento.pop("gramatura"))
        self.repo.definir("layout/" + self.fila.nome, documento)
        self.cap.atuais = opcoes
        self.layout = layout

    def enviar(self, dados, layout, arquivo, codigo):
        if self.demo:
            raise ValueError("Impressão desativada em demonstração.")
        validar_layout(layout, dados["MediaType"], dados["PageSize"])
        if codigo and codigo != "original":
            with TemporaryDirectory(prefix="painel-") as d:
                caminho = pdf.gerar(codigo, Path(d) / ("teste-" + codigo + ".pdf"))
                return imp.imprimir(dados, caminho, codigo, self.fila)
        return imp.imprimir(dados, arquivo, codigo, self.fila, layout)

    def registrar(self, resposta):
        ident = re.search(r"-(\d+)\s", resposta + " ")
        self.repo.registrar(self.fila.nome, int(ident[1]) if ident else 0, "Enviado ao CUPS")
