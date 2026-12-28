"""Manutenção assistida da EcoTank L4260, via software da Epson ou visor LCD."""

import ipaddress
import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

DOWNLOAD = "https://download-center.epson.com/search/?region=BR"
MANUAL = "https://download.ebz.epson.net/man/linux/utility.html"
GUIA = (
    "https://files.support.epson.com/docid/cpd5/cpd59902/source/printers/"
    "source/ink_functions/tasks/et2850_l4260/cleaning_head_lcd_et2850.html"
)

ACOES = {
    "jatos": (
        "Verificar jatos",
        "Nozzle Check",
        "Ver. bico",
        "Coloque papel A4 comum. Confira se todas as linhas do padrão impresso "
        "estão completas. Se estiverem, não é preciso limpar o cabeçote.",
    ),
    "limpeza": (
        "Limpar cabeçote",
        "Head Cleaning",
        "Limpeza cab.",
        "A limpeza consome tinta. Confira os tanques e o visor. Coloque papel comum "
        "e abra a bandeja de saída. Durante o ciclo, mantenha a impressora ligada "
        "e a unidade do scanner fechada. Confira o padrão ao terminar.",
    ),
}


def localizar():
    nome = "epson-printer-utility"
    caminho = shutil.which(nome)
    if caminho and os.path.isabs(caminho):
        return caminho
    for diretorio in ("/opt/epson-printer-utility/bin", "/usr/bin", "/usr/local/bin"):
        arquivo = Path(diretorio) / nome
        if arquivo.is_file() and os.access(arquivo, os.X_OK):
            return str(arquivo)
    return None


def iniciar():
    exe = localizar()
    if not exe:
        raise FileNotFoundError(
            "Epson Printer Utility indisponível. Consulte a opção de instalação."
        )
    return subprocess.Popen([exe], start_new_session=True, stdin=subprocess.DEVNULL)


def web_config(saida):
    """Extrai o endereço da fila local. Não envia credenciais ou dados à internet."""
    linhas = saida.strip().splitlines()
    if len(linhas) != 1 or ": " not in linhas[0]:
        raise ValueError("O CUPS não informou um endereço direto.")
    uri = urlsplit(linhas[0].split(": ", 1)[1].strip())
    host = uri.hostname
    if (
        uri.scheme not in ("socket", "ipp", "ipps", "lpd")
        or not host
        or uri.username is not None
        or "%" in host
    ):
        raise ValueError("O Web Config requer uma fila com endereço de rede direto.")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        import re

        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}\.local\.?", host):
            raise ValueError("Abra o Web Config pelo endereço de rede local da impressora.")
    else:
        if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_multicast:
            raise ValueError("O endereço informado não é de uma impressora na rede local.")
        if ip.version == 6:
            host = "[" + host + "]"
    return ("https" if uri.scheme == "ipps" else "http") + "://" + host + "/"


MANUAL_L4260 = "https://files.support.epson.com/docid/cpd5/cpd59902.pdf"
GUIAS = {
    "Limpeza intensa": "Use somente após seguir o diagnóstico da Epson. Verifique visualmente se cada tanque tem ao menos um terço da capacidade. O procedimento consome bastante tinta e reduz a vida das almofadas. No visor, abra Manutenção → Limpeza intensa e leia os avisos antes de confirmar. Aguarde ao menos 12 horas antes de repetir.",
    "Alinhar cabeçote": "Carregue papel comum A4. No visor, abra Manutenção → Alinhamento do cabeçote. Escolha o alinhamento indicado para a falha e confirme no visor. Examine o padrão e informe os números solicitados.",
    "Limpar roletes": "Coloque papel comum A4. No visor, selecione Manutenção → Limpeza do guia de papel. Confirme no equipamento e repita se ainda houver manchas. Não use lenços dentro da impressora.",
    "Tinta e contadores": "Confira as janelas dos tanques. A leitura IPP é uma estimativa. Para ver o total de impressões no visor da L4260, abra Definições → Contador de Imprimir. O Epson Printer Utility também pode informar a contagem de folhas. Se houver aviso de almofada, procure o suporte da Epson.",
}
