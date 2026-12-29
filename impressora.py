"""Integração com a fila ESC/P-R da L4260. Não altera filas nem o padrão global."""

import os
import shlex
import subprocess
from pathlib import Path

from app.drivers import cups_linux, ipp
from app.models.preferencias import PADRAO, Capacidades, opcoes_documento, validar_layout
from app.services.documento import dimensionar
from app.services.testes_pdf import MONO, TESTES

FILA = "EPSON_L4260_ESCPR"
TESTE = Path(__file__).resolve().with_name("Teste_de_impressao_A4.pdf")
AJUSTES = ("Brightness", "Contrast", "Saturation")
EXEMPLO = {
    "PageSize": "*A4 TA4 4X6FULL T4X6FULL 2L T2L A6 A5 B5 B6 L TL INDEX5 8x10 T8x10 4X7 T4X7 Postcard TPostcard ENV10 EnvDL ENVC6 Letter TLetter Legal 16K",
    "MediaType": "PLAIN_HIGH *PLAIN_NORMAL LETTERHEAD_HIGH LETTERHEAD_NORMAL SFINE_HIGH SFINE_NORMAL PMMATT_HIGH PMMATT_NORMAL PLATINA_HIGH PLATINA_NORMAL PMPHOTO_HIGH PMPHOTO_NORMAL PMPHOTO_DRAFT PSGLOS_HIGH PSGLOS_NORMAL PSGLOS_DRAFT LCPP_HIGH LCPP_NORMAL LCPP_DRAFT ENV_HIGH ENV_NORMAL",
    "Ink": "*COLOR MONO",
    "Duplex": "*None DuplexNoTumble DuplexTumble",
    **{k: " ".join(("*" if n == 0 else "") + str(n) for n in range(-25, 26)) for k in AJUSTES},
}


def executar(*args):
    try:
        r = subprocess.run(
            args,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=15,
            env=dict(os.environ, LC_ALL="C.UTF-8"),
        )
    except FileNotFoundError:
        raise RuntimeError("Falta o comando " + args[0] + ". Instale cups-client.")
    except subprocess.TimeoutExpired:
        raise RuntimeError(
            "O CUPS demorou para responder. Confira a fila antes de repetir a operação."
        )
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[:450] or "Falha no CUPS.")
    return r.stdout.strip()


def analisar(texto, padroes=""):
    opcoes, atuais = {}, {}
    for linha in texto.splitlines():
        nome, sep, valores = linha.partition(":")
        chave = nome.split("/")[0].strip()
        if not sep or chave not in EXEMPLO:
            continue
        opcoes[chave] = [s.lstrip("*") for s in valores.split()]
        for s in valores.split():
            if s.startswith("*"):
                atuais[chave] = s[1:]
    try:
        termos = shlex.split(padroes)
    except ValueError:
        termos = padroes.split()
    for termo in termos:
        chave, sep, valor = termo.partition("=")
        if sep and valor in opcoes.get(chave, []):
            atuais[chave] = valor
    if set(atuais) != set(EXEMPLO) or any(not v for v in atuais.values()):
        raise RuntimeError("A fila não anunciou todas as opções do ESC/P-R da L4260.")
    for k in AJUSTES:
        if not set(str(i) for i in range(-25, 26)).issubset(opcoes[k]):
            raise RuntimeError("Faixa de ajustes de cor incompatível.")
    return opcoes, atuais


def carregar(demo=False, fila=FILA):
    if demo:
        return analisar("\n".join(k + ": " + v for k, v in EXEMPLO.items()))
    return analisar(executar("lpoptions", "-p", fila, "-l"), executar("lpoptions", "-p", fila))


def validar(dados, opcoes):
    if set(dados) != set(EXEMPLO) or any(v not in opcoes[k] for k, v in dados.items()):
        raise RuntimeError("Opções incompatíveis. Recarregue a fila.")


def argumentos(dados):
    return [item for k, v in dados.items() for item in ("-o", k + "=" + v)]


def obter(fila, demo=False):
    if demo:
        return Capacidades(*carregar(True), [])
    if fila.escpr:
        return Capacidades(*carregar(False, fila.nome), cups_linux.restricoes(fila.nome))
    atributos = cups_linux.conexao().getPrinterAttributes(fila.nome)
    driver = ipp.adaptar(atributos, executar("lpoptions", "-p", fila.nome))
    return Capacidades(driver.opcoes, driver.atuais, [], driver)


def padrao(fila):
    if os.geteuid() == 0:
        raise RuntimeError("Abra o painel com seu usuário, sem sudo.")
    executar("lpoptions", "-d", fila.nome)


def _legada():
    return cups_linux.Fila(FILA, "ESC/P-R", "", "")


def aplicar(dados, antes, fila=None):
    if os.geteuid() == 0:
        raise RuntimeError("Abra o painel com seu usuário, sem sudo.")
    fila = fila or _legada()
    driver = obter(fila)
    driver.validar(dados)
    if driver.atuais != antes:
        raise RuntimeError("A fila mudou fora do painel. Recarregue antes de aplicar.")
    antigos = driver.traduzir(antes)
    novos = {k: v for k, v in driver.traduzir(dados).items() if v != antigos[k]}
    if novos:
        executar("lpoptions", "-p", fila.nome, *argumentos(novos))
    salvos = obter(fila).atuais
    if salvos != dados:
        raise RuntimeError("Não foi possível confirmar todos os valores. Recarregue a fila.")
    return salvos


def configurar_teste(dados, codigo):
    if codigo not in TESTES:
        raise ValueError("Selecione um teste disponível.")
    valores = dict(dados, PageSize="A4", Duplex="DuplexNoTumble" if codigo == "duplex" else "None")
    if not valores["MediaType"].startswith("PLAIN_"):
        valores["MediaType"] = "PLAIN_NORMAL"
    if codigo != "original":
        valores["Ink"] = "MONO" if codigo in MONO else "COLOR"
    return valores


def imprimir(dados, arquivo, teste=False, fila=None, layout=None):
    fila = fila or _legada()
    driver = obter(fila)
    arquivo = Path(arquivo).resolve(strict=True)
    with arquivo.open("rb") as entrada:
        if b"%PDF-" not in entrada.read(1024):
            raise RuntimeError("Escolha um arquivo PDF válido.")
    layout = layout or PADRAO
    if teste:
        dados = configurar_teste(dados, "original" if teste is True else teste)
        layout = PADRAO
    driver.validar(dados)
    validar_layout(layout, dados["MediaType"], dados["PageSize"])
    extras = opcoes_documento(layout)
    if teste:
        extras["page-ranges"] = "1-2" if teste == "duplex" else "1"
        extras["fit-to-page"] = "false"
    with dimensionar(arquivo, layout) as pdf:
        return executar(
            "lp",
            "-d",
            fila.nome,
            "-n",
            layout["copias"],
            *argumentos(driver.traduzir(dados)),
            *argumentos(extras),
            "--",
            str(pdf),
        )
