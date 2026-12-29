"""Regras dos documentos PDF e predefinições portáteis."""

from dataclasses import dataclass

from app.models.gramatura import dividir, validar_peso

PADRAO = {
    "gramatura": "",
    "economia": "0",
    "copias": "1",
    "orientacao": "Retrato",
    "paginas": "1",
    "ajuste": "Tamanho real",
    "escala": "100",
}
AJUSTES = ("Tamanho real", "Ajustar à página", "Escala personalizada")
PAGINAS = ("1", "2", "4", "6", "9", "16")
ORIENTACOES = ("Retrato", "Paisagem")


def validar_layout(dados, media=None, formato=None):
    if set(dados) != set(PADRAO):
        raise ValueError("Opções do documento incompletas.")
    if dados["economia"] not in ("0", "1"):
        raise ValueError("Modo de economia inválido.")
    if (
        dados["economia"] == "1"
        and media is not None
        and (media, formato) != ("PLAIN_NORMAL", "A4")
    ):
        raise ValueError(
            "Para usar Econômica (painel), escolha papel comum A4 em qualidade Normal."
        )
    if dados["gramatura"] != "" and media is not None:
        validar_peso(dados["gramatura"], dividir(media)[0])
    for k, a, b in (("copias", 1, 999), ("escala", 10, 400)):
        if not dados[k].isascii() or not dados[k].isdigit() or not a <= int(dados[k]) <= b:
            raise ValueError(f"Informe {'cópias' if k == 'copias' else 'escala'} de {a} a {b}.")
    if (
        dados["orientacao"] not in ORIENTACOES
        or dados["paginas"] not in PAGINAS
        or dados["ajuste"] not in AJUSTES
    ):
        raise ValueError("Orientação, escala ou páginas por folha inválidas.")


def opcoes_documento(d):
    validar_layout(d)
    return {
        "orientation-requested": "4" if d["orientacao"] == "Paisagem" else "3",
        "number-up": d["paginas"],
        "print-scaling": "fit" if d["ajuste"] == AJUSTES[1] else "none",
    }


def iniciais():
    base = dict(PADRAO, PageSize="A4", Ink="COLOR", MediaType="PLAIN_NORMAL", Duplex="None")
    return {
        "Documento econômico": dict(base, Ink="MONO", paginas="2", ajuste=AJUSTES[1]),
        "Documento normal": base,
        "Documento de alta qualidade": dict(base, MediaType="PLAIN_HIGH"),
        "Fotografia": dict(base, MediaType="PMPHOTO_HIGH", ajuste=AJUSTES[1]),
        "Fotografia sem margens": dict(
            base, PageSize="TA4", MediaType="PMPHOTO_HIGH", ajuste=AJUSTES[1]
        ),
        "Documento preto e branco": dict(base, Ink="MONO"),
        "Documento frente e verso": dict(base, Duplex="DuplexNoTumble"),
        "Impressão acadêmica": dict(
            base, Duplex="DuplexNoTumble", Ink="MONO", MediaType="PLAIN_HIGH"
        ),
        "Teste de impressão": dict(base, MediaType="PLAIN_HIGH"),
    }


@dataclass
class Capacidades:
    opcoes: dict
    atuais: dict
    regras: list
    ipp: object = None

    def traduzir(self, dados):
        return self.ipp.traduzir(dados) if self.ipp else dados.copy()

    def validar(self, dados):
        if set(dados) != set(self.opcoes) or any(v not in self.opcoes[k] for k, v in dados.items()):
            raise ValueError("A fila não aceita essas opções. Confira o perfil e recarregue.")
        for a, v, b, w in self.regras:
            if dados.get(a) == v and dados.get(b) == w:
                raise ValueError(
                    f"O driver não permite combinar {v} e {w}. Confira o papel e o verso."
                )
        if (
            self.ipp
            and dados["Duplex"] != "None"
            and (
                not dados["MediaType"].startswith("PLAIN_")
                or dados["PageSize"].startswith("T")
                or "borderless" in dados["PageSize"]
            )
        ):
            raise ValueError("Use papel comum com margens para impressão frente e verso.")

    def perfil(self, d):
        if not set(d) <= set(self.opcoes) | set(PADRAO):
            raise ValueError("Este perfil contém controles incompatíveis com a fila.")
        layout = {k: d[k] for k in PADRAO if k in d}
        layout.setdefault("gramatura", "")  # Perfis da versão 1.2
        layout.setdefault("economia", "0")  # Perfis das versões 1.2 e 1.3
        validar_layout(layout, d.get("MediaType", ""), d.get("PageSize"))
        driver = {k: d.get(k, "0") for k in self.opcoes}
        self.validar(driver)
        return driver, layout
