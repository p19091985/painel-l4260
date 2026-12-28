"""Leitura IPP do equipamento. Nunca escreve no soquete de impressão."""

import ipaddress
import plistlib
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

CONSULTA = Path(__file__).with_name("estado.test")
ESTADOS = {3: "Pronta", 4: "Imprimindo", 5: "Parada"}
CORES = {
    "black ink": "Preto",
    "cyan ink": "Ciano",
    "magenta ink": "Magenta",
    "yellow ink": "Amarelo",
    "waste ink": "Resíduo de tinta",
    "maintenance box": "Caixa de manutenção",
}
AVISOS = {
    "media-empty": "Sem papel",
    "media-jam": "Papel preso",
    "cover-open": "Tampa aberta",
    "door-open": "Porta aberta",
    "marker-supply-low": "Pouca tinta",
    "marker-supply-empty": "Tinta esgotada",
    "paused": "Pausada",
    "offline": "Desconectada",
    "connecting-to-device": "Conectando ao dispositivo",
    "stopped": "Interrompida",
    "marker-waste-almost-full": "Reservatório de resíduos quase cheio",
    "marker-waste-full": "Reservatório de resíduos cheio",
}


@dataclass(frozen=True)
class Estado:
    situacao: str
    avisos: tuple
    niveis: tuple
    firmware: str
    contadores: tuple


def host_rede(uri):
    partes = urlsplit(uri)
    if (
        partes.scheme not in ("socket", "ipp", "ipps", "lpd")
        or partes.username is not None
    ):
        return ""
    host = partes.hostname or ""
    if ":" in host:
        return f"[{ipaddress.IPv6Address(host)}]"
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host):
        return host
    return ""


def destino_ipp(uri, outras=()):
    """Prefere uma fila IPP(S) cadastrada para o mesmo host da fila ESC/P-R."""
    host = host_rede(uri)
    if not host:
        return ""
    for outra in (uri, *outras):
        partes = urlsplit(outra)
        if partes.scheme in ("ipp", "ipps") and host_rede(outra) == host:
            return outra
    return f"ipp://{host}:631/ipp/print"


def _itens(valor):
    if valor is None:
        return []
    return valor if isinstance(valor, (tuple, list)) else [valor]


def avisos(motivos):
    return tuple(
        AVISOS.get(re.sub(r"-(error|report|warning)$", "", m), m)
        for m in _itens(motivos)
        if m and m != "none"
    )


def interpretar(atributos):
    nomes = _itens(atributos.get("marker-names"))
    valores = _itens(atributos.get("marker-levels"))
    niveis = tuple(
        (CORES.get(nome.lower(), nome), n)
        for nome, n in zip(nomes, valores)
        if type(n) is int and 0 <= n <= 100
    )
    contadores = tuple(
        (nome, atributos[chave])
        for chave, nome in (
            ("printer-impressions-completed", "Impressões"),
            ("printer-media-sheets-completed", "Folhas"),
        )
        if isinstance(atributos.get(chave), int) and atributos[chave] >= 0
    )
    alertas = list(avisos(atributos.get("printer-state-reasons")))
    for alerta in _itens(atributos.get("printer-alert-description")):
        if alerta and alerta.lower() not in (
            "idle",
            "none",
            "processing",
            "stopped",
            "ready",
        ):
            alertas.append(alerta)
    if atributos.get("printer-is-accepting-jobs") is False:
        alertas.append("A impressora recusou novos trabalhos")
    return Estado(
        ESTADOS[atributos["printer-state"]],
        tuple(alertas),
        niveis,
        str(atributos.get("printer-firmware-string-version", "")),
        contadores,
    )


def consultar(uri):
    if not host_rede(uri) or urlsplit(uri).scheme not in ("ipp", "ipps"):
        raise ValueError("A fila não informa um endereço IPP utilizável.")
    try:
        proc = subprocess.run(
            ["ipptool", "-T", "4", "-X", uri, str(CONSULTA)],
            capture_output=True,
            timeout=7,
            check=True,
        )
        resposta = plistlib.loads(proc.stdout)["Tests"][0]
        if not resposta["Successful"]:
            raise ValueError("A impressora recusou a consulta IPP.")
        atributos = {}
        for grupo in resposta["ResponseAttributes"]:
            atributos.update(grupo)
        return interpretar(atributos)
    except FileNotFoundError as exc:
        raise RuntimeError(
            "Instale cups-ipp-utils para consultar o equipamento."
        ) from exc
    except (subprocess.SubprocessError, OSError) as exc:
        raise RuntimeError(
            "Sem resposta IPP. Confira a rede, o endereço e a alimentação da impressora."
        ) from exc
    except (
        KeyError,
        IndexError,
        ValueError,
        TypeError,
        plistlib.InvalidFileException,
    ) as exc:
        raise RuntimeError(
            "O equipamento não forneceu um estado IPP reconhecido."
        ) from exc
