#!/usr/bin/env python3
"""Painel independente para a Epson EcoTank L4260 e o CUPS."""

import platform
import queue
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, ttk
from tkinter import messagebox as msg

import impressora as imp
import manutencao as man
from app.controllers.controle import Controle
from app.models.gramatura import dividir, niveis_painel
from app.models.preferencias import AJUSTES, ORIENTACOES, PADRAO, PAGINAS, validar_layout
from app.services import testes_pdf as pdf
from app.services.documento import OPACIDADE
from app.views.abas import Abas
from app.views.estilo import (
    AZUL,
    BRANCO,
    CINZA,
    CORES,
    ESCURO,
    FORMATOS,
    FUNDO,
    GELO,
    LADOS,
    LINHA,
    MARINHO,
    PAPEIS,
    VERDE,
    botao,
    box,
    fonte,
    icone,
    label,
    nomes_qualidade,
    tema,
)
from app.views.gramatura import AssistenteGramatura


class Painel(Abas):
    def __init__(self, raiz, demo=False):
        self.r = raiz
        self.demo = demo
        self.online = False
        self.ocupado = False
        self.inicializando = True
        self.controle = Controle(demo)
        self.repo = self.controle.repo
        self.escuro = self.repo.ler("escuro", False)
        self.geracao = 0
        self.compacto = None
        self.fundo = queue.Queue()
        self.rodando = set()
        self.layout = {k: tk.StringVar(value=v) for k, v in PADRAO.items()}
        self.aba_atual = 0
        self.cap = self.controle.cap
        self.opcoes, self.base = self.cap.opcoes, self.cap.atuais
        raiz.title("Preferências de impressão  •  L4260")
        raiz.configure(bg=FUNDO)
        raiz.geometry(
            "%dx%d"
            % (min(1070, raiz.winfo_screenwidth() - 30), min(748, raiz.winfo_screenheight() - 64))
        )
        raiz.minsize(680, 460)
        raiz.protocol("WM_DELETE_WINDOW", self.fechar)
        raiz.bind("<Control-s>", lambda e: self.salvar())
        raiz.bind("<Escape>", lambda e: self.fechar())
        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure(
            "TCombobox",
            padding=7,
            arrowsize=15,
            foreground=MARINHO,
            arrowcolor=AZUL,
            bordercolor="#bdccdf",
            lightcolor=BRANCO,
            darkcolor=BRANCO,
            background=BRANCO,
        )
        estilo.map(
            "TCombobox",
            fieldbackground=[("readonly", BRANCO)],
            selectbackground=[("readonly", BRANCO)],
            selectforeground=[("readonly", MARINHO)],
            bordercolor=[("focus", AZUL)],
        )
        raiz.option_add("*TCombobox*Listbox.font", fonte())
        self.vars = {k: tk.StringVar() for k in imp.EXEMPLO}
        self.campos = {}
        self.menus = {}
        self.abas = []
        self.telas = []
        self.acoes = []
        topo = box(raiz, BRANCO)
        topo.pack(fill="x")
        c = tk.Canvas(topo, width=50, height=50, highlightthickness=0)
        c.grid(row=0, column=0, padx=(24, 14), pady=15)
        icone(c)
        t = box(topo)
        t.grid(row=0, column=1, sticky="w")
        label(t, "Epson EcoTank L4260", 21, True).pack(anchor="w")
        self.conexao = label(t, "Impressão no Linux", 12, False, CINZA)
        self.conexao.pack(anchor="w", pady=(3, 0))
        self.tema_bt = botao(topo, "Tema escuro", self.alternar, "link")
        self.tema_bt.grid(row=0, column=5, padx=(0, 12))
        botao(topo, "↻  Recarregar", self.recarregar).grid(row=0, column=4, padx=6)
        self.estado = label(topo, "Consultando o CUPS…", 12, True, CINZA)
        self.estado.grid(row=0, column=3, padx=12)
        self.seletor = ttk.Combobox(topo, state="disabled", width=14, font=fonte(13))
        self.seletor.grid(row=0, column=2, sticky="ew", padx=(20, 6))
        topo.columnconfigure(2, weight=1)
        topo.bind("<Configure>", self.organizar_topo)
        self.seletor.bind("<<ComboboxSelected>>", lambda e: self.recarregar(self.seletor.get()))
        bar = box(raiz, BRANCO)
        bar.pack(fill="x")
        self.bar = bar
        for i, n in enumerate(
            (
                "Principal",
                "Avançadas",
                "Impressão e fila",
                "Manutenção",
                "Testes de impressão",
                "Perfis",
            )
        ):
            bt = botao(bar, n, lambda j=i: self.abrir(j), "aba")
            bt.grid(row=0, column=i, sticky="ew")
            bar.columnconfigure(i, weight=1)
            self.abas.append(bt)
        bar.bind("<Configure>", self.organizar_abas)
        box(raiz, LINHA, height=1).pack(fill="x")
        rodape = box(raiz, BRANCO)
        rodape.pack(fill="x", side="bottom")
        box(raiz, LINHA, height=1).pack(fill="x", side="bottom")
        self.aplicar = botao(rodape, "Aplicar", self.salvar, "principal")
        botao(rodape, "Cancelar", self.fechar).pack(side="right", padx=(6, 18), pady=13)
        self.ok = botao(rodape, "OK", lambda: self.salvar(True))
        self.ok.pack(side="right", padx=4)
        self.aplicar.pack(side="right", padx=5)
        self.reverter = botao(rodape, "Reverter", self.desfazer, "link")
        self.reverter.pack(side="right", padx=4)
        self.teste = botao(rodape, "Imprimir teste A4", lambda: self.imprimir(True))
        self.teste.pack(side="left", padx=(18, 6))
        self.acoes.append(self.teste)
        self.aviso = label(rodape, "", 12, False, CINZA, justify="left", wraplength=230)
        self.aviso.pack(side="left", padx=6)
        self.cv = tk.Canvas(raiz, highlightthickness=0, bg=FUNDO)
        self.scroll = ttk.Scrollbar(raiz, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=self.scroll.set)
        self.cv.pack(fill="both", expand=True, side="left")
        corpo = box(self.cv, FUNDO)
        self.item = self.cv.create_window(0, 0, window=corpo, anchor="nw")
        self.cv.bind("<Configure>", self.redimensionar)
        for event, d in (("<Button-4>", -1), ("<Button-5>", 1)):
            raiz.bind_all(event, lambda e, dy=d: self.rolar(e, dy), add="+")
        self.lateral = resumo = box(corpo, BRANCO)
        resumo.pack(side="left", fill="y", padx=(18, 0), pady=16)
        self.preview = tk.Canvas(resumo, width=238, height=308, bg=BRANCO, highlightthickness=0)
        self.preview.pack(padx=7, pady=(10, 0))
        self.legenda = label(resumo, "", 14, True, wraplength=234)
        self.legenda.pack(pady=(1, 6))
        self.resumo = label(resumo, "", 12, False, CINZA, wraplength=226)
        self.resumo.pack()
        self.nota_previa = label(resumo, "Prévia ilustrativa", 11, False, CINZA)
        self.nota_previa.pack(side="bottom", pady=13)
        self.fila_resumo = label(resumo, "", 12, True, AZUL)
        self.fila_resumo.pack(pady=10)
        self.container = container = box(corpo, BRANCO)
        container.pack(side="left", fill="both", expand=True, padx=18, pady=16)
        for i in range(6):
            self.telas.append(box(container))
        self.principal()
        self.cores()
        self.fila()
        self.manutencao()
        self.testes()
        self.perfis()
        self.abrir(0)
        self.preencher(self.base)
        for var in self.layout.values():
            var.trace_add("write", lambda *_: self.atualizar() if not self.inicializando else None)
        self.pintar()
        self.r.after(70, self.receber)
        self.r.after(8000, self.ciclo)
        self.recarregar(self.repo.ler("fila"))

    def organizar_topo(self, e):
        compacto = e.width < 990
        if compacto == self.compacto:
            return
        self.compacto = compacto
        if compacto:
            self.seletor.grid_configure(row=1, column=0, columnspan=4, padx=(22, 8), pady=(0, 6))
            self.estado.grid_configure(row=1, column=4, columnspan=2, pady=(0, 6))
        else:
            self.seletor.grid_configure(row=0, column=2, columnspan=1, padx=(20, 6), pady=0)
            self.estado.grid_configure(row=0, column=3, columnspan=1, pady=0)

    def organizar_abas(self, e):
        colunas = 3 if e.width < 830 else 6
        for i, b in enumerate(self.abas):
            b.grid_configure(row=i // colunas, column=i % colunas)
            self.bar.columnconfigure(i, weight=int(i < colunas))

    def pintar(self):
        self.tema_bt.configure(text="Tema claro" if self.escuro else "Tema escuro")
        tema(self.r, self.escuro)

    def alternar(self):
        self.escuro = not self.escuro
        self.repo.definir("escuro", self.escuro)
        self.pintar()
        self.atualizar()

    def redimensionar(self, e):
        self.dimensoes(e.width, e.height)

    def dimensoes(self, largura, altura):
        if largura < 20:
            return
        lateral = largura >= 880 or self.aba_atual in (1, 4)
        if lateral and not self.lateral.winfo_manager():
            self.lateral.pack(before=self.container, side="left", fill="y", padx=(18, 0), pady=16)
        if not lateral:
            self.lateral.pack_forget()
        espaco = largura - (362 if lateral else 94)
        for dica in self.dicas:
            dica.configure(wraplength=max(250, espaco))
        self.aviso.configure(wraplength=max(70, largura - 560))
        minimo = max(500, self.telas[self.aba_atual].winfo_reqheight() + 68)
        h = max(minimo, altura)
        if altura < minimo:
            self.scroll.pack(side="right", fill="y")
        else:
            self.scroll.pack_forget()
        self.cv.itemconfigure(self.item, width=largura, height=h)
        self.cv.configure(scrollregion=(0, 0, largura, h))

    def recalcular(self):
        self.r.after_idle(lambda: self.dimensoes(self.cv.winfo_width(), self.cv.winfo_height()))

    def rolar(self, e, d):
        if e.widget.winfo_class() not in ("TCombobox", "Listbox", "TSpinbox", "Treeview"):
            self.cv.yview_scroll(d, "units")

    def abrir(self, n):
        self.aba_atual = n
        if n == 3:
            self.detectar()
            if not self.inicializando:
                self.ler_estado()
        if n == 4:
            self.atualizar_teste()
        if n == 2:
            self.atualizar_fila()
        for i, (bt, tela) in enumerate(zip(self.abas, self.telas)):
            if n == i:
                tela.pack(fill="both", expand=True, padx=22, pady=16)
            else:
                tela.pack_forget()
            bt.configure(bg=GELO if i == n else BRANCO, fg=AZUL if i == n else CINZA)
        self.cv.yview_moveto(0)
        if not self.inicializando:
            self.atualizar()
            self.recalcular()

    def dica(self, p, s):
        dica = label(p, s, 12, False, CINZA, justify="left", wraplength=460)
        dica.pack(anchor="w", pady=(4, 7))
        self.dicas.append(dica)

    def combo(self, p, k, t):
        label(p, t, 13, True).pack(anchor="w", pady=(8, 4))
        w = ttk.Combobox(p, state="readonly", font=fonte(), width=8, height=11)
        w.pack(fill="x")
        self.campos[k] = w
        w.bind("<<ComboboxSelected>>", lambda e: self.escolher(k))
        for ev in ("<Button-4>", "<Button-5>"):
            w.bind(ev, lambda e: "break")

    def principal(self):
        self.dicas = []
        p = self.telas[0]
        cabecalho = box(p)
        cabecalho.pack(fill="x")
        label(cabecalho, "Papel e impressão", 18, True).pack(side="left")
        self.gramatura = botao(cabecalho, "Gramatura do papel…", lambda: AssistenteGramatura(self))
        self.gramatura.configure(pady=5)
        self.gramatura.pack(side="right")
        self.dica(p, "As opções de qualidade dependem do papel e da fila selecionada.")

        def linha():
            linha = box(p)
            linha.pack(fill="x")
            for i in (0, 1):
                linha.columnconfigure(i, weight=1, uniform="campos")
            a, b = box(linha), box(linha)
            a.grid(row=0, column=0, sticky="ew", padx=(0, 8))
            b.grid(row=0, column=1, sticky="ew", padx=(8, 0))
            return a, b

        def opcao(p, k, nome, valores=None):
            label(p, nome, 13, True).pack(anchor="w", pady=(8, 4))
            if valores:
                w = ttk.Combobox(
                    p,
                    textvariable=self.layout[k],
                    state="readonly",
                    values=valores,
                    font=fonte(),
                    width=6,
                )
            else:
                w = ttk.Spinbox(
                    p,
                    textvariable=self.layout[k],
                    from_=1 if k == "copias" else 10,
                    to=999 if k == "copias" else 400,
                    font=fonte(),
                    width=5,
                )
            w.pack(fill="x")
            for e in ("<Button-4>", "<Button-5>"):
                w.bind(e, lambda e: "break")
            return w

        a, b = linha()
        self.combo(a, "PageSize", "Tamanho do papel")
        self.combo(b, "papel", "Tipo de papel")
        a, b = linha()
        self.combo(a, "qualidade", "Qualidade")
        self.combo(b, "Ink", "Modo de cor")
        a, b = linha()
        self.combo(a, "Duplex", "Impressão nos dois lados")
        opcao(b, "orientacao", "Orientação", ORIENTACOES)
        a, b = linha()
        opcao(a, "copias", "Cópias")
        opcao(b, "paginas", "Páginas por folha", PAGINAS)
        a, b = linha()
        opcao(a, "ajuste", "Dimensionamento", AJUSTES)
        self.escala = opcao(b, "escala", "Escala (%)")
        self.perfil = label(p, "", 12, True, AZUL, justify="left")
        self.perfil.pack(anchor="w", pady=(14, 6))
        self.dicas.append(self.perfil)
        a = box(p)
        a.pack(fill="x", pady=6)
        ac = botao(a, "Imprimir PDF…", lambda: self.imprimir(False), "principal")
        ac.pack(side="left")
        self.acoes.append(ac)
        botao(a, "Restaurar padrões", self.padroes, "link").pack(side="right")
        self.atalho_perfil = botao(a, "Usar perfil", lambda: self.abrir(5))
        self.atalho_perfil.pack(side="left", padx=8)

    def cores(self):
        p = self.telas[1]
        label(p, "Ajustes de cor", 18, True).pack(anchor="w")
        self.aviso_cor = label(p, "", 13, False, CINZA, wraplength=340, justify="left")
        self.aviso_cor.pack(anchor="w", pady=(8, 0))
        self.dicas.append(self.aviso_cor)
        self.controles_cor = []
        self.escalas = {}
        self.numeros = {}
        for k, n in zip(imp.AJUSTES, ("Brilho", "Contraste", "Saturação")):
            cab = box(p)
            cab.pack(fill="x", pady=(15, 0))
            label(cab, n, 14, True).pack(side="left")
            self.numeros[k] = label(cab, "0", 14, True, AZUL)
            self.numeros[k].pack(side="right")
            row = box(p)
            row.pack(fill="x", pady=6)
            self.controles_cor.extend([cab, row])
            label(row, "−25", 12, False, CINZA).pack(side="left")
            label(row, "+25", 12, False, CINZA).pack(side="right")
            v = tk.IntVar()
            self.escalas[k] = v
            tk.Scale(
                row,
                from_=-25,
                to=25,
                variable=v,
                resolution=1,
                orient="horizontal",
                showvalue=False,
                bg=AZUL,
                activebackground="#3376ef",
                troughcolor="#dde6f4",
                sliderlength=17,
                width=15,
                bd=0,
                highlightthickness=0,
                relief="flat",
                sliderrelief="flat",
                command=lambda a, key=k: self.ajustar(key),
            ).pack(fill="x", expand=True, padx=10)
        self.zerador = botao(p, "Zerar ajustes", self.zerar)
        self.zerador.pack(anchor="w", pady=15)

    def manutencao(self):
        p = self.telas[3]
        self.utilitario = None
        self.teste_png = tk.PhotoImage(file=str(imp.TESTE.with_name("teste-a4.png")))
        self.aba_atual = 0
        self.monitor(p)
        label(p, "Manutenção assistida", 17, True).pack(anchor="w", pady=(10, 0))
        self.situacao = label(p, "", 12, True, CINZA)
        self.situacao.pack(anchor="w", pady=(5, 10))
        self.botoes_manutencao = {}
        for key, info in man.ACOES.items():
            nome, funcao, menu, _ = info
            linha = box(p)
            linha.pack(fill="x", pady=(0, 9))
            c = tk.Canvas(linha, width=52, height=47, highlightthickness=0, bg=GELO)
            c.pack(side="left", padx=(0, 12))
            if key == "jatos":
                for y, cor in zip((12, 19, 26, 33), ("#008fc7", "#c42177", "#c98602", MARINHO)):
                    for x in range(10, 41, 6):
                        c.create_line(
                            x, y + (x - 10) // 7, x + 5, y + (x - 10) // 7, fill=cor, width=2
                        )
            else:
                c.create_polygon(
                    26, 6, 37, 24, 35, 32, 26, 39, 17, 32, 15, 24, fill=AZUL, smooth=True
                )
                c.create_arc(
                    20, 19, 33, 32, start=190, extent=74, style="arc", outline=BRANCO, width=2
                )
            b = botao(linha, nome + "…", lambda chave=key: self.assistente(chave), "link")
            b.pack(anchor="w")
            self.botoes_manutencao[key] = b
            label(linha, funcao + "   •   " + menu, 12, False, CINZA).pack(anchor="w", padx=15)
        linha = box(p)
        linha.pack(fill="x")
        for i, nome in enumerate(man.GUIAS):
            botao(linha, nome + "…", lambda n=nome: self.guia(n)).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=3, pady=3
            )
            linha.columnconfigure(i % 2, weight=1)
        self.dica(p, "Confirme a tarefa no utilitário da Epson ou no visor da L4260.")
        box(p, LINHA, height=1).pack(fill="x", pady=8)
        label(p, "Como avaliar o teste", 14, True).pack(anchor="w")
        self.dica(
            p,
            "Só limpe se houver falhas. Sem melhora após três ciclos, desligue a L4260 e aguarde ao menos 12 horas.",
        )
        botao(p, "Obter Epson Printer Utility…", self.obter).pack(anchor="w", pady=(0, 3))
        box(p, LINHA, height=1).pack(fill="x", pady=7)
        label(p, "Página de teste A4", 14, True).pack(anchor="w")
        self.dica(
            p, "Confira cores, nitidez e escala. Para diagnosticar os jatos, use Verificar jatos."
        )
        linha = box(p)
        linha.pack(fill="x")
        self.teste_aba = botao(linha, "Imprimir folha…", lambda: self.imprimir(True), "principal")
        self.teste_aba.pack(side="left")
        botao(linha, "Abrir PDF", lambda: webbrowser.open(imp.TESTE.as_uri()), "link").pack(
            side="left", padx=4
        )
        self.detectar()

    def detectar(self):
        presente = man.localizar()
        texto = (
            "Epson Printer Utility disponível"
            if presente
            else "Utilitário ausente • guia pelo visor disponível"
        )
        if self.demo:
            texto = "Demonstração • guia pelo visor disponível"
        self.situacao.configure(text=texto, fg=VERDE if presente and not self.demo else CINZA)
        return presente

    def obter(self):
        if msg.askokcancel(
            "Epson Printer Utility",
            "Procure L4260 no centro de downloads da Epson e escolha Linux. "
            "Se disponível, baixe o Epson Printer Utility compatível com seu sistema. "
            "No Mint ou Ubuntu de 64 bits para Intel ou AMD, escolha o arquivo .deb amd64."
            "\n\nInstale pelo gerenciador de programas e clique em Recarregar. "
            "O utilitário é separado do driver ESC/P-R.\n\nAbrir o site da Epson?",
        ):
            webbrowser.open(man.DOWNLOAD)

    def assistente(self, chave):
        nome, funcao, menu, instrucao = man.ACOES[chave]
        ok = self.detectar() and not self.demo
        janela = tk.Toplevel(self.r)
        janela.title(nome)
        janela.transient(self.r)
        janela.configure(bg=BRANCO)
        janela.resizable(False, False)
        p = box(janela)
        p.pack(padx=22, pady=18)

        def texto(s):
            label(p, s, 13, False, CINZA, wraplength=445, justify="left").pack(
                anchor="w", pady=(5, 12)
            )

        label(p, nome, 18, True).pack(anchor="w")
        texto(instrucao)
        label(p, "No computador", 14, True).pack(anchor="w")
        if ok:
            texto(
                "Abra o Epson Printer Utility. Confirme que a L4260 está selecionada e escolha “"
                + funcao
                + "”. A abertura do utilitário não inicia a operação."
            )
        else:
            texto(
                "No Epson Printer Utility, escolha a L4260 e use “"
                + funcao
                + "”. "
                + (
                    "A execução está desativada na demonstração."
                    if self.demo
                    else "O utilitário não foi localizado neste computador."
                )
            )
        label(p, "No visor da L4260", 14, True).pack(anchor="w")
        texto(
            "Abra Manutenção → "
            + menu
            + " e pressione o botão de imprimir. Siga as instruções do visor."
        )
        if chave == "limpeza":
            texto(
                "Sem melhora após três ciclos, desligue a impressora e aguarde pelo menos 12 horas antes de verificar novamente."
            )
        else:
            texto(
                "O PDF de teste A4 avalia a impressão geral. O padrão dos jatos é gerado pela impressora."
            )

        def acao():
            janela.destroy()
            if ok:
                self.abrir_utilitario()
            else:
                self.obter()

        linha = box(p)
        linha.pack(fill="x")
        botao(linha, "Abrir utilitário" if ok else "Como instalar", acao, "principal").pack(
            side="left"
        )
        botao(linha, "Fechar", janela.destroy).pack(side="right")
        janela.bind("<Escape>", lambda e: janela.destroy())
        janela.update_idletasks()
        x = max(0, self.r.winfo_rootx() + (self.r.winfo_width() - janela.winfo_reqwidth()) // 2)
        y = max(0, self.r.winfo_rooty() + (self.r.winfo_height() - janela.winfo_reqheight()) // 2)
        janela.geometry("+%d+%d" % (x, y))
        if self.escuro:
            tema(janela, True)
        janela.grab_set()
        janela.focus_set()
        return janela

    def abrir_utilitario(self):
        if self.demo:
            return
        if self.utilitario is not None and self.utilitario.poll() is None:
            msg.showinfo(
                "Epson Printer Utility",
                "O utilitário já está aberto. Use Alt+Tab para alternar para ele.",
            )
            return
        try:
            if not msg.askyesno(
                "Manutenção assistida",
                "Abrir o utilitário da Epson? Confirme o modelo e a operação na janela do fabricante.",
                default=msg.NO,
            ):
                return
            processo = self.utilitario = man.iniciar()
        except OSError as ex:
            msg.showerror("Epson Printer Utility", str(ex))
            self.detectar()
            return

        def verificar():
            status = processo.poll()
            if status is None:
                self.r.after(1500, verificar)
            elif status:
                msg.showerror(
                    "Epson Printer Utility",
                    "O programa terminou com erro. Confira o pacote da Epson e suas dependências, inclusive o Qt 5.",
                )

        self.r.after(800, verificar)

    def abrir_web(self):
        if self.demo:
            msg.showinfo(
                "Web Config", "O endereço da impressora é consultado somente fora da demonstração."
            )
            return

        def confirmar(url):
            if msg.askokcancel("Web Config", "Abrir o painel da impressora em " + url + "?"):
                webbrowser.open(url)

        nome = self.controle.fila.nome
        self.tarefa(lambda: man.web_config(imp.executar("lpstat", "-v", nome)), confirmar)

    def menu(self, k, valores, nomes, atual):
        self.menus[k] = list(valores)
        self.campos[k].configure(values=[nomes.get(v, v) for v in valores])
        self.campos[k].current(self.menus[k].index(atual))

    def documento(self):
        return {k: v.get() for k, v in self.layout.items()}

    def mudou(self):
        return self.dados() != self.base or self.documento() != self.controle.layout

    def preencher(self, dados, layout=None):
        self.inicializando = True
        for k in self.vars:
            self.vars[k].set(dados.get(k, "0"))
        for k, v in (layout or self.controle.layout).items():
            self.layout[k].set(v)
        for k, n in (("PageSize", FORMATOS), ("Ink", CORES), ("Duplex", LADOS)):
            self.menu(k, self.opcoes[k], n, dados[k])
        a, b = dividir(dados["MediaType"])
        self.menu(
            "papel", list(dict.fromkeys(dividir(s)[0] for s in self.opcoes["MediaType"])), PAPEIS, a
        )
        self.qualidade(a, "ECO" if self.layout["economia"].get() == "1" else b)
        for k in imp.AJUSTES:
            self.escalas[k].set(int(dados.get(k, "0")))
        cor = "Brightness" in dados
        self.aviso_cor.configure(
            text="A prévia é aproximada. Confira o resultado em papel."
            if cor
            else "A fila IPP selecionada não anuncia ajustes de brilho, contraste e saturação. Se disponível, selecione a fila ESC/P-R para ajustar as cores."
        )
        for i, controle in enumerate(self.controles_cor):
            if cor:
                controle.pack(fill="x", pady=6 if i % 2 else (15, 0))
            else:
                controle.pack_forget()
        if cor:
            self.zerador.pack(anchor="w", pady=15)
        else:
            self.zerador.pack_forget()
        self.inicializando = False
        self.atualizar()

    def qualidade(self, a, b):
        valores = niveis_painel(self.opcoes, a, self.vars["PageSize"].get())
        if b not in valores:
            b = "NORMAL" if "NORMAL" in valores else valores[0]
        self.menu("qualidade", valores, nomes_qualidade(self.cap.ipp), b)
        self.layout["economia"].set("1" if b == "ECO" else "0")
        nivel = "NORMAL" if b == "ECO" else b
        valor = next(s for s in self.opcoes["MediaType"] if dividir(s) == (a, nivel))
        self.vars["MediaType"].set(valor)

    def escolher(self, k):
        v = self.menus[k][self.campos[k].current()]
        if k in ("papel", "qualidade", "PageSize"):
            tipo, nivel = dividir(self.vars["MediaType"].get())
            if self.layout["economia"].get() == "1":
                nivel = "ECO"
            if k == "papel" and tipo != v:
                self.layout["gramatura"].set("")
                tipo = v
            elif k == "qualidade":
                nivel = v
            elif k == "PageSize":
                self.vars[k].set(v)
            self.qualidade(tipo, nivel)
        else:
            self.vars[k].set(v)
        self.atualizar()

    def ajustar(self, k):
        if not self.inicializando:
            self.vars[k].set(str(self.escalas[k].get()))
            self.atualizar()

    def zerar(self):
        for k in imp.AJUSTES:
            self.vars[k].set("0")
            self.escalas[k].set(0)
        self.atualizar()

    def dados(self):
        return {k: self.vars[k].get() for k in self.opcoes}

    def atualizar(self):
        d = self.dados()
        mudou = self.mudou()
        for k in imp.AJUSTES:
            self.numeros[k].configure(text=d.get(k, "0"))
        ok = self.online and not self.ocupado
        self.seletor.configure(
            state="readonly" if self.controle.filas and not self.ocupado else "disabled"
        )
        for w in self.campos.values():
            w.configure(state="disabled" if self.ocupado else "readonly")
        self.escala.configure(
            state="normal" if self.layout["ajuste"].get() == AJUSTES[2] else "disabled"
        )
        peso = self.layout["gramatura"].get()
        self.gramatura.configure(
            text=f"Gramatura • {peso} g/m²" if peso else "Gramatura do papel…",
            state="normal" if ok or (self.demo and not self.ocupado) else "disabled",
        )
        self.botoes_job()
        ativo = "#1856bd" if self.escuro else AZUL
        inativo = "#26364c" if self.escuro else "#dee7f1"
        for w in [*self.acoes, self.teste_aba]:
            w.configure(state="normal" if ok else "disabled")
            if w != self.teste:
                w.configure(bg=ativo if ok else inativo, fg=BRANCO)
        self.aplicar.configure(
            state="normal" if ok and mudou else "disabled",
            bg=ativo if ok and mudou else inativo,
            fg=BRANCO,
        )
        self.ok.configure(state="normal" if ok else "disabled")
        self.reverter.configure(state="normal" if mudou and not self.ocupado else "disabled")
        self.voltar.configure(state="normal" if ok and self.controle.antes else "disabled")
        self.definir.configure(
            state="normal" if ok and not self.controle.fila.padrao else "disabled"
        )
        self.consulta_bt.configure(state="normal" if ok and self.controle.fila.ipp else "disabled")
        self.web_bt.configure(state="normal" if ok and self.controle.fila.host else "disabled")
        texto = "Alterações pendentes" if mudou else "Preferências atuais"
        if not self.online:
            texto = "Somente simulação"
        if self.ocupado:
            texto = "Aguarde…"
        self.aviso.configure(text=texto)
        _, q = dividir(d["MediaType"])
        if self.layout["economia"].get() == "1":
            q = "ECO"
        try:
            self.cap.validar(d)
            validar_layout(self.documento(), d["MediaType"], d["PageSize"])
            nota = (
                "Opção do driver   •   " + d["MediaType"]
                if not self.cap.ipp
                else "Opções fornecidas pela fila IPP"
            )
            if q == "ECO":
                nota = "PDFs do painel mais claros • Qualidade Normal no driver"
            elif q == "DRAFT" and self.cap.ipp:
                nota = "Rascunho anunciado pelo CUPS. A impressora pode não aceitar essa qualidade."
            cor = AZUL
        except ValueError as ex:
            nota = str(ex)
            cor = "#a94117"

        if nota != self.perfil["text"]:
            self.recalcular()
        self.perfil.configure(text=nota, fg=ESCURO.get(cor, cor) if self.escuro else cor)
        self.legenda.configure(
            text=FORMATOS.get(d["PageSize"], d["PageSize"]).split("   ")[0]
            + "   •   "
            + nomes_qualidade(self.cap.ipp).get(q, q)
        )
        self.resumo.configure(
            text=CORES.get(d["Ink"], d["Ink"]) + "\n" + LADOS.get(d["Duplex"], "")
        )
        if self.aba_atual == 4:
            self.preview.delete("all")
            self.preview.create_rectangle(0, 0, 238, 308, fill="#e6edf5", width=0)
            if self.miniatura:
                self.preview.create_image(119, 154, image=self.miniatura)
            else:
                self.preview.create_text(
                    119, 154, text="Gerando prévia…", fill=MARINHO, font=fonte(13)
                )
            self.legenda.configure(text=pdf.TESTES[self.codigo][0])
            lado = "Frente e verso" if self.codigo == "duplex" else "Somente frente"
            modo = imp.configurar_teste(d, self.codigo)["Ink"]
            self.resumo.configure(text=f"A4  •  {CORES.get(modo, modo)}  •  100%\n{lado}")
            self.nota_previa.configure(text=f"Prévia do PDF   •   Pág. {self.pagina}")
        elif self.aba_atual == 3:
            self.preview.delete("all")
            self.preview.create_rectangle(0, 0, 238, 308, fill="#e6edf5", width=0)
            self.preview.create_image(119, 154, image=self.teste_png)
            self.legenda.configure(text="Teste A4   •   1 página")
            self.resumo.configure(
                text="Papel comum  •  "
                + CORES.get(d["Ink"], d["Ink"])
                + "\nSomente frente  •  100%"
            )
            self.nota_previa.configure(text="Miniatura do PDF original")
        else:
            self.desenhar({**dict.fromkeys(imp.AJUSTES, "0"), **d})
            layout = self.documento()
            escala = layout["escala"] if layout["ajuste"] == AJUSTES[2] else ""
            rodape = "Prévia ilustrativa  •  " + layout["orientacao"]
            if escala and escala.isascii() and escala.isdigit() and len(escala) <= 3:
                rodape = (
                    "Escala de "
                    + escala
                    + "%"
                    + ("  •  Pode haver cortes" if int(escala) > 100 else "")
                )
            self.nota_previa.configure(text=rodape)
            self.resumo.configure(
                text=self.resumo["text"]
                + "\n"
                + layout["paginas"]
                + " pág./folha   •   "
                + layout["copias"][:3]
                + (" cópia" if layout["copias"] == "1" else " cópias")
            )
        for i, b in enumerate(self.abas):
            ativo = i == self.aba_atual
            b.configure(
                bg=(ESCURO[GELO] if ativo else ESCURO[BRANCO])
                if self.escuro
                else (GELO if ativo else BRANCO),
                fg=(ESCURO[AZUL] if ativo else ESCURO[CINZA])
                if self.escuro
                else (AZUL if ativo else CINZA),
            )

    def desenhar(self, d):
        c = self.preview
        c.delete("all")

        def cor(hexadecimal):
            rgb = [int(hexadecimal[i : i + 2], 16) for i in (1, 3, 5)]
            cinza = sum(a * b for a, b in zip(rgb, (0.299, 0.587, 0.114)))
            sat = 0 if d["Ink"] == "MONO" else 1 + int(d["Saturation"]) / 25

            def calc(v):
                v = cinza + (v - cinza) * sat
                return max(
                    0,
                    min(
                        255,
                        round(
                            128
                            + (v - 128) * (1 + int(d["Contrast"]) / 35)
                            + int(d["Brightness"]) * 2.8
                        ),
                    ),
                )

            valores = tuple(map(calc, rgb))
            if self.layout["economia"].get() == "1":
                valores = tuple(round(v + (255 - v) * OPACIDADE) for v in valores)
            return "#%02x%02x%02x" % valores

        def ret(x, y, X, Y, f):
            c.create_rectangle(x, y, X, Y, fill=f, width=0)

        ret(0, 0, 238, 308, "#f3f6fb")
        if d["Duplex"] != "None":
            c.create_rectangle(39, 27, 220, 290, fill="#e1ebff", outline="#b4c9e9")
        ret(30, 25, 215, 287, "#d6deeb")
        c.create_rectangle(26, 21, 211, 283, fill="white", outline="#c8d6e9")
        c.create_text(42, 47, text="Aa", anchor="w", font=fonte(21, True), fill=cor(MARINHO))
        for y, w in ((42, 118), (50, 85)):
            ret(78, y, 78 + w, y + 3, cor("#9eafc2"))
        ret(42, 68, 196, 176, cor("#b7e4f6"))
        c.create_oval(140, 78, 173, 111, fill=cor("#ffad32"), width=0)
        for pts, col in [
            ((42, 129, 86, 83, 140, 136, 196, 99, 196, 146, 42, 146), "#6388ce"),
            ((42, 127, 62, 107, 114, 139, 154, 110, 196, 136, 196, 152, 42, 152), "#214177"),
        ]:
            c.create_polygon(*pts, fill=cor(col))
        ret(42, 143, 196, 176, cor("#18a5b4"))
        for i in range(4):
            ret(137 + i * 4, 147 + i * 7, 174 - i * 3, 149 + i * 7, cor("#fde1a6"))
        c.create_polygon(42, 129, 119, 159, 65, 165, 42, 176, fill=cor("#116451"))
        for i, f in enumerate(("#00a9d8", "#e32a83", "#ffcd24", "#1c273a")):
            ret(42 + i * 39, 188, 79 + i * 39, 205, cor(f))
        for i in range(11):
            ret(42 + i * 14, 211, 56 + i * 14, 223, cor("#" + ("%02x" % (240 - 23 * i)) * 3))
        for i, w in enumerate((154, 128, 144, 96)):
            ret(42, 235 + i * 7, 42 + w, 238 + i * 7, cor("#869ab4"))
        proporcoes = {
            "4X6FULL": 0.667,
            "2L": 0.702,
            "B5": 0.708,
            "B6": 0.708,
            "L": 0.701,
            "INDEX5": 0.714,
            "8x10": 0.8,
            "4X7": 0.571,
            "Postcard": 0.676,
            "ENV10": 0.434,
            "EnvDL": 0.5,
            "ENVC6": 0.704,
            "Letter": 0.773,
            "Legal": 0.607,
            "16K": 0.722,
        }
        proporcao = proporcoes.get(d["PageSize"].lstrip("T"), 0.707)
        layout = self.documento()
        if layout["orientacao"] == "Paisagem":
            proporcao = 1 / proporcao
        h = min(1, 214 / (185 * proporcao / 0.707))
        w = h * proporcao / 0.707
        itens = c.find_all()[1:]
        for item in itens:
            c.scale(item, 119, 152, w, h)
        n = int(layout["paginas"])
        col, lin = {1: (1, 1), 2: (1, 2), 4: (2, 2), 6: (2, 3), 9: (3, 3), 16: (4, 4)}[n]
        if proporcao > 1:
            col, lin = lin, col
        fator = 1
        if (
            layout["ajuste"] == "Escala personalizada"
            and layout["escala"].isascii()
            and layout["escala"].isdigit()
            and len(layout["escala"]) <= 3
        ):
            fator = max(0.1, min(1, int(layout["escala"]) / 100))
        if n > 1 or fator < 1:
            for item in itens[3 if d["Duplex"] != "None" else 2 :]:
                if c.type(item) == "text":
                    c.delete(item)
                    continue
                c.scale(item, 119, 152, fator / col, fator / lin)
                for i in range(1, n):
                    novo = getattr(c, "create_" + c.type(item))(
                        *c.coords(item), fill=c.itemcget(item, "fill"), width=0
                    )
                    c.move(novo, 185 * w * (i % col) / col, 262 * h * (i // col) / lin)
            for item in c.find_all()[4 if d["Duplex"] != "None" else 3 :]:
                c.move(item, -185 * w * (col - 1) / (2 * col), -262 * h * (lin - 1) / (2 * lin))

    def tarefa(self, fn, concluir, erro=None):
        if self.ocupado:
            return
        self.ocupado = True
        self.atualizar()
        q = queue.Queue()

        def rodar():
            try:
                q.put((True, fn()))
            except Exception as ex:
                q.put((False, str(ex)))

        def conferir():
            try:
                ok, res = q.get_nowait()
            except queue.Empty:
                self.r.after(70, conferir)
                return
            self.ocupado = False
            if ok:
                concluir(res)
            elif erro:
                erro(res)
            else:
                msg.showerror("Falha na operação", res)
            self.atualizar()

        threading.Thread(target=rodar, daemon=True).start()
        self.r.after(70, conferir)

    def descartar(self):
        return not self.mudou() or msg.askyesno(
            "Alterações pendentes", "Descartar as alterações ainda não aplicadas?", default=msg.NO
        )

    def recarregar(self, nome=None):
        self.detectar()
        if self.ocupado or not self.descartar():
            self.seletor.set(self.controle.fila.nome)
            return
        self.geracao += 1
        if not nome and self.online:
            nome = self.controle.fila.nome
        self.online = False
        self.jobs.delete(*self.jobs.get_children())
        self.job_estados.clear()
        self.fila_resumo.configure(text="")
        self.estado_fila.configure(text="")
        self.exibir_estado(None, "Consultando o equipamento…")

        def falha(txt):
            self.online = False
            self.estado.configure(text="Fila indisponível", fg="#c7693c")
            self.conexao.configure(text="Simulação local")
            self.cap = imp.obter(self.controle.fila, True)
            self.opcoes, self.base = self.cap.opcoes, self.cap.atuais
            self.preencher(self.base)
            self.exibir_estado(None, "Sem comunicação com a fila")
            msg.showwarning(
                "Fila indisponível",
                txt
                + "\n\nSelecione outra fila ou clique em Recarregar. Aplicar e imprimir estão desativados.",
            )

        def pronto(resultado):
            self.seletor.configure(values=[f.nome for f in resultado[0]])
            f = resultado[1]
            self.seletor.set(f.nome)
            self.diagnostico.configure(
                text="Demonstração com opções simuladas"
                if self.demo
                else f"{f.driver}\n{f.protocolo}  •  {f.host or 'Endereço gerenciado pelo CUPS'}"
                + ("  •  Padrão" if f.padrao else "")
                + "\n"
                + platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
                + "  •  "
                + platform.machine()
            )
            try:
                self.controle.selecionar(resultado)
            except RuntimeError as exc:
                falha(str(exc))
                return
            self.cap = self.controle.cap
            self.mostrar_historico()
            self.opcoes, self.base = self.cap.opcoes, self.cap.atuais
            self.online = not self.demo
            self.estado.configure(
                text="Demonstração" if self.demo else "CUPS • conectado",
                fg=VERDE if not self.escuro else "#57d9b0",
            )
            self.conexao.configure(
                text=("ESC/P-R" if f.escpr else "IPP")
                + "   •   "
                + ("Simulação" if self.demo else f.protocolo)
            )
            self.preencher(self.base)
            if nome and nome == f.nome:
                self.repo.definir("fila", nome)
            self.atualizar_fila()
            self.ler_estado()
            if self.aba_atual == 4:
                self.atualizar_teste()
            self.recalcular()

        self.tarefa(lambda: self.controle.buscar(nome), pronto, falha)

    def desfazer(self):
        if not self.ocupado:
            self.preencher(self.base)

    def padroes(self):
        if not self.ocupado:
            try:
                dados, layout = self.cap.perfil(
                    {
                        **PADRAO,
                        "PageSize": "A4",
                        "MediaType": "PLAIN_NORMAL",
                        "Ink": "COLOR",
                        "Duplex": "None",
                    }
                )
            except ValueError:
                dados, layout = self.base, PADRAO
            self.preencher(dados, layout)

    def restaurar(self):
        if self.controle.antes and not self.ocupado and self.descartar():
            self.preencher(*self.cap.perfil(self.controle.antes))
            self.abrir(0)

    def salvar(self, fechar=False):
        if self.ocupado or not self.online:
            return
        if not self.mudou():
            if fechar:
                self.fechar()
            return
        dados, layout = self.dados(), self.documento()
        try:
            self.cap.validar(dados)
            validar_layout(layout, dados["MediaType"], dados["PageSize"])
        except ValueError as exc:
            msg.showerror("Verifique as preferências", str(exc))
            return

        def pronto(valores):
            self.controle.salvo(valores, layout)
            self.base = valores
            if fechar:
                self.r.after_idle(self.fechar)
            else:
                self.r.after(
                    50,
                    lambda: (
                        self.aviso.configure(text="Preferências salvas")
                        if not self.mudou()
                        else None
                    ),
                )

        self.tarefa(lambda: imp.aplicar(dados, self.base, self.controle.fila), pronto)

    def imprimir(self, teste):
        if self.ocupado or not self.online:
            return
        codigo = "original" if teste is True else teste
        dados = self.dados()
        layout = self.documento()
        if codigo:
            dados = imp.configurar_teste(dados, codigo)
            layout = PADRAO.copy()
        try:
            self.cap.validar(dados)
            validar_layout(layout, dados["MediaType"], dados["PageSize"])
        except ValueError as exc:
            msg.showerror("Verifique as preferências", str(exc))
            return
        arquivo = (
            imp.TESTE
            if codigo
            else filedialog.askopenfilename(
                title="Escolha um PDF", filetypes=[("Documento PDF", "*.pdf *.PDF")]
            )
        )
        if not arquivo:
            return
        a, b = dividir(dados["MediaType"])
        titulo = pdf.TESTES[codigo][0] if codigo else Path(arquivo).name
        resumo = f"Enviar {layout['copias']} cópia(s) para {self.controle.fila.nome}?\n\n{titulo}\n"
        if layout["economia"] == "1":
            b = "ECO"
            resumo += "Cópia mais clara em qualidade Normal. Confira a legibilidade de códigos e textos pequenos.\n"
        qualidade = nomes_qualidade(self.cap.ipp).get(b, b)
        resumo += f"{dados['PageSize']} • {PAPEIS.get(a, a)} • {qualidade}\n{CORES.get(dados['Ink'])} • {LADOS.get(dados['Duplex'])}\n"
        if layout["gramatura"]:
            resumo += f"Gramatura informada no painel • {layout['gramatura']} g/m²\n"
        ajuste = layout["escala"] + "%" if layout["ajuste"] == AJUSTES[2] else layout["ajuste"]
        resumo += f"{layout['orientacao']} • {layout['paginas']} pág./folha • {ajuste}\n\n"
        resumo += (
            "Coloque papel comum A4. Impressão a 100% sem alterar suas preferências."
            if codigo
            else "Todas as páginas do PDF serão enviadas."
        )
        if not msg.askyesno("Confirmar impressão", resumo, default=msg.NO):
            return

        def pronto(resposta):
            self.controle.registrar(resposta)
            self.mostrar_historico()
            self.atualizar_fila()
            msg.showinfo("Enviado à fila", "O CUPS recebeu o trabalho.\n\n" + resposta)

        self.tarefa(lambda: self.controle.enviar(dados, layout, arquivo, codigo), pronto)

    def fechar(self):
        if self.ocupado:
            msg.showinfo("Aguarde", "Aguarde a resposta do CUPS.")
            return
        if self.descartar():
            self.controle.fechar()
            self.r.destroy()


def main():
    if "--diagnostico" in sys.argv:
        from app.services.diagnostico import executar

        executar()
        return
    r = tk.Tk(className="PainelL4260")
    Painel(r, "--demo" in sys.argv)
    r.mainloop()


if __name__ == "__main__":
    main()
