"""Páginas A4 vetoriais e prévia por Poppler. Este módulo não acessa o CUPS."""

import shutil
import subprocess
from io import BytesIO
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

ORIGINAL = Path(__file__).resolve().parents[2] / "Teste_de_impressao_A4.pdf"
CORES = {
    "ciano": (1, 0, 0, 0),
    "magenta": (0, 1, 0, 0),
    "amarelo": (0, 0, 1, 0),
    "preto": (0, 0, 0, 1),
}
TESTES = {
    "original": (
        "PDF A4 original",
        "Confira cores, textos, linhas e medidas no arquivo original.",
    ),
    "cor": ("Impressão colorida", "Compare a uniformidade de cada uma das sete cores."),
    "mono": (
        "Impressão monocromática",
        "Compare texto, linhas e preenchimentos em modo monocromático.",
    ),
    **{
        cor: (
            cor.capitalize(),
            "Procure faixas ou falhas nos blocos em diferentes intensidades.",
        )
        for cor in CORES
    },
    "cinza": ("Escala de cinza", "Distinga cada tom de cinza dos dois tons vizinhos."),
    "gradientes": (
        "Gradientes de cores",
        "Verifique se as transições são suaves e contínuas.",
    ),
    "nitidez": ("Nitidez", "Compare as linhas finas e os espaços entre elas."),
    "fontes": (
        "Fontes pequenas",
        "Leia os acentos e os números em diferentes tamanhos.",
    ),
    "alinhamento": (
        "Alinhamento gráfico",
        "Examine a posição das cruzes e dos círculos concêntricos.",
    ),
    "margens": ("Margens", "Meça as bordas e procure cortes nas linhas da moldura."),
    "regua": (
        "Régua de 10 cm",
        "Meça de 0 a 10 com uma régua física, nas duas direções.",
    ),
    "duplex": (
        "Frente e verso",
        "Vire pela borda longa e confira o sentido das setas e o registro.",
    ),
    "economico": ("Econômico", "Amostra de baixa cobertura com texto e traços curtos."),
}
MONO = {
    "mono",
    "cinza",
    "nitidez",
    "fontes",
    "margens",
    "regua",
    "duplex",
    "economico",
    "preto",
}


def _texto(c, x, y, texto, tamanho=10, fonte="Helvetica"):
    c.setFillColorCMYK(0, 0, 0, 1)
    c.setFont(fonte, tamanho)
    c.drawString(x * mm, y * mm, texto)


