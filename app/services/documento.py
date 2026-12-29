"""Prepara somente a cópia temporária do PDF que será enviada ao CUPS."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import pikepdf

# Opacidade da camada branca, independente do consumo físico de tinta.
OPACIDADE = 0.18


def _preparar_folha(folha, fator, tinta):
    if fator != 1 and folha.obj.get("/Annots"):
        raise ValueError(
            "Para escalar PDFs com anotações ou formulários, exporte antes uma cópia plana."
        )
    x, y, x2, y2 = map(float, folha.cropbox)
    inicio = "q\n"
    if fator != 1:
        dx, dy = (1 - fator) * (x + x2) / 2, (1 - fator) * (y + y2) / 2
        inicio += f"{fator:.6f} 0 0 {fator:.6f} {dx:.6f} {dy:.6f} cm\n"
    # Restaura a área de recorte e as coordenadas antes de cobrir o conteúdo.
    fim = "\nQ\n"
    if tinta is not None:
        nome = folha.add_resource(tinta, pikepdf.Name.ExtGState)
        fim += f"q {nome} gs 1 g {x:.6f} {y:.6f} {x2 - x:.6f} {y2 - y:.6f} re f Q\n"
    folha.contents_add(inicio.encode("ascii"), prepend=True)
    folha.contents_add(fim.encode("ascii"))


@contextmanager
def dimensionar(arquivo, layout):
    fator = int(layout["escala"]) / 100 if layout["ajuste"] == "Escala personalizada" else 1
    economia = layout.get("economia") == "1"
    if fator == 1 and not economia:
        yield arquivo
        return
    with TemporaryDirectory(prefix="painel-") as pasta:
        destino = Path(pasta) / "documento.pdf"
        try:
            with pikepdf.open(arquivo) as pdf:
                tinta = None
                if economia:
                    tinta = pdf.make_indirect(
                        pikepdf.Dictionary(Type=pikepdf.Name.ExtGState, ca=OPACIDADE)
                    )
                for folha in pdf.pages:
                    _preparar_folha(folha, fator, tinta)
                pdf.save(destino, min_version="1.4" if economia else "")
        except (pikepdf.PdfError, pikepdf.PasswordError) as exc:
            raise ValueError(
                "Não foi possível preparar o PDF. Confira a senha e o arquivo."
            ) from exc
        yield destino
