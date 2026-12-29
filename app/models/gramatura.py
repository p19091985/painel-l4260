"""Sugestões para a L4260. Gramatura é um lembrete local, sem opção CUPS."""

import re

GRAMATURAS = (64, 70, 75, 80, 90, 100, 120, 150, 180, 200, 230, 250, 300)
FOLHAS = {"PLAIN", "LETTERHEAD"}
ESPECIAIS = {"SFINE", "PMMATT", "PLATINA", "PMPHOTO", "PSGLOS", "LCPP"}
SEM_MARGENS = {"TA4", "TLetter", "T4X6FULL", "T2L", "T8x10"}


def dividir(s):
    tipo, sep, qualidade = s.rpartition("_")
    return (tipo, qualidade) if sep else (s, "NORMAL")


def qualidades(opcoes, tipo):
    return [q for t, q in map(dividir, opcoes["MediaType"]) if t == tipo]


def niveis_painel(opcoes, tipo, formato):
    niveis = qualidades(opcoes, tipo)
    if tipo == "PLAIN" and formato == "A4" and "PLAIN_NORMAL" in opcoes["MediaType"]:
        niveis.append("ECO")
    return niveis


def formato_sugerido(formato, tipo):
    if tipo == "ENV":
        return "ENV10"
    if formato.lstrip("T") in {"ENV10", "EnvDL", "ENVC6"}:
        return "A4"
    if formato.startswith("T") and (tipo in FOLHAS or formato not in SEM_MARGENS):
        return formato[1:]
    return formato


def validar_peso(peso, tipo):
    if not isinstance(peso, str) or not re.fullmatch(r"[1-9][0-9]{0,2}", peso):
        raise ValueError("Digite a gramatura em g/m² como um número inteiro de até três dígitos.")
    if tipo in FOLHAS:
        if not 64 <= int(peso) <= 90:
            raise ValueError(
                "Fora da faixa de 64 a 90 g/m² para papel comum. "
                "Só escolha outro tipo se ele corresponder ao papel da embalagem."
            )
    elif tipo == "ENV":
        if not 75 <= int(peso) <= 100:
            raise ValueError("Use envelope nº 10 de papel comum, de 75 a 100 g/m².")
    elif tipo not in ESPECIAIS:
        raise ValueError("Este tipo de papel não tem orientação de gramatura no painel.")


def sugerir(cap, dados, peso, tipo, qualidade):
    """Sugere uma combinação da fila sem alterar a seleção ou o papel informado."""
    validar_peso(peso, tipo)
    formato = formato_sugerido(dados["PageSize"], tipo)
    if qualidade == "ECO":
        if qualidade not in niveis_painel(cap.opcoes, tipo, formato):
            raise ValueError("A opção Econômica do painel requer papel comum A4.")
        qualidade = "NORMAL"
    media = next((m for m in cap.opcoes["MediaType"] if dividir(m) == (tipo, qualidade)), None)
    if not media:
        raise ValueError("A fila não oferece essa qualidade para o papel escolhido.")
    if formato not in cap.opcoes["PageSize"] or "borderless" in formato:
        raise ValueError("Selecione um tamanho compatível com o papel na aba Principal.")
    proposta = dict(dados, MediaType=media, PageSize=formato)
    if tipo not in FOLHAS or formato not in {"A4", "Letter"} or (cap.ipp and tipo != "PLAIN"):
        proposta["Duplex"] = "None"
    cap.validar(proposta)
    return proposta
