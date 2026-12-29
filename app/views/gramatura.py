"""Assistente local de gramatura. Só copia a proposta para a tela Principal."""

import tkinter as tk
from tkinter import ttk

from app.models.gramatura import (
    ESPECIAIS,
    GRAMATURAS,
    dividir,
    formato_sugerido,
    niveis_painel,
    sugerir,
)
from app.views.estilo import (
    AZUL,
    BRANCO,
    CINZA,
    ESCURO,
    FORMATOS,
    GELO,
    LADOS,
    MARINHO,
    PAPEIS,
    botao,
    box,
    fonte,
    label,
    nomes_qualidade,
    recolorir,
)


class AssistenteGramatura(tk.Toplevel):
    def __init__(self, painel):
        super().__init__(painel.r, bg=BRANCO)
        self.painel = painel
        self.dados = painel.dados()
        self.title("Gramatura do papel")
        self.transient(painel.r)
        self.resizable(False, False)
        self.bind("<Escape>", lambda e: self.destroy())
        corpo = box(self)
        corpo.pack(padx=22, pady=18, fill="both")
        label(corpo, "Gramatura do papel", 18, True).pack(anchor="w")
        label(
            corpo, "Use o peso por metro quadrado e o tipo indicados na embalagem.", 13, cor=CINZA
        ).pack(anchor="w", pady=(5, 14))

        grade = box(corpo)
        grade.pack(fill="x")
        grade.columnconfigure(1, weight=1)
        for i, titulo in enumerate(("Gramatura (g/m²)", "Tipo de papel", "Qualidade")):
            grade_y = (i // 2) * 2
            label(grade, titulo, 13, True).grid(row=grade_y, column=i % 2, sticky="w", pady=(0, 4))
        self.peso = tk.StringVar(self, painel.layout["gramatura"].get())
        entrada = ttk.Combobox(
            grade, textvariable=self.peso, values=GRAMATURAS, width=12, font=fonte()
        )
        entrada.grid(row=1, column=0, sticky="ew", padx=(0, 14), pady=(0, 12))
        self.tipos = painel.menus["papel"].copy()
        tipo, qualidade = dividir(self.dados["MediaType"])
        self.papel = ttk.Combobox(
            grade,
            state="readonly",
            font=fonte(),
            width=28,
            values=[PAPEIS.get(t, t) for t in self.tipos],
        )
        self.papel.grid(row=1, column=1, sticky="ew", pady=(0, 12))
        self.papel.current(self.tipos.index(tipo))
        self.papel.bind("<<ComboboxSelected>>", lambda _: self.listar())
        self.qualidade = ttk.Combobox(grade, state="readonly", font=fonte(), width=18)
        self.qualidade.grid(row=3, column=0, sticky="ew", padx=(0, 14))
        self.qualidade.bind("<<ComboboxSelected>>", lambda _: self.atualizar())
        self.orientacao = label(grade, "", 12, cor=CINZA, justify="left", wraplength=288)
        self.orientacao.grid(row=3, column=1, sticky="w")
        bloco = box(corpo, GELO)
        bloco.pack(fill="x", pady=(16, 8))
        self.previa = label(bloco, "", 13, True, AZUL, wraplength=420, justify="left")
        self.previa.pack(anchor="w", padx=12, pady=(10, 4))
        self.aviso = label(
            bloco, "", 13, cor=MARINHO, wraplength=420, justify="left", height=3, anchor="nw"
        )
        self.aviso.pack(anchor="w", padx=12, pady=(0, 8))
        self.confirmado = tk.BooleanVar(self)
        self.confirmacao = tk.Checkbutton(
            corpo,
            text="Conferi o acabamento e a compatibilidade com jato de tinta.",
            variable=self.confirmado,
            command=self.atualizar,
            font=fonte(12),
            fg=MARINHO,
            bg=BRANCO,
            selectcolor=BRANCO,
            activebackground=GELO,
            activeforeground=MARINHO,
            bd=0,
        )
        self.rodape = label(
            corpo,
            "A gramatura fica no painel. Use Aplicar na tela principal para salvar.",
            12,
            cor=CINZA,
        )
        self.rodape.pack(anchor="w", pady=(6, 12))
        botoes = box(corpo)
        botoes.pack(fill="x")
        if self.peso.get():
            botao(botoes, "Remover gramatura", self.remover, "link").pack(side="left")
        self.usar = botao(botoes, "Usar sugestão", self.aceitar, "principal")
        self.usar.pack(side="right")
        botao(botoes, "Cancelar", self.destroy).pack(side="right", padx=8)
        if painel.escuro:
            recolorir(self, True)
            self.usar.configure(bg="#1856bd", fg=BRANCO)
        self.peso.trace_add("write", lambda *_: self.atualizar())
        self.listar("ECO" if painel.layout["economia"].get() == "1" else qualidade)
        self.update_idletasks()
        x = painel.r.winfo_rootx() + (painel.r.winfo_width() - self.winfo_reqwidth()) // 2
        y = painel.r.winfo_rooty() + (painel.r.winfo_height() - self.winfo_reqheight()) // 2
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.grab_set()
        entrada.focus_set()
        entrada.selection_range(0, "end")

    def listar(self, preferida=None):
        self.tipo = self.tipos[self.papel.current()]
        formato = formato_sugerido(self.dados["PageSize"], self.tipo)
        self.niveis = niveis_painel(self.painel.opcoes, self.tipo, formato)
        nomes = nomes_qualidade(self.painel.cap.ipp)
        self.qualidade.configure(values=[nomes.get(q, q) for q in self.niveis])
        if preferida is None:
            preferida = "HIGH" if self.tipo in ESPECIAIS else "NORMAL"
        self.qualidade.current(self.niveis.index(preferida) if preferida in self.niveis else 0)
        self.confirmado.set(False)
        if self.tipo in ESPECIAIS:
            self.confirmacao.pack(anchor="w", before=self.rodape)
        else:
            self.confirmacao.pack_forget()
        self.atualizar()

    def atualizar(self):
        nivel = self.niveis[self.qualidade.current()]
        dicas = {
            "NORMAL": "Para textos e documentos do dia a dia.",
            "HIGH": "Para fotos, gráficos e detalhes finos.",
            "DRAFT": "Para rascunhos e revisões rápidas.",
            "ECO": "Clareia os PDFs impressos pelo painel. Usa Normal no driver.",
        }
        self.orientacao.configure(text=dicas.get(nivel, ""))
        especial = self.tipo in ESPECIAIS
        if nivel == "ECO":
            guia = "Papel comum • 64 a 90 g/m². A cópia sai mais clara. Para códigos de barras ou detalhes finos, prefira Normal."
        elif especial:
            guia = "A gramatura sozinha não garante compatibilidade. Confira se o fabricante indica o papel para a L4260."
        elif self.tipo == "ENV":
            guia = "Envelope nº 10 de papel comum • 75 a 100 g/m²."
        elif self.tipo == "LETTERHEAD":
            guia = "Para timbrado, use uma base de papel comum de 64 a 90 g/m²."
        else:
            guia = "Papel comum • 64 a 90 g/m². Prefira Normal para o dia a dia e Alta para detalhes finos."
        self.proposta = None
        self.usar.configure(state="disabled")
        peso = self.peso.get().strip()
        cor = AZUL
        if not peso:
            titulo = "Escolha ou digite a gramatura do papel."
        else:
            try:
                self.proposta = sugerir(self.painel.cap, self.dados, peso, self.tipo, nivel)
            except ValueError as exc:
                titulo, guia, cor = "Confira o papel selecionado", str(exc), "#a94117"
            else:
                formato = self.proposta["PageSize"]
                nome = FORMATOS.get(formato, formato).split("   ")[0]
                lado = LADOS.get(self.proposta["Duplex"], self.proposta["Duplex"])
                titulo = f"{nome}  •  {peso} g/m²  •  {lado}"
                if not especial or self.confirmado.get():
                    self.usar.configure(state="normal")
        self.previa.configure(text=titulo, fg=ESCURO.get(cor, cor) if self.painel.escuro else cor)
        self.aviso.configure(text=guia)

    def aceitar(self):
        self.atualizar()
        if self.usar["state"] == "normal":
            eco = self.niveis[self.qualidade.current()] == "ECO"
            layout = dict(
                self.painel.documento(),
                gramatura=self.peso.get().strip(),
                economia="1" if eco else "0",
            )
            self.painel.preencher(self.proposta, layout)
            self.destroy()

    def remover(self):
        self.painel.layout["gramatura"].set("")
        self.destroy()
