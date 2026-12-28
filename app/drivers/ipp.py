"""Traduz opções sem PPD para os mesmos controles da interface ESC/P-R."""

import shlex
from dataclasses import dataclass

PAPEIS = {
    "stationery": "PLAIN",
    "stationery-letterhead": "LETTERHEAD",
    "stationery-coated": "SFINE",
    "photographic-matte": "PMMATT",
    "photographic-high-gloss": "PLATINA",
    "photographic-glossy": "LCPP",
    "photographic-semi-gloss": "PSGLOS",
    "photographic": "PMPHOTO",
    "envelope": "ENV",
}
FORMATOS = {
    "iso_a4_210x297mm": "A4",
    "om_a-4.borderless_210x297mm": "TA4",
    "na_letter_8.5x11in": "Letter",
    "na_legal_8.5x14in": "Legal",
    "iso_a5_148x210mm": "A5",
    "iso_a6_105x148mm": "A6",
    "na_index-4x6_4x6in": "4X6FULL",
    "oe_4x-6.borderless_4x6in": "T4X6FULL",
    "na_5x7_5x7in": "2L",
    "oe_5x-7.borderless_5x7in": "T2L",
    "na_govt-letter_8x10in": "8x10",
    "oe_8x-10.borderless_8x10in": "T8x10",
    "oe_letter.borderless_8.5x11in": "TLetter",
    "oe_photo-l_3.5x5in": "L",
    "oe_3.-5x-5.borderless_3.5x5in": "TL",
    "om_a-6.borderless_105x148mm": "TA6",
    "om_env-10.borderless_104.77x241.3mm": "TENV10",
    "na_executive_7.25x10.5in": "NAExecutivo",
    "oe_executive.borderless_7.25x10.5in": "TNAExecutivo",
    "na_foolscap_8.5x13in": "NAFolio",
    "oe_fan-fold-german-legal.borderless_8.5x13in": "TNAFolio",
    "om_folio-sp_215x315mm": "FolioSP",
    "om_folio-sp.borderless_215x315mm": "TFolioSP",
    "oe_legal.borderless_8.5x14in": "TLegal",
    "na_oficio_8.5x13.4in": "Oficio",
    "om_oficio.borderless_215.9x340.36mm": "TOficio",
    "na_invoice_5.5x8.5in": "Statement",
    "oe_statement.borderless_5.5x8.5in": "TStatement",
    "na_number-10_4.125x9.5in": "ENV10",
    "iso_dl_110x220mm": "EnvDL",
    "iso_c6_114x162mm": "ENVC6",
}
QUALIDADES = {"3": "DRAFT", "4": "NORMAL", "5": "HIGH"}
MODOS = {"color": "COLOR", "monochrome": "MONO", "auto": "AUTO"}
LADOS = {
    "one-sided": "None",
    "two-sided-long-edge": "DuplexNoTumble",
    "two-sided-short-edge": "DuplexTumble",
}


@dataclass
class DriverIPP:
    opcoes: dict
    atuais: dict
    tamanhos: dict
    tipos: dict

    def traduzir(self, dados):
        tipo, qualidade = dados["MediaType"].rsplit("_", 1)
        return {
            "media": self.tamanhos[dados["PageSize"]],
            "media-type": self.tipos[tipo],
            "print-quality": inverter(QUALIDADES)[qualidade],
            "print-color-mode": inverter(MODOS)[dados["Ink"]],
            "sides": inverter(LADOS)[dados["Duplex"]],
        }


def inverter(mapa):
    return {v: k for k, v in mapa.items()}


def adaptar(atributos, padroes):
    try:
        termos = shlex.split(padroes)
    except ValueError:
        termos = padroes.split()
    locais = dict(t.split("=", 1) for t in termos if "=" in t)

    def valores(chave, mapa):
        lista = atributos.get(chave + "-supported", [])
        if not isinstance(lista, (list, tuple)):
            lista = [lista]
        op = {str(k): mapa[str(k)] for k in lista if str(k) in mapa}
        if not op:
            raise RuntimeError("A fila não anunciou uma opção IPP compatível para " + chave + ".")
        v = str(locais.get(chave, atributos.get(chave + "-default", "")))
        return op, op.get(v, next(iter(op.values())))

    lista = atributos.get("media-supported", [])
    if isinstance(lista, str):
        lista = [lista]
    formatos = {k: FORMATOS.get(k, k) for k in lista if not k.startswith("custom_")}
    tamanhos, tamanho = valores("media", formatos)
    tipos, tipo = valores("media-type", PAPEIS)
    qualidades, qualidade = valores("print-quality", QUALIDADES)
    cores, cor = valores("print-color-mode", MODOS)
    lados, lado = valores("sides", LADOS)
    opcoes = {
        "PageSize": list(tamanhos.values()),
        "Ink": list(cores.values()),
        "Duplex": list(lados.values()),
        "MediaType": [t + "_" + q for t in tipos.values() for q in qualidades.values()],
    }
    atuais = {"PageSize": tamanho, "Ink": cor, "Duplex": lado, "MediaType": tipo + "_" + qualidade}
    return DriverIPP(opcoes, atuais, inverter(tamanhos), inverter(tipos))
