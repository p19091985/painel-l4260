"""Relatório local sem nomes de filas, documentos, máquina ou endereços."""

import platform
import shutil
import subprocess

from app.drivers.cups_linux import descobrir
from app.services.estado_ipp import consultar

PACOTES = (
    "cups-client",
    "cups-ipp-utils",
    "python3-cups",
    "python3-tk",
    "python3-pil.imagetk",
    "python3-pikepdf",
    "python3-reportlab",
    "poppler-utils",
    "printer-driver-escpr",
    "epson-printer-utility",
)


def executar():
    import impressora

    res = platform.freedesktop_os_release()
    print(
        res.get("PRETTY_NAME", "Linux"), platform.machine(), "• Python", platform.python_version()
    )
    if shutil.which("dpkg-query"):
        for nome in PACOTES:
            processo = subprocess.run(
                ["dpkg-query", "-W", "-f=${db:Status-Status} ${Version} ${Architecture}", nome],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            versao = processo.stdout.removeprefix("installed ")
            print(nome, versao if processo.stdout.startswith("installed ") else "ausente")
    for cmd in ("lp", "lpstat", "lpoptions", "pdftoppm", "ipptool", "epson-printer-utility"):
        print(cmd, "disponível" if shutil.which(cmd) else "ausente")
    for i, f in enumerate(descobrir(), 1):
        print(f"Fila {i} • {f.protocolo} • {'ESC/P-R' if f.escpr else 'IPP'}")
        try:
            cap = impressora.obter(f)
            print("Opções", ", ".join(cap.opcoes), "• Restrições lidas", len(cap.regras))
            if f.ipp:
                estado = consultar(f.ipp)
                print("IPP", estado.situacao, "• Indicadores de suprimentos", len(estado.niveis))
        except (RuntimeError, ValueError, OSError):
            print("Falha na leitura. Verifique o serviço de impressão e a rede.")
