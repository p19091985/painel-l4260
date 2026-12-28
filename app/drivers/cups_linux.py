"""Descoberta, capacidades e trabalhos no servidor CUPS selecionado pelo sistema."""

import os
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

import cups

from app.services.estado_ipp import destino_ipp, host_rede


@dataclass(frozen=True)
class Fila:
    nome: str
    driver: str
    uri: str
    ipp: str
    padrao: bool = False

    @property
    def protocolo(self):
        return urlsplit(self.uri).scheme.upper() or "Local"

    @property
    def host(self):
        return host_rede(self.uri)

    @property
    def escpr(self):
        return "ESC/P-R" in self.driver.upper() or "ESCPR" in self.driver.upper()


def conexao():
    try:
        return cups.Connection()
    except RuntimeError as exc:
        raise RuntimeError("CUPS indisponível. Verifique o serviço de impressão e a rede.") from exc


def descobrir():
    c = conexao()
    impressoras = c.getPrinters()
    dest = c.getDests().get((None, None))
    padrao = dest.name if dest else c.getDefault()
    uris = {nome: v.get("device-uri", "") for nome, v in impressoras.items()}
    filas = [
        Fila(
            nome,
            v.get("printer-make-and-model", ""),
            uris[nome],
            destino_ipp(uris[nome], uris.values()),
            nome == padrao,
        )
        for nome, v in impressoras.items()
    ]
    if not filas:
        raise RuntimeError("Nenhuma fila cadastrada. Adicione uma impressora no CUPS e recarregue.")

    def prioridade(f):
        l4260 = "L4260" in (f.nome + f.driver).upper()
        return (not (l4260 and f.escpr), not l4260, not f.padrao, f.nome)

    return sorted(filas, key=prioridade)


def restricoes(nome):
    caminho = conexao().getPPD(nome)
    if not caminho:
        raise RuntimeError("Não foi possível consultar as restrições do driver.")
    try:
        return [(r.option1, r.choice1, r.option2, r.choice2) for r in cups.PPD(caminho).constraints]
    finally:
        os.unlink(caminho)


ESTADOS = {
    3: "Na fila",
    4: "Retido",
    5: "Imprimindo",
    6: "Parado",
    7: "Cancelado",
    8: "Interrompido",
    9: "Concluído",
}


def mesma_fila(trabalho, nome):
    return unquote(urlsplit(trabalho.get("job-printer-uri", "")).path.rsplit("/", 1)[-1]) == nome


def fila_atual(nome):
    c = conexao()
    a = c.getPrinterAttributes(
        nome,
        requested_attributes=[
            "operations-supported",
            "printer-state",
            "printer-state-reasons",
            "printer-is-accepting-jobs",
        ],
    )
    campos = ["job-name", "job-printer-uri", "job-state", "job-k-octets"]
    trabalhos = [
        (n, job.get("job-name") or "Documento", job.get("job-state"), job.get("job-k-octets", 0))
        for n, job in c.getJobs(requested_attributes=campos).items()
        if mesma_fila(job, nome)
    ]
    return a, trabalhos


def gerenciar(nome, numero, acao):
    c = conexao()
    job = c.getJobAttributes(numero, requested_attributes=["job-printer-uri", "job-state"])
    if not mesma_fila(job, nome):
        raise ValueError("O trabalho já não pertence a esta fila.")
    estado = job.get("job-state")
    if acao == "Cancelar" and estado in (3, 4, 5, 6):
        c.cancelJob(numero)
    elif acao == "Pausar" and estado == 3:
        c.setJobHoldUntil(numero, "indefinite")
    elif acao == "Retomar" and estado == 4:
        c.setJobHoldUntil(numero, "no-hold")
    else:
        raise ValueError("O estado do trabalho mudou. Atualize a fila antes de continuar.")