def _amostras(c, codigo):
    cores = list(CORES.values()) + [(0, 1, 1, 0), (1, 0, 1, 0), (1, 1, 0, 0)]
    if codigo == "cor":
        for i, (cor, nome) in enumerate(
            zip(cores, [*CORES, "vermelho", "verde", "azul"])
        ):
            y = 217 - i * 26
            _texto(c, 20, y + 6, nome.capitalize())
            for j, nivel in enumerate((1, 0.75, 0.5, 0.25)):
                c.setFillColorCMYK(*(v * nivel for v in cor))
                c.rect((50 + j * 35) * mm, y * mm, 33 * mm, 15 * mm, fill=1, stroke=0)
    elif codigo == "gradientes":
        for i, (nome, cor) in enumerate(CORES.items()):
            y = 208 - i * 44
            _texto(c, 20, y + 24, nome.capitalize())
            for j in range(256):
                c.setFillColorCMYK(*(v * j / 255 for v in cor))
                c.rect(
                    (20 + 170 * j / 256) * mm,
                    y * mm,
                    0.67 * mm,
                    19 * mm,
                    fill=1,
                    stroke=0,
                )
    else:
        tinta = CORES.get(codigo, CORES["preto"])
        for i in range(11):
            x, y = 20 + (i % 6) * 29, 185 - (i // 6) * 68
            c.setFillColorCMYK(*(v * i / 10 for v in tinta))
            c.setLineWidth(0.25)
            c.rect(x * mm, y * mm, 24 * mm, 41 * mm, fill=1)
            _texto(c, x, y - 7, f"{i * 10}%")
        c.setStrokeColorCMYK(*tinta)
        for i in range(24):
            c.setLineWidth(0.3 + i / 20)
            c.line(20 * mm, (45 + i * 1.5) * mm, 190 * mm, (45 + i * 1.5) * mm)


def _mira(c, x, y, colorida):
    c.saveState()
    c.translate(x * mm, y * mm)
    c.setLineWidth(0.65)
    for i, tinta in enumerate(CORES.values(), 1):
        if colorida:
            c.setStrokeColorCMYK(*tinta)
        c.circle(0, 0, 2 * i * mm)
    c.setStrokeColorCMYK(0, 0, 0, 1)
    c.line(-11 * mm, 0, 11 * mm, 0)
    c.line(0, -11 * mm, 0, 11 * mm)
    c.restoreState()


def _regua(c):
    for vertical in (False, True):
        c.saveState()
        c.translate(44 * mm, 90 * mm)
        if vertical:
            c.rotate(90)
        c.line(0, 0, 100 * mm, 0)
        for i in range(101):
            h = 7 if not i % 10 else 5 if not i % 5 else 3
            c.line(i * mm, 0, i * mm, -h * mm)
            if i % 10 == 0:
                _texto(c, i - 1, -12, str(i // 10), 8)
        _texto(c, 106, -5, "cm")
        c.restoreState()
    c.rect(106 * mm, 145 * mm, 50 * mm, 50 * mm)
    _texto(c, 118, 169, "50 × 50 mm")


def _pagina(c, codigo, face):
    titulo, instrucao = TESTES[codigo]
    c.setStrokeColorCMYK(0, 0, 0, 1)
    c.setLineWidth(0.6)
    _texto(
        c,
        20,
        270,
        "PAINEL  L4260     /     TESTES DE IMPRESSÃO                                      A4     210 × 297 mm     /     100%",
        9,
        "Helvetica-Bold",
    )
    _texto(c, 20, 255, titulo, 23, "Helvetica-Bold")
    _texto(c, 20, 245, instrucao, 11)
    c.line(20 * mm, 239 * mm, 190 * mm, 239 * mm)
    if codigo in (*CORES, "cor", "gradientes", "cinza"):
        _amostras(c, codigo)
    elif codigo == "regua":
        _regua(c)
    elif codigo == "margens":
        for d in (3, 5, 10, 15):
            c.rect(d * mm, d * mm, (210 - 2 * d) * mm, (297 - 2 * d) * mm)
            _texto(c, 30, 208 - d * 6, f"{d} mm de cada borda")
            c.line(d * mm, (209 - d * 6) * mm, 28 * mm, (209 - d * 6) * mm)
    elif codigo in ("alinhamento", "duplex"):
        if codigo == "duplex":
            _texto(c, 84, 148, "VERSO" if face else "FRENTE", 28, "Helvetica-Bold")
            c.setLineWidth(2)
            for x in (68, 142):
                for dx, dy in [(0, 124), (-5, 164), (5, 164)]:
                    c.line(x * mm, 170 * mm, (x + dx) * mm, dy * mm)
        for x in (34, 105, 176):
            for y in (76, 148, 221):
                if codigo != "duplex" or x != 105:
                    _mira(c, x, y, codigo == "alinhamento")
    elif codigo == "nitidez":
        for i, largura in enumerate((0.2, 0.3, 0.5, 0.75, 1, 1.5)):
            y = 218 - i * 31
            _texto(c, 20, y, f"{largura:g} pt".replace(".", ","))
            c.setLineWidth(largura)
            for j in range(25):
                c.line(
                    45 * mm, (y - 10 + j * 0.8) * mm, 100 * mm, (y - 10 + j * 0.8) * mm
                )
                c.line(
                    (110 + j * 0.8) * mm,
                    (y - 10) * mm,
                    (110 + j * 0.8) * mm,
                    (y + 10) * mm,
                )
            c.saveState()
            c.translate(165 * mm, y * mm)
            for j in range(60):
                c.rotate(6)
                c.line(0, 0, 12 * mm, 0)
            c.restoreState()
    elif codigo == "fontes":
        for idx, fonte in enumerate(("Helvetica", "Times-Roman", "Courier")):
            for i, tamanho in enumerate((4, 5, 6, 7, 8, 9, 10, 12)):
                y = 226 - idx * 67 - i * 7
                _texto(c, 20, y, f"{tamanho} pt", 8)
                _texto(
                    c,
                    40,
                    y,
                    "Açúcar, coração, café e pão. Il1 O0 0123456789",
                    tamanho,
                    fonte,
                )
    else:
        _texto(c, 20, 220, "Ação, café e pão de queijo. 0123456789", 11)
        for i in range(4):
            c.setLineWidth(0.25 * (i + 1))
            c.line(20 * mm, (210 - i * 3) * mm, 55 * mm, (210 - i * 3) * mm)
        if codigo == "mono":
            for i in range(5):
                c.setFillColorCMYK(0, 0, 0, (i + 1) / 5)
                c.rect((20 + i * 34) * mm, 148 * mm, 32 * mm, 30 * mm, fill=1, stroke=0)
            _texto(c, 20, 120, "Texto preto sobre papel branco", 19, "Helvetica-Bold")
            c.rect(20 * mm, 85 * mm, 168 * mm, 20 * mm, fill=1)
            c.setFillGray(1)
            c.drawString(25 * mm, 93 * mm, "Texto branco sobre fundo preto")
        else:
            for i, tinta in enumerate(CORES.values()):
                c.setStrokeColorCMYK(*tinta)
                c.line((20 + i * 12) * mm, 190 * mm, (28 + i * 12) * mm, 190 * mm)
    _texto(
        c,
        20,
        21,
        "Teste gráfico. O driver pode combinar tintas. Para verificar os jatos, use a manutenção da impressora.",
        9,
    )
    c.showPage()


def gerar(codigo, destino):
    """Copia o original sem conversão. Cada outro teste é gerado sob demanda."""
    titulo = TESTES[codigo][0]
    destino = Path(destino)
    if destino.resolve() == ORIGINAL.resolve() or (
        destino.exists() and destino.samefile(ORIGINAL)
    ):
        raise ValueError("Escolha um destino diferente do PDF original.")
    if codigo == "original":
        shutil.copyfile(ORIGINAL, destino)
    else:
        c = Canvas(str(destino), pagesize=A4, invariant=True)
        c.setTitle(titulo)
        c.setAuthor("Painel L4260")
        for face in range(2 if codigo == "duplex" else 1):
            _pagina(c, codigo, face)
        c.save()
    return destino


def visualizar(arquivo, pagina=1, pixels=960):
    comando = [
        "pdftoppm",
        "-singlefile",
        "-png",
        "-f",
        str(pagina),
        "-l",
        str(pagina),
        "-scale-to",
        str(pixels),
        str(Path(arquivo).resolve()),
    ]
    try:
        dados = subprocess.run(comando, capture_output=True, check=True, timeout=15)
        with Image.open(BytesIO(dados.stdout)) as im:
            return im.convert("RGB")
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(
            "Falha ao visualizar o PDF. Confira o arquivo, a página e o pacote poppler-utils."
        ) from exc
