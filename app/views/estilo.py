import tkinter as tk
from tkinter import ttk

AZUL = "#1756ca"
MARINHO = "#122b4c"
CINZA = "#506782"
FUNDO = "#f0f4f9"
LINHA = "#d6e0ec"
BRANCO = "#ffffff"
GELO = "#e9f1ff"
VERDE = "#116b58"
PAPEIS = {
    "PLAIN": "Papel comum",
    "LETTERHEAD": "Papel timbrado",
    "SFINE": "Epson Super Fine",
    "PMMATT": "Fotográfico fosco",
    "PLATINA": "Fotográfico de alto brilho",
    "PMPHOTO": "Fotográfico premium",
    "PSGLOS": "Fotográfico semibrilhante",
    "LCPP": "Fotográfico brilhante",
    "ENV": "Envelope",
}
QUAL = {"NORMAL": "Normal", "HIGH": "Alta", "DRAFT": "Econômica", "ECO": "Econômica (painel)"}
CORES = {"AUTO": "Automático", "COLOR": "Colorido", "MONO": "Escala de cinza"}
LADOS = {
    "None": "Somente frente",
    "DuplexNoTumble": "Frente e verso • borda longa",
    "DuplexTumble": "Frente e verso • borda curta",
}
FORMATOS = {
    "A4": "A4   (210 × 297 mm)",
    "TA4": "A4 sem margens (TA4)",
    "Letter": "Carta",
    "Legal": "Ofício americano",
    "4X6FULL": "10 × 15 cm (4 × 6 pol.)",
    "T4X6FULL": "10 × 15 cm sem margens",
    "TLetter": "Carta sem margens",
    "A5": "A5   (148 × 210 mm)",
    "A6": "A6   (105 × 148 mm)",
    "EnvDL": "Envelope DL",
    "ENV10": "Envelope nº 10",
    "ENVC6": "Envelope C6",
    "Postcard": "Cartão postal",
    "TPostcard": "Cartão postal sem margens",
    "L": "9 × 13 cm (L)",
    "TL": "9 × 13 cm sem margens",
    "2L": "13 × 18 cm (2L)",
    "T2L": "13 × 18 cm sem margens",
    "8x10": "20 × 25 cm",
    "T8x10": "20 × 25 cm sem margens",
    "4X7": "10 × 18 cm",
    "T4X7": "10 × 18 cm sem margens",
    "INDEX5": "Ficha 13 × 20 cm",
    "NAExecutivo": "Executivo",
    "NAFolio": "Fólio americano",
    "FolioSP": "Fólio",
    "Oficio": "Ofício",
    "Statement": "Meia carta",
}

for nome in ("A6", "ENV10", "NAExecutivo", "NAFolio", "FolioSP", "Legal", "Oficio", "Statement"):
    FORMATOS["T" + nome] = FORMATOS[nome].split("   ")[0] + " sem margens"


def nomes_qualidade(ipp):
    return dict(QUAL, DRAFT="Rascunho (fila IPP)") if ipp else QUAL


def fonte(t=14, b=False):
    return ("DejaVu Sans", -t, "bold" if b else "normal")


def box(p, cor=None, **kw):
    return tk.Frame(p, bg=cor or p["bg"], **kw)


def label(p, texto, t=14, b=False, cor=MARINHO, **kw):
    return tk.Label(
        p,
        text=texto,
        font=fonte(t, b),
        fg=cor,
        bg=p["bg"],
        bd=0,
        highlightthickness=0,
        padx=0,
        pady=0,
        **kw,
    )


def botao(p, texto, fn, tipo="normal"):
    cor, fg, ativo = {
        "normal": (FUNDO, MARINHO, "#dbe7fa"),
        "principal": (AZUL, BRANCO, "#103f9e"),
        "link": (p["bg"], AZUL, GELO),
        "aba": (p["bg"], CINZA, GELO),
    }[tipo]
    return tk.Button(
        p,
        text=texto,
        command=fn,
        bd=0,
        relief="flat",
        font=fonte(13, True),
        bg=cor,
        fg=fg,
        activebackground=ativo,
        activeforeground=fg,
        cursor="hand2",
        padx=11,
        pady=9,
        disabledforeground="#7086a1",
        highlightthickness=1,
        highlightbackground=p["bg"],
        highlightcolor="#6aa3ff",
    )


def icone(c):
    c.create_rectangle(0, 0, 50, 50, fill=AZUL, width=0)
    c.create_rectangle(13, 8, 37, 18, fill=BRANCO, width=0)
    c.create_rectangle(7, 19, 43, 34, fill=BRANCO, width=0)
    c.create_rectangle(12, 27, 38, 36, fill=AZUL, width=0)
    c.create_rectangle(14, 29, 36, 42, fill=BRANCO, width=0)
    c.create_oval(36, 21, 40, 25, fill=AZUL, width=0)
    for y in (33, 37):
        c.create_line(17, y, 32, y, fill=AZUL, width=2)


ESCURO = {
    BRANCO: "#18273a",
    MARINHO: "#ecf4ff",
    CINZA: "#b1c3da",
    AZUL: "#81b6ff",
    GELO: "#233e60",
    FUNDO: "#0e1a2b",
    LINHA: "#334760",
    "#dee7f1": "#26364c",
    "#dbe7fa": "#304968",
    "#dde6f4": "#324964",
    VERDE: "#57d9b0",
    "#a94117": "#ffab7d",
}


def recolorir(w, escuro):
    mapa = ESCURO if escuro else {v: k for k, v in ESCURO.items()}
    if not isinstance(w, ttk.Widget):
        for chave in (
            "background",
            "foreground",
            "highlightbackground",
            "troughcolor",
            "activebackground",
            "activeforeground",
        ):
            if chave in w.keys() and w[chave] in mapa:
                w[chave] = mapa[w[chave]]
    for filho in w.winfo_children():
        recolorir(filho, escuro)


def tema(raiz, escuro):
    recolorir(raiz, escuro)

    def cor(c):
        return ESCURO.get(c, c) if escuro else c

    estilo = ttk.Style(raiz)
    fg, bg, cor_borda = cor(MARINHO), cor(BRANCO), cor(LINHA)
    for classe in ("TCombobox", "TSpinbox"):
        estilo.configure(
            classe,
            background=bg,
            foreground=fg,
            fieldbackground=bg,
            padding=7,
            arrowcolor=cor(AZUL),
            lightcolor=bg,
            darkcolor=bg,
            bordercolor=cor_borda,
            insertcolor=fg,
        )
        estilo.map(
            classe,
            fieldbackground=[("disabled", cor(FUNDO)), ("readonly", bg)],
            selectbackground=[("readonly", bg)],
            selectforeground=[("readonly", fg)],
            foreground=[("disabled", cor(CINZA)), ("readonly", fg)],
        )
    estilo.configure(
        "Treeview",
        font=fonte(13),
        fieldbackground=bg,
        background=bg,
        foreground=fg,
        rowheight=28,
        bordercolor=cor_borda,
        lightcolor=bg,
        darkcolor=bg,
    )
    estilo.configure("Treeview.Heading", font=fonte(12, True), background=cor(GELO), foreground=fg)
    estilo.map("Treeview", background=[("selected", AZUL)], foreground=[("selected", BRANCO)])
    estilo.map("Treeview.Heading", background=[("active", cor(LINHA))])
