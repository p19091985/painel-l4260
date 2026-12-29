"""Registra somente a janela do --demo. Execute no Xvfb para isolar a tela."""

import sys
import time
import tkinter as tk
from pathlib import Path

from PIL import ImageGrab

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from app.views.gramatura import AssistenteGramatura  # noqa: E402
from painel import Painel  # noqa: E402


def aguardar(condicao):
    fim = time.monotonic() + 8
    while time.monotonic() < fim:
        raiz.update()
        if condicao():
            raiz.update_idletasks()
            raiz.update()
            return
        time.sleep(0.02)
    raise TimeoutError("Janela indisponível")


def capturar(nome, aba, altura=748):
    raiz.geometry(f"1070x{altura}+0+0")
    painel.abrir(aba)
    aguardar(lambda: raiz.winfo_height() == altura and (aba != 4 or painel.miniatura is not None))
    raiz.update()
    if painel.online or not painel.demo:
        raise RuntimeError("Use apenas dados simulados.")
    x, y = raiz.winfo_rootx(), raiz.winfo_rooty()
    imagem = ImageGrab.grab(bbox=(x, y, x + 1070, y + altura))
    imagem.save(RAIZ / "docs" / (nome + ".png"))


if __name__ == "__main__":
    raiz = tk.Tk(className="PainelL4260")
    painel = Painel(raiz, True)
    aguardar(lambda: not painel.ocupado)
    capturar("principal", 0)
    assistente = AssistenteGramatura(painel)
    assistente.peso.set("75")
    assistente.qualidade.current(assistente.niveis.index("ECO"))
    assistente.atualizar()
    aguardar(assistente.winfo_viewable)
    x, y = assistente.winfo_rootx(), assistente.winfo_rooty()
    recorte = (x, y, x + assistente.winfo_width(), y + assistente.winfo_height())
    ImageGrab.grab(bbox=recorte).save(RAIZ / "docs" / "gramatura.png")
    assistente.destroy()
    capturar("manutencao", 3, 974)
    painel.lista_pdf.selection_set("cor")
    aguardar(lambda: painel.codigo == "cor" and painel.miniatura is not None)
    capturar("testes", 4)
    painel.alternar()
    capturar("escuro", 1)
    painel.fechar()
