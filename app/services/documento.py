"""Dimensiona conteúdo vetorial em cópia temporária, preservando a folha e o original."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import pikepdf


@contextmanager
def dimensionar(arquivo, layout):
    if layout["ajuste"] != "Escala personalizada" or int(layout["escala"]) == 100:
        yield arquivo
        return
    fator = int(layout["escala"]) / 100
    with TemporaryDirectory(prefix="painel-") as pasta:
        destino = Path(pasta) / "documento.pdf"
        try:
            with pikepdf.open(arquivo) as pdf:
                for folha in pdf.pages:
                    if folha.obj.get("/Annots"):
                        raise ValueError(
                            "Para escalar PDFs com anotações ou formulários, exporte antes uma cópia plana."
                        )
                    x, y, x2, y2 = map(float, folha.cropbox)
                    dx, dy = (1 - fator) * (x + x2) / 2, (1 - fator) * (y + y2) / 2
                    matriz = f"q {fator:.6f} 0 0 {fator:.6f} {dx:.6f} {dy:.6f} cm\n"
                    folha.contents_add(matriz.encode("ascii"), prepend=True)
                    folha.contents_add(b"\nQ\n")
                pdf.save(destino)
        except (pikepdf.PdfError, pikepdf.PasswordError) as exc:
            raise ValueError(
                "Não foi possível dimensionar o PDF. Confira a senha e o arquivo."
            ) from exc
        yield destino
