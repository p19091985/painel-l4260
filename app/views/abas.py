"""Abas adicionais do Painel e atualização assíncrona dos indicadores."""

import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tempfile import TemporaryDirectory
from tkinter import filedialog, simpledialog, ttk
from tkinter import messagebox as msg
from urllib.parse import quote

from PIL import ImageTk

import impressora as imp
import manutencao as man
from app.drivers import cups_linux as cups
from app.services import estado_ipp as ipp
from app.services import testes_pdf as pdf
from app.views.estilo import AZUL, CINZA, GELO, botao, box, label, tema


def tabela(p, colunas, altura):
    quadro = box(p)
    quadro.pack(fill="x", pady=6)
    t = ttk.Treeview(
        quadro,
        columns=list(range(len(colunas))),
        show="headings",
        height=altura,
        selectmode="browse",
    )
    barra = ttk.Scrollbar(quadro, orient="vertical", command=t.yview)
    t.configure(yscrollcommand=barra.set)
    barra.pack(side="right", fill="y")
    t.pack(fill="x", expand=True)
    for i, (texto, largura) in enumerate(colunas):
        t.heading(i, text=texto, anchor="w")
        t.column(i, width=largura, minwidth=36, stretch=True)
    return t


class Abas:
    def consultar(self, chave, funcao, pronto):
        ident = (self.geracao, chave)
        if ident in self.rodando:
            return
        self.rodando.add(ident)

        def trabalho():
            try:
                valor, erro = funcao(), None
            except Exception as exc:
                valor, erro = None, str(exc)
            self.fundo.put((ident, pronto, valor, erro))

        threading.Thread(target=trabalho, daemon=True).start()

    def receber(self):
        while not self.fundo.empty():
            ident, pronto, valor, erro = self.fundo.get_nowait()
            self.rodando.discard(ident)
            if ident[0] == self.geracao:
                pronto(valor, erro)
        self.r.after(100, self.receber)

    def ciclo(self):
        self.atualizar_fila()
        if self.aba_atual == 3:
            self.ler_estado()
        self.r.after(12000, self.ciclo)

    def fila(self):
        p = self.telas[2]
        label(p, "Impressão e fila", 18, True).pack(anchor="w")
        self.diagnostico = label(p, "", 12, False, CINZA, justify="left")
        self.diagnostico.pack(anchor="w", pady=6)
        self.dicas.append(self.diagnostico)
        self.estado_fila = label(p, "", 12, True, AZUL, justify="left")
        self.estado_fila.pack(anchor="w", pady=(0, 4))
        self.dicas.append(self.estado_fila)
        self.jobs = tabela(p, [("Nº", 48), ("Documento", 190), ("Estado", 94), ("KiB", 55)], 4)
        self.jobs.bind("<<TreeviewSelect>>", lambda e: self.botoes_job())
        self.job_estados = {}
        self.operacoes = []
        self.bt_job = {}
        linha = box(p)
        linha.pack(fill="x")
        for acao in ("Pausar", "Retomar", "Cancelar"):
            b = botao(linha, acao, lambda a=acao: self.acao_job(a))
            b.pack(side="left", padx=(0, 6))
            self.bt_job[acao] = b
        botao(linha, "Atualizar", self.atualizar_fila, "link").pack(side="right")
        self.botoes_job()
        label(p, "Histórico local do painel", 14, True).pack(anchor="w", pady=(14, 0))
        self.historico = tabela(p, [("Data", 172), ("Nº", 50), ("Ação", 165)], 3)
        linha = box(p)
        linha.pack(fill="x", pady=(6, 2))
        ac = botao(linha, "Imprimir PDF…", lambda: self.imprimir(False), "principal")
        ac.pack(side="left")
        self.acoes.append(ac)
        self.voltar = botao(linha, "Recuperar ajustes anteriores", self.restaurar)
        self.voltar.pack(side="left", padx=6)
        linha = box(p)
        linha.pack(fill="x")
        self.definir = botao(linha, "Definir como padrão", self.definir_padrao)
        self.definir.pack(side="left")
        botao(
            linha,
            "Abrir CUPS",
            lambda: webbrowser.open(
                "http://localhost:631/printers/" + quote(self.controle.fila.nome, safe="")
            ),
            "link",
        ).pack(side="left")
        botao(linha, "Web Config", self.abrir_web, "link").pack(side="left")
        self.dica(
            p,
            "Aplicar grava o papel e as cores na conta do CUPS. Cópias, orientação e escala valem para os PDFs enviados por este painel.",
        )

    def mostrar_historico(self):
        self.historico.delete(*self.historico.get_children())
        for linha in self.repo.historico(self.controle.fila.nome):
            self.historico.insert("", "end", values=linha)

    def atualizar_fila(self):
        if self.demo or not self.online or self.ocupado:
            return
        nome = self.controle.fila.nome

        def pronto(dados, erro):
            selecao = self.jobs.selection()
            self.jobs.delete(*self.jobs.get_children())
            self.job_estados.clear()
            if erro:
                self.estado_fila.configure(text="Falha ao consultar o CUPS. " + erro)
                self.fila_resumo.configure(text="Fila indisponível")
                self.estado.configure(text="CUPS sem resposta", fg="#c7693c")
            else:
                atributos, jobs = dados
                self.operacoes = atributos.get("operations-supported", [])
                estado = {3: "Livre", 4: "Imprimindo", 5: "Pausada"}.get(
                    atributos.get("printer-state"), "Desconhecida"
                )
                avisos = ipp.avisos(atributos.get("printer-state-reasons"))
                if atributos.get("printer-is-accepting-jobs") is False:
                    avisos += ("Fila recusando trabalhos",)
                self.estado_fila.configure(text="  •  ".join((estado, *avisos)))
                for numero, titulo, situacao, tamanho in jobs:
                    self.jobs.insert(
                        "",
                        "end",
                        iid=str(numero),
                        values=(numero, titulo, cups.ESTADOS.get(situacao, "Em espera"), tamanho),
                    )
                    self.job_estados[str(numero)] = situacao
                if selecao and selecao[0] in self.job_estados:
                    self.jobs.selection_set(selecao[0])
                n = len(jobs)
                self.fila_resumo.configure(
                    text=f"{n} trabalho" + (" pendente" if n == 1 else "s pendentes")
                )
                self.estado.configure(
                    text=f"CUPS • {estado}",
                    fg="#c7693c"
                    if avisos or estado == "Pausada"
                    else ("#57d9b0" if self.escuro else "#116b58"),
                )
            self.botoes_job()

        self.consultar("jobs", lambda: cups.fila_atual(nome), pronto)

    def botoes_job(self):
        selecao = self.jobs.selection()
        estado = self.job_estados.get(selecao[0]) if selecao else None
        for chave, op, valido in (
            ("Pausar", 12, estado == 3),
            ("Retomar", 13, estado == 4),
            ("Cancelar", 8, estado in (3, 4, 5, 6)),
        ):
            ok = self.online and not self.ocupado and op in self.operacoes and valido
            self.bt_job[chave].configure(state="normal" if ok else "disabled")

    def acao_job(self, acao):
        if not self.online or self.ocupado or not self.jobs.selection():
            return
        n = int(self.jobs.selection()[0])
        nome = self.controle.fila.nome
        if not msg.askyesno("Gerenciar fila", f"{acao} o trabalho {n} em {nome}?", default=msg.NO):
            return

        def pronto(_):
            self.repo.registrar(
                nome, n, {"Pausar": "Retido", "Retomar": "Liberado", "Cancelar": "Cancelado"}[acao]
            )
            self.mostrar_historico()
            self.atualizar_fila()

        self.tarefa(lambda: cups.gerenciar(nome, n, acao), pronto)

    def definir_padrao(self):
        f = self.controle.fila
        if (
            self.online
            and self.descartar()
            and msg.askyesno(
                "Impressora padrão",
                f"Usar {f.nome} como padrão do CUPS para sua conta?",
                default=msg.NO,
            )
        ):
            self.desfazer()
            self.tarefa(lambda: imp.padrao(f), lambda _: self.recarregar(f.nome))

    def monitor(self, p):
        label(p, "Estado da impressora", 18, True).pack(anchor="w")
        self.consumiveis = box(p, GELO)
        self.consumiveis.pack(fill="x", pady=(10, 3))
        self.detalhes = label(self.consumiveis, "Aguardando consulta…", 13, True, justify="left")
        self.detalhes.pack(anchor="w", padx=12, pady=10)
        self.dicas.append(self.detalhes)
        self.barras = box(self.consumiveis)
        self.barras.pack(fill="x", padx=12)
        linha = box(p)
        linha.pack(fill="x")
        self.consulta_bt = botao(linha, "Consultar IPP", self.ler_estado)
        self.consulta_bt.pack(side="left")
        self.web_bt = botao(linha, "Abrir Web Config", self.abrir_web, "link")
        self.web_bt.pack(side="left")

    def exibir_estado(self, estado, erro):
        for filho in self.barras.winfo_children():
            filho.destroy()
        if erro:
            self.detalhes.configure(text=erro)
        else:
            itens = [estado.situacao, *estado.avisos]
            if estado.firmware:
                itens.append("Firmware " + estado.firmware)
            itens.extend(f"{n} {v}" for n, v in estado.contadores)
            self.detalhes.configure(text="  •  ".join(itens))
            cores = {
                "Preto": "#293849",
                "Ciano": "#009eca",
                "Magenta": "#d1327c",
                "Amarelo": "#e8b11b",
            }
            for i, (nome, nivel) in enumerate(estado.niveis):
                f = box(self.barras)
                f.grid(row=i // 4, column=i % 4, sticky="ew", padx=2, pady=4)
                self.barras.columnconfigure(i % 4, weight=1, uniform="niveis")
                label(f, f"{nome}  {nivel}%", 12, True).pack(anchor="w")
                c = tk.Canvas(f, width=70, height=7, bg="#cbd6e5", highlightthickness=0)
                c.pack(fill="x", expand=True, pady=5)
                tinta = cores.get(nome, AZUL)

                def tamanho(e, v=nivel, cor=tinta):
                    e.widget.delete("all")
                    e.widget.create_rectangle(0, 0, e.width * v / 100, 7, width=0, fill=cor)

                c.bind("<Configure>", tamanho)
            if estado.niveis:
                label(self.barras, "Estimativas IPP. Confira os tanques.", 11, False, CINZA).grid(
                    row=(len(estado.niveis) + 3) // 4,
                    column=0,
                    columnspan=4,
                    pady=(0, 9),
                    sticky="w",
                )
        if self.escuro:
            tema(self.barras, True)
        self.recalcular()

    def ler_estado(self):
        f = self.controle.fila
        if self.demo:
            self.exibir_estado(None, "Modo de demonstração • sem consulta de rede")
        elif not self.online or not f.ipp:
            self.exibir_estado(None, "Sem endereço IPP direto. Confira o visor da impressora.")
        else:
            self.consultar("ipp", lambda: ipp.consultar(f.ipp), self.exibir_estado)

    def guia(self, nome):
        if msg.askyesno(
            nome,
            man.GUIAS[nome] + "\n\nEste guia não executa a operação. Abrir o manual da L4260?",
            default=msg.NO,
        ):
            webbrowser.open(man.MANUAL_L4260)

    def testes(self):
        p = self.telas[4]
        label(p, "Testes de impressão", 18, True).pack(anchor="w")
        self.dica(p, "Escolha um teste para conferir o PDF antes de imprimir ou exportar.")
        self.lista_pdf = tabela(p, [("Teste gráfico", 190), ("Páginas", 85)], 8)
        for k, (titulo, _) in pdf.TESTES.items():
            self.lista_pdf.insert("", "end", iid=k, values=(titulo, 2 if k == "duplex" else 1))
        self.lista_pdf.selection_set("original")
        self.codigo = "original"
        self.miniatura = None
        self.pagina = 1
        self.lista_pdf.bind("<<TreeviewSelect>>", self.mudar_teste)
        self.instrucao = label(p, "", 13, True, AZUL, justify="left")
        self.instrucao.pack(anchor="w", pady=(8, 6))
        self.dicas.append(self.instrucao)
        self.dica(
            p,
            "Uma cópia em A4 comum, a 100%. O driver pode misturar tintas. Use Manutenção para verificar os jatos reais.",
        )
        linha = box(p)
        linha.pack(fill="x", pady=6)
        self.imprime_pdf = botao(
            linha, "Imprimir…", lambda: self.imprimir(self.codigo), "principal"
        )
        self.imprime_pdf.pack(side="left")
        self.acoes.append(self.imprime_pdf)
        botao(linha, "Exportar PDF…", self.exportar_pdf).pack(side="left", padx=6)
        botao(linha, "Ampliar", self.ampliar, "link").pack(side="left")
        self.virar = botao(p, "Ver verso", self.outra_pagina, "link")

    def mudar_teste(self, *_):
        if not self.lista_pdf.selection():
            return
        self.codigo = self.lista_pdf.selection()[0]
        self.pagina = 1
        self.atualizar_teste()

    def outra_pagina(self):
        self.pagina = 3 - self.pagina
        self.atualizar_teste()

    def atualizar_teste(self):
        codigo, pagina = self.codigo, self.pagina
        if codigo == "duplex":
            self.virar.configure(text="Ver verso" if pagina == 1 else "Ver frente")
            self.virar.pack(anchor="w")
        else:
            self.virar.pack_forget()
        self.instrucao.configure(text=pdf.TESTES[codigo][1])
        self.recalcular()
        self.miniatura = None
        self.atualizar()

        def renderizar():
            with TemporaryDirectory() as d:
                return pdf.visualizar(pdf.gerar(codigo, Path(d) / "folha.pdf"), pagina)

        def pronto(im, erro):
            if (codigo, pagina) != (self.codigo, self.pagina):
                return
            if erro:
                self.instrucao.configure(text=erro)
                return
            im.thumbnail((230, 300))
            self.miniatura = ImageTk.PhotoImage(im)
            self.atualizar()

        self.consultar(("pdf", codigo, pagina), renderizar, pronto)

    def exportar_pdf(self):
        caminho = filedialog.asksaveasfilename(
            title="Exportar teste",
            initialfile="teste-" + self.codigo + ".pdf",
            defaultextension=".pdf",
            filetypes=[("Documento PDF", "*.pdf")],
        )
        if caminho:
            try:
                pdf.gerar(self.codigo, caminho)
            except (ValueError, OSError) as exc:
                msg.showerror("Exportar teste", str(exc))

    def ampliar(self):
        destino = Path(self.controle.temp.name) / (self.codigo + ".pdf")
        webbrowser.open(pdf.gerar(self.codigo, destino).as_uri())

    def perfis(self):
        p = self.telas[5]
        label(p, "Perfis de impressão", 18, True).pack(anchor="w")
        self.dica(
            p,
            "Carregue um perfil, ajuste as opções na aba Principal e volte aqui para salvar as alterações.",
        )
        self.lista_perfis = tabela(p, [("Perfil", 230), ("Papel", 90), ("Cópias", 55)], 9)
        self.lista_perfis.bind("<Double-1>", lambda _: self.acao_perfil("Usar"))
        self.listar_perfis()
        botoes = ("Usar", "Criar", "Editar", "Duplicar", "Excluir", "Importar", "Exportar")
        grade = box(p)
        grade.pack(fill="x", pady=8)
        for i, acao in enumerate(botoes):
            botao(
                grade, acao, lambda a=acao: self.acao_perfil(a), "principal" if not i else "normal"
            ).grid(row=i // 4, column=i % 4, sticky="ew", padx=2, pady=3)
            grade.columnconfigure(i % 4, weight=1)
        self.dica(
            p,
            "Criar copia os ajustes exibidos. Editar permite renomear e substituir os ajustes. Usar só carrega os valores. Clique em Aplicar para gravá-los.",
        )

    def listar_perfis(self, selecionar=None):
        self.lista_perfis.delete(*self.lista_perfis.get_children())
        for nome in self.repo.nomes():
            dados = self.repo.abrir(nome)
            item = self.lista_perfis.insert(
                "", "end", values=(nome, dados["PageSize"], dados["copias"])
            )
            if nome == selecionar:
                self.lista_perfis.selection_set(item)
                self.lista_perfis.see(item)

    def acao_perfil(self, acao):
        if self.ocupado:
            return
        selecao = self.lista_perfis.selection()
        if acao not in ("Criar", "Importar") and not selecao:
            msg.showinfo("Perfis", "Selecione um perfil.")
            return
        nome = str(self.lista_perfis.item(selecao[0], "values")[0]) if selecao else None
        try:
            if acao == "Usar":
                driver, layout = self.cap.perfil(self.repo.abrir(nome))
                if self.descartar():
                    self.preencher(driver, layout)
                    self.abrir(0)
                return
            if acao == "Excluir":
                if msg.askyesno("Perfis", f"Excluir o perfil “{nome}”?", default=msg.NO):
                    self.repo.excluir(nome)
                    self.listar_perfis()
                return
            if acao == "Exportar":
                arquivo = filedialog.asksaveasfilename(
                    initialfile="perfil.json",
                    defaultextension=".json",
                    filetypes=[("Perfil JSON", "*.json")],
                )
                if arquivo:
                    self.repo.exportar(nome, arquivo)
                return
            if acao == "Importar":
                arquivo = filedialog.askopenfilename(filetypes=[("Perfil JSON", "*.json")])
                if not arquivo:
                    return
                sugestao, dados = self.repo.importar(arquivo)
            elif acao == "Duplicar":
                sugestao, dados = nome + " (cópia)", self.repo.abrir(nome)
            else:
                sugestao = nome if acao == "Editar" else ""
                dados = {**self.dados(), **self.documento()}
            if acao != "Duplicar":
                self.cap.perfil(dados)
            novo = simpledialog.askstring(
                acao + " perfil", "Nome do perfil", initialvalue=sugestao, parent=self.r
            )
            if novo is None:
                return
            if acao == "Editar" and not msg.askyesno(
                "Editar", f"Substituir “{nome}” pelos ajustes atuais?", default=msg.NO
            ):
                return
            self.listar_perfis(self.repo.salvar(novo, dados, nome if acao == "Editar" else None))
        except (ValueError, OSError) as exc:
            msg.showerror("Perfis", str(exc))
