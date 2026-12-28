#!/usr/bin/env python3
"""Painel independente para a Epson EcoTank L4260 e o CUPS."""
import sys, webbrowser, threading, queue
import tkinter as tk
from tkinter import ttk, messagebox as msg, filedialog
from pathlib import Path
import impressora as imp
import manutencao as man

AZUL="#1756ca"; MARINHO="#122b4c"; CINZA="#506782"; FUNDO="#f0f4f9"; LINHA="#d6e0ec"
BRANCO="#ffffff"; GELO="#e9f1ff"; VERDE="#116b58"
PAPEIS={"PLAIN":"Papel comum","LETTERHEAD":"Papel timbrado","SFINE":"Epson Super Fine",
        "PMMATT":"Premium Presentation Matte","PLATINA":"Ultra Glossy (PLATINA)",
        "PMPHOTO":"Premium Glossy","PSGLOS":"Premium Semigloss","LCPP":"Fotográfico brilhante (LCPP)","ENV":"Envelope"}
QUAL={"NORMAL":"Normal","HIGH":"Alta","DRAFT":"Rascunho"}
CORES={"COLOR":"Colorido","MONO":"Escala de cinza"}
LADOS={"None":"Somente frente","DuplexNoTumble":"Frente e verso • borda longa","DuplexTumble":"Frente e verso • borda curta"}
FORMATOS={"A4":"A4   (210 × 297 mm)","TA4":"A4 sem margens (TA4)","Letter":"Carta","Legal":"Ofício americano",
          "4X6FULL":"10 × 15 cm (4 × 6 pol.)","T4X6FULL":"10 × 15 cm sem margens","TLetter":"Carta sem margens",
          "A5":"A5   (148 × 210 mm)","A6":"A6   (105 × 148 mm)","EnvDL":"Envelope DL","ENV10":"Envelope nº 10",
          "ENVC6":"Envelope C6","Postcard":"Cartão postal"}
def dividir(s):
    a,sep,b=s.rpartition("_")
    return (a,b) if sep else (s,"NORMAL")
def fonte(t=14,b=False):
    return ("DejaVu Sans",-t,"bold" if b else "normal")
def box(p,cor=None,**kw):
    return tk.Frame(p,bg=cor or p["bg"],**kw)
def label(p,texto,t=14,b=False,cor=MARINHO,**kw):
    return tk.Label(p,text=texto,font=fonte(t,b),fg=cor,bg=p["bg"],bd=0,highlightthickness=0,
                    padx=0,pady=0,**kw)
def botao(p,texto,fn,tipo="normal"):
    cor,fg,ativo={"normal":(FUNDO,MARINHO,"#dbe7fa"),"principal":(AZUL,BRANCO,"#103f9e"),
        "link":(p["bg"],AZUL,GELO),"aba":(p["bg"],CINZA,GELO)}[tipo]
    return tk.Button(p,text=texto,command=fn,bd=0,relief="flat",font=fonte(13,True),bg=cor,fg=fg,
        activebackground=ativo,activeforeground=fg,cursor="hand2",padx=14,pady=10,
        disabledforeground="#7086a1",highlightthickness=1,highlightbackground=p["bg"],highlightcolor="#6aa3ff")
def icone(c):
    c.create_rectangle(0,0,50,50,fill=AZUL,width=0)
    c.create_rectangle(13,8,37,18,fill=BRANCO,width=0)
    c.create_rectangle(7,19,43,34,fill=BRANCO,width=0)
    c.create_rectangle(12,27,38,36,fill=AZUL,width=0)
    c.create_rectangle(14,29,36,42,fill=BRANCO,width=0)
    c.create_oval(36,21,40,25,fill=AZUL,width=0)
    for y in (33,37):c.create_line(17,y,32,y,fill=AZUL,width=2)

class Painel:
    def __init__(self,raiz,demo=False):
        self.r=raiz; self.demo=demo; self.online=False; self.ocupado=False
        self.anterior=None; self.inicializando=True
        raiz.title("Preferências de impressão  •  L4260")
        raiz.configure(bg=FUNDO)
        raiz.geometry("%dx%d"%(min(930,raiz.winfo_screenwidth()-30),min(697,raiz.winfo_screenheight()-72)))
        raiz.minsize(660,490)
        raiz.protocol("WM_DELETE_WINDOW",self.fechar)
        raiz.bind("<Control-s>",lambda e:self.salvar())
        raiz.bind("<Escape>",lambda e:self.fechar())
        estilo=ttk.Style()
        estilo.theme_use("clam")
        estilo.configure("TCombobox",padding=7,arrowsize=15,foreground=MARINHO,arrowcolor=AZUL,
                         bordercolor="#bdccdf",lightcolor=BRANCO,darkcolor=BRANCO,background=BRANCO)
        estilo.map("TCombobox",fieldbackground=[("readonly",BRANCO)],selectbackground=[("readonly",BRANCO)],
                   selectforeground=[("readonly",MARINHO)],bordercolor=[("focus",AZUL)])
        raiz.option_add("*TCombobox*Listbox.font",fonte())
        self.vars={k:tk.StringVar() for k in imp.EXEMPLO}
        self.campos={}; self.menus={}; self.abas=[]; self.telas=[]; self.acoes=[]
        topo=box(raiz,BRANCO);topo.pack(fill="x")
        c=tk.Canvas(topo,width=50,height=50,highlightthickness=0);c.pack(side="left",padx=(24,14),pady=15);icone(c)
        t=box(topo);t.pack(side="left")
        label(t,"Epson EcoTank L4260",21,True).pack(anchor="w")
        label(t,imp.FILA+"   •   ESC/P-R para Linux",12,False,CINZA).pack(anchor="w",pady=(3,0))
        self.estado=label(topo,"Consultando o CUPS…",12,True,CINZA)
        self.estado.pack(side="right",padx=22)
        bar=box(raiz,BRANCO);bar.pack(fill="x")
        box(bar,width=16).pack(side="left")
        for i,n in enumerate(("Principal","Ajustes de cor","Impressão e fila","Manutenção")):
            bt=botao(bar,n,lambda j=i:self.abrir(j),"aba")
            bt.pack(side="left");self.abas.append(bt)
        botao(bar,"Recarregar",self.recarregar,"link").pack(side="right",padx=12)
        box(raiz,LINHA,height=1).pack(fill="x")
        rodape=box(raiz,BRANCO);rodape.pack(fill="x",side="bottom")
        box(raiz,LINHA,height=1).pack(fill="x",side="bottom")
        self.aplicar=botao(rodape,"Aplicar",self.salvar,"principal")
        botao(rodape,"Fechar",self.fechar).pack(side="right",padx=(6,18),pady=13)
        self.aplicar.pack(side="right",padx=5)
        self.reverter=botao(rodape,"Reverter",self.desfazer,"link");self.reverter.pack(side="right",padx=4)
        self.teste=botao(rodape,"Imprimir teste A4",lambda:self.imprimir(True)); self.teste.pack(side="left",padx=(18,6))
        self.acoes.append(self.teste)
        self.aviso=label(rodape,"",12,False,CINZA,justify="left",wraplength=230);self.aviso.pack(side="left",padx=6)
        self.cv=tk.Canvas(raiz,highlightthickness=0,bg=FUNDO)
        self.scroll=ttk.Scrollbar(raiz,orient="vertical",command=self.cv.yview)
        self.cv.configure(yscrollcommand=self.scroll.set)
        self.cv.pack(fill="both",expand=True,side="left")
        corpo=box(self.cv,FUNDO)
        self.item=self.cv.create_window(0,0,window=corpo,anchor="nw")
        self.cv.bind("<Configure>",self.redimensionar)
        for event,d in (("<Button-4>",-1),("<Button-5>",1)):
            raiz.bind_all(event,lambda e,dy=d:self.rolar(e,dy),add="+")
        resumo=box(corpo,BRANCO);resumo.pack(side="left",fill="y",padx=(18,0),pady=16)
        self.preview=tk.Canvas(resumo,width=238,height=308,bg=BRANCO,highlightthickness=0)
        self.preview.pack(padx=7,pady=(10,0))
        self.legenda=label(resumo,"",14,True);self.legenda.pack(pady=(1,6))
        self.resumo=label(resumo,"",12,False,CINZA,wraplength=226);self.resumo.pack()
        self.nota_previa=label(resumo,"Prévia ilustrativa",11,False,CINZA)
        self.nota_previa.pack(side="bottom",pady=13)
        container=box(corpo,BRANCO);container.pack(side="left",fill="both",expand=True,padx=18,pady=16)
        for i in range(4):self.telas.append(box(container))
        self.principal();self.cores();self.fila();self.manutencao()
        self.abrir(0)
        self.opcoes,self.base=imp.carregar(True)
        self.preencher(self.base);self.recarregar()

    def redimensionar(self,e):
        self.dimensoes(e.width,e.height)
    def dimensoes(self,largura,altura):
        minimo=552 if self.aba_atual==3 and largura<820 else 504 if self.aba_atual==3 else 484
        h=max(minimo,altura)
        if altura<minimo:self.scroll.pack(side="right",fill="y")
        else:self.scroll.pack_forget()
        self.cv.itemconfigure(self.item,width=largura,height=h)
        self.cv.configure(scrollregion=(0,0,largura,h))
        self.aviso.configure(wraplength=max(70,largura-520))
        for l in self.dicas:l.configure(wraplength=max(260,largura-365))
    def rolar(self,e,d):
        if e.widget.winfo_class() not in ("TCombobox","Listbox"):self.cv.yview_scroll(d,"units")
    def abrir(self,n):
        self.aba_atual=n
        if n==3:self.detectar()
        if not self.inicializando:self.atualizar()
        for i,(bt,tela) in enumerate(zip(self.abas,self.telas)):
            if n==i:
                tela.pack(fill="both",expand=True,padx=22,pady=16)
            else:tela.pack_forget()
            bt.configure(bg=GELO if i==n else BRANCO,fg=AZUL if i==n else CINZA)
        self.cv.yview_moveto(0)
        if not self.inicializando:
            self.dimensoes(self.cv.winfo_width(),self.cv.winfo_height())
    def dica(self,p,s):
        l=label(p,s,12,False,CINZA,justify="left",wraplength=460)
        l.pack(anchor="w",pady=(4,7));self.dicas.append(l)
    def combo(self,p,k,t):
        label(p,t,13,True).pack(anchor="w",pady=(8,4))
        w=ttk.Combobox(p,state="readonly",font=fonte(),width=8,height=11)
        w.pack(fill="x");self.campos[k]=w
        w.bind("<<ComboboxSelected>>",lambda e:self.escolher(k))
        for ev in ("<Button-4>","<Button-5>"):w.bind(ev,lambda e:"break")
    def principal(self):
        self.dicas=[]
        p=self.telas[0]
        label(p,"Papel e impressão",18,True).pack(anchor="w")
        self.combo(p,"PageSize","Tamanho do papel")
        self.combo(p,"papel","Tipo de papel")
        self.combo(p,"qualidade","Qualidade")
        self.combo(p,"Ink","Modo de cor")
        self.combo(p,"Duplex","Impressão nos dois lados")
        self.dica(p,"A qualidade disponível varia conforme o tipo de papel.")
        self.perfil=label(p,"",12,True,AZUL)
        self.perfil.pack(anchor="w",pady=(7,0))
    def cores(self):
        p=self.telas[1]
        label(p,"Ajustes de cor",18,True).pack(anchor="w")
        self.dica(p,"A prévia é aproximada. Use uma folha de teste para avaliar o resultado no papel.")
        self.escalas={};self.numeros={}
        for k,n in zip(imp.AJUSTES,("Brilho","Contraste","Saturação")):
            cab=box(p);cab.pack(fill="x",pady=(15,0))
            label(cab,n,14,True).pack(side="left")
            self.numeros[k]=label(cab,"0",14,True,AZUL);self.numeros[k].pack(side="right")
            row=box(p);row.pack(fill="x",pady=6)
            label(row,"−25",12,False,CINZA).pack(side="left")
            label(row,"+25",12,False,CINZA).pack(side="right")
            v=tk.IntVar();self.escalas[k]=v
            tk.Scale(row,from_=-25,to=25,variable=v,resolution=1,orient="horizontal",showvalue=False,
                     bg=AZUL,activebackground="#3376ef",troughcolor="#dde6f4",sliderlength=17,width=15,bd=0,
                     highlightthickness=0,relief="flat",sliderrelief="flat",command=lambda a,key=k:self.ajustar(key)).pack(fill="x",expand=True,padx=10)
        botao(p,"Zerar ajustes",self.zerar).pack(anchor="w",pady=15)
    def fila(self):
        p=self.telas[2];label(p,"Impressão e fila",18,True).pack(anchor="w")
        self.dica(p,"Envie um PDF com os ajustes exibidos, mesmo antes de aplicar as preferências.")
        ac=botao(p,"Escolher PDF para imprimir…",lambda:self.imprimir(False),"principal")
        ac.pack(anchor="w",pady=5);self.acoes.append(ac)
        botao(p,"Ver página de teste",lambda:webbrowser.open(imp.TESTE.as_uri())).pack(anchor="w",pady=4)
        box(p,LINHA,height=1).pack(fill="x",pady=13)
        label(p,"Preferências e rede",15,True).pack(anchor="w")
        self.dica(p,"Aplicar salva as opções só para seu usuário nesta fila. Outros programas podem escolher ajustes próprios.")
        self.voltar=botao(p,"Recuperar ajustes anteriores",self.restaurar)
        self.voltar.pack(anchor="w",pady=4)
        botao(p,"Abrir fila no CUPS",lambda:webbrowser.open("http://localhost:631/printers/"+imp.FILA)).pack(anchor="w",pady=4)
        botao(p,"Abrir Web Config da impressora",self.abrir_web,"link").pack(anchor="w",pady=4)
    def manutencao(self):
        p = self.telas[3]
        self.utilitario = None
        self.teste_png = tk.PhotoImage(file=str(imp.TESTE.with_name("teste-a4.png")))
        self.aba_atual = 0
        label(p,"Manutenção",18,True).pack(anchor="w")
        self.situacao = label(p,"",12,True,CINZA)
        self.situacao.pack(anchor="w",pady=(5,10))
        self.botoes_manutencao = {}
        for key,info in man.ACOES.items():
            nome,funcao,menu,_ = info
            linha = box(p)
            linha.pack(fill="x",pady=(0,9))
            c = tk.Canvas(linha,width=52,height=47,highlightthickness=0,bg=GELO)
            c.pack(side="left",padx=(0,12))
            if key=="jatos":
                for y,cor in zip((12,19,26,33),("#008fc7","#c42177","#c98602",MARINHO)):
                    for x in range(10,41,6):
                        c.create_line(x,y+(x-10)//7,x+5,y+(x-10)//7,fill=cor,width=2)
            else:
                c.create_polygon(26,6,37,24,35,32,26,39,17,32,15,24,fill=AZUL,smooth=True)
                c.create_arc(20,19,33,32,start=190,extent=74,style="arc",outline=BRANCO,width=2)
            b = botao(linha,nome+"…",lambda chave=key:self.assistente(chave),"link")
            b.pack(anchor="w")
            self.botoes_manutencao[key] = b
            label(linha,funcao+"   •   "+menu,12,False,CINZA).pack(anchor="w",padx=15)
        self.dica(p,"Confirme a tarefa no utilitário da Epson ou no visor da L4260.")
        box(p,LINHA,height=1).pack(fill="x",pady=8)
        label(p,"Como avaliar o teste",14,True).pack(anchor="w")
        self.dica(p,"Só limpe se houver falhas. Sem melhora após três ciclos, desligue a L4260 e aguarde ao menos 12 horas.")
        botao(p,"Obter Epson Printer Utility…",self.obter).pack(anchor="w",pady=(0,3))
        box(p,LINHA,height=1).pack(fill="x",pady=7)
        label(p,"Página de teste A4",14,True).pack(anchor="w")
        self.dica(p,"Confira cores, nitidez e escala. Para diagnosticar os jatos, use Verificar jatos.")
        linha=box(p)
        linha.pack(fill="x")
        self.teste_aba=botao(linha,"Imprimir folha…",lambda:self.imprimir(True),"principal")
        self.teste_aba.pack(side="left")
        botao(linha,"Abrir PDF",lambda:webbrowser.open(imp.TESTE.as_uri()),"link").pack(side="left",padx=4)
        self.detectar()

    def detectar(self):
        presente = man.localizar()
        texto = "Epson Printer Utility disponível" if presente else "Utilitário ausente • guia pelo visor disponível"
        if self.demo:
            texto = "Demonstração • guia pelo visor disponível"
        self.situacao.configure(text=texto,fg=VERDE if presente and not self.demo else CINZA)
        return presente

    def obter(self):
        if msg.askokcancel("Epson Printer Utility",
                "Procure L4260 no centro de downloads da Epson e escolha Linux. "
                "Se disponível, baixe o Epson Printer Utility compatível com seu sistema. "
                "No Mint ou Ubuntu de 64 bits para Intel ou AMD, escolha o arquivo .deb amd64."
                "\n\nInstale pelo gerenciador de programas e clique em Recarregar. "
                "O utilitário é separado do driver ESC/P-R.\n\nAbrir o site da Epson?"):
            webbrowser.open(man.DOWNLOAD)

    def assistente(self,chave):
        nome,funcao,menu,instrucao = man.ACOES[chave]
        ok = self.detectar() and not self.demo
        janela = tk.Toplevel(self.r)
        janela.title(nome)
        janela.transient(self.r)
        janela.configure(bg=BRANCO)
        janela.resizable(False,False)
        p=box(janela)
        p.pack(padx=22,pady=18)
        def texto(s):
            label(p,s,13,False,CINZA,wraplength=445,justify="left").pack(anchor="w",pady=(5,12))
        label(p,nome,18,True).pack(anchor="w")
        texto(instrucao)
        label(p,"No computador",14,True).pack(anchor="w")
        if ok:
            texto("Abra o Epson Printer Utility. Confirme que a L4260 está selecionada e escolha “"+funcao+"”. A abertura do utilitário não inicia a operação.")
        else:
            texto("No Epson Printer Utility, escolha a L4260 e use “"+funcao+"”. "
                  +("A execução está desativada na demonstração." if self.demo else "O utilitário não foi localizado neste computador."))
        label(p,"No visor da L4260",14,True).pack(anchor="w")
        texto("Abra Manutenção → "+menu+" e pressione o botão de imprimir. Siga as instruções do visor.")
        if chave=="limpeza":
            texto("Sem melhora após três ciclos, desligue a impressora e aguarde pelo menos 12 horas antes de verificar novamente.")
        else:
            texto("O PDF de teste A4 avalia a impressão geral. O padrão dos jatos é gerado pela impressora.")
        def acao():
            janela.destroy()
            if ok:self.abrir_utilitario()
            else:self.obter()
        linha=box(p)
        linha.pack(fill="x")
        botao(linha,"Abrir utilitário" if ok else "Como instalar",acao,"principal").pack(side="left")
        botao(linha,"Fechar",janela.destroy).pack(side="right")
        janela.bind("<Escape>",lambda e:janela.destroy())
        janela.update_idletasks()
        x=max(0,self.r.winfo_rootx()+(self.r.winfo_width()-janela.winfo_reqwidth())//2)
        y=max(0,self.r.winfo_rooty()+(self.r.winfo_height()-janela.winfo_reqheight())//2)
        janela.geometry("+%d+%d"%(x,y))
        janela.grab_set()
        janela.focus_set()
        return janela

    def abrir_utilitario(self):
        if self.demo:return
        if self.utilitario is not None and self.utilitario.poll() is None:
            msg.showinfo("Epson Printer Utility","O utilitário já está aberto. Use Alt+Tab para alternar para ele.")
            return
        try:
            processo = self.utilitario = man.iniciar()
        except OSError as ex:
            msg.showerror("Epson Printer Utility",str(ex))
            self.detectar()
            return
        def verificar():
            status=processo.poll()
            if status is None:
                self.r.after(1500,verificar)
            elif status:
                msg.showerror("Epson Printer Utility","O programa terminou com erro. Confira o pacote da Epson e suas dependências, inclusive o Qt 5.")
        self.r.after(800,verificar)

    def abrir_web(self):
        if self.demo:
            msg.showinfo("Web Config","O endereço da impressora é consultado somente fora da demonstração.")
            return
        def confirmar(url):
            if msg.askokcancel("Web Config","Abrir o painel da impressora em "+url+"?"):
                webbrowser.open(url)
        self.tarefa(lambda:man.web_config(imp.executar("lpstat","-v",imp.FILA)),confirmar)

    def menu(self,k,valores,nomes,atual):
        self.menus[k]=list(valores)
        self.campos[k].configure(values=[nomes.get(v,v) for v in valores])
        self.campos[k].current(self.menus[k].index(atual))
    def preencher(self,dados):
        self.inicializando=True
        for k,v in dados.items():self.vars[k].set(v)
        for k,n in (("PageSize",FORMATOS),("Ink",CORES),("Duplex",LADOS)):
            self.menu(k,self.opcoes[k],n,dados[k])
        a,b=dividir(dados["MediaType"])
        self.menu("papel",list(dict.fromkeys(dividir(s)[0] for s in self.opcoes["MediaType"])),PAPEIS,a)
        self.qualidade(a,b)
        for k in imp.AJUSTES:self.escalas[k].set(int(dados[k]))
        self.inicializando=False;self.atualizar()
    def qualidade(self,a,b):
        valores=[dividir(s)[1] for s in self.opcoes["MediaType"] if dividir(s)[0]==a]
        if b not in valores:b="NORMAL" if "NORMAL" in valores else valores[0]
        self.menu("qualidade",valores,QUAL,b)
        valor=next(s for s in self.opcoes["MediaType"] if dividir(s)==(a,b))
        self.vars["MediaType"].set(valor)
    def escolher(self,k):
        v=self.menus[k][self.campos[k].current()]
        if k in ("papel","qualidade"):
            a,b=dividir(self.vars["MediaType"].get())
            self.qualidade(v,b) if k=="papel" else self.qualidade(a,v)
        else:self.vars[k].set(v)
        self.atualizar()
    def ajustar(self,k):
        if not self.inicializando:
            self.vars[k].set(str(self.escalas[k].get()));self.atualizar()
    def zerar(self):
        for k in imp.AJUSTES:
            self.vars[k].set("0");self.escalas[k].set(0)
        self.atualizar()
    def dados(self):
        return {k:v.get() for k,v in self.vars.items()}
    def atualizar(self):
        d=self.dados();mudou=d!=self.base
        for k in imp.AJUSTES:self.numeros[k].configure(text=d[k])
        ok=self.online and not self.ocupado
        for w in self.acoes:w.configure(state="normal" if ok else "disabled")
        self.teste_aba.configure(state="normal" if ok else "disabled",bg=AZUL if ok else "#dee7f1")
        self.aplicar.configure(state="normal" if ok and mudou else "disabled",bg=AZUL if ok and mudou else "#dee7f1")
        self.acoes[-1].configure(bg=AZUL if ok else "#dee7f1")
        self.reverter.configure(state="normal" if mudou and not self.ocupado else "disabled")
        self.voltar.configure(state="normal" if ok and self.anterior else "disabled")
        texto="Alterações pendentes" if mudou else "Preferências atuais"
        if not self.online:texto="Somente simulação"
        if self.ocupado:texto="Aguarde…"
        self.aviso.configure(text=texto)
        papel,q=dividir(d["MediaType"])
        self.perfil.configure(text="Perfil do driver    /    "+d["MediaType"])
        self.legenda.configure(text=d["PageSize"]+"   •   "+QUAL.get(q,q))
        self.resumo.configure(text=CORES.get(d["Ink"],d["Ink"])+"\n"+LADOS.get(d["Duplex"],""))
        if self.aba_atual==3:
            self.preview.delete("all")
            self.preview.create_rectangle(0,0,238,308,fill="#e6edf5",width=0)
            self.preview.create_image(119,154,image=self.teste_png)
            self.legenda.configure(text="Teste A4   •   1 página")
            self.resumo.configure(text="Papel comum  •  "+CORES.get(d["Ink"],d["Ink"])+"\nSomente frente  •  100%")
            self.nota_previa.configure(text="Miniatura do PDF original")
        else:
            self.nota_previa.configure(text="Prévia ilustrativa")
            self.desenhar(d)
    def desenhar(self,d):
        c=self.preview;c.delete("all")
        def cor(hexadecimal):
            rgb=[int(hexadecimal[i:i+2],16) for i in (1,3,5)]
            cinza=sum(a*b for a,b in zip(rgb,(.299,.587,.114)))
            sat=0 if d["Ink"]=="MONO" else 1+int(d["Saturation"])/25
            def calc(v):
                v=cinza+(v-cinza)*sat
                return max(0,min(255,round(128+(v-128)*(1+int(d["Contrast"])/35)+int(d["Brightness"])*2.8)))
            return "#%02x%02x%02x"%tuple(map(calc,rgb))
        def ret(x,y,X,Y,f):c.create_rectangle(x,y,X,Y,fill=f,width=0)
        ret(0,0,238,308,"#f3f6fb")
        if d["Duplex"]!="None":c.create_rectangle(39,27,220,290,fill="#e1ebff",outline="#b4c9e9")
        ret(30,25,215,287,"#d6deeb")
        c.create_rectangle(26,21,211,283,fill="white",outline="#c8d6e9")
        c.create_text(42,47,text="Aa",anchor="w",font=fonte(21,True),fill=cor(MARINHO))
        for y,w in ((42,118),(50,85)):ret(78,y,78+w,y+3,cor("#9eafc2"))
        ret(42,68,196,176,cor("#b7e4f6"))
        c.create_oval(140,78,173,111,fill=cor("#ffad32"),width=0)
        for pts,col in [((42,129,86,83,140,136,196,99,196,146,42,146),"#6388ce"),
                        ((42,127,62,107,114,139,154,110,196,136,196,152,42,152),"#214177")]:
            c.create_polygon(*pts,fill=cor(col))
        ret(42,143,196,176,cor("#18a5b4"))
        for i in range(4):ret(137+i*4,147+i*7,174-i*3,149+i*7,cor("#fde1a6"))
        c.create_polygon(42,129,119,159,65,165,42,176,fill=cor("#116451"))
        for i,f in enumerate(("#00a9d8","#e32a83","#ffcd24","#1c273a")):ret(42+i*39,188,79+i*39,205,cor(f))
        for i in range(11):ret(42+i*14,211,56+i*14,223,cor("#"+("%02x"%(240-23*i))*3))
        for i,w in enumerate((154,128,144,96)):ret(42,235+i*7,42+w,238+i*7,cor("#869ab4"))
        proporcoes={"4X6FULL":.667,"2L":.702,"B5":.708,"B6":.708,"L":.701,"INDEX5":.714,
                    "8x10":.8,"4X7":.571,"Postcard":.676,"ENV10":.434,"EnvDL":.5,"ENVC6":.704,
                    "Letter":.773,"Legal":.607,"16K":.722}
        proporcao=proporcoes.get(d["PageSize"].lstrip("T"),.707)
        for item in c.find_all()[1:]:c.scale(item,119,152,proporcao/.707,1)
    def tarefa(self,fn,concluir,erro=None):
        if self.ocupado:return
        self.ocupado=True;self.atualizar()
        q=queue.Queue()
        def rodar():
            try:q.put((True,fn()))
            except Exception as ex:q.put((False,str(ex)))
        def conferir():
            try:ok,res=q.get_nowait()
            except queue.Empty:
                self.r.after(70,conferir);return
            self.ocupado=False
            if ok:concluir(res)
            elif erro:erro(res)
            else:msg.showerror("Falha na operação",res)
            self.atualizar()
        threading.Thread(target=rodar,daemon=True).start()
        self.r.after(70,conferir)
    def descartar(self):
        return self.dados()==self.base or msg.askyesno("Alterações pendentes","Descartar as alterações ainda não aplicadas?")
    def recarregar(self):
        self.detectar()
        if self.ocupado or not self.descartar():return
        def pronto(par):
            self.opcoes,self.base=par;self.online=not self.demo
            self.estado.configure(text="Modo demonstração" if self.demo else "●   Fila configurada",fg=CINZA if self.demo else VERDE)
            self.preencher(self.base)
        def falha(txt):
            self.online=False
            self.estado.configure(text="Fila indisponível",fg="#a94117")
            msg.showwarning("Modo de demonstração",txt+"\n\nVerifique a fila "+imp.FILA+" e clique em Recarregar. Aplicar e imprimir estão desativados.")
            self.preencher(self.base)
        self.tarefa(lambda:imp.carregar(self.demo),pronto,falha)
    def desfazer(self):
        if not self.ocupado:self.preencher(self.base)
    def restaurar(self):
        if self.anterior and not self.ocupado and self.descartar():
            self.preencher(self.anterior);self.abrir(0)
    def salvar(self):
        d=self.dados()
        if self.ocupado or not self.online or d==self.base:return
        def pronto(valores):
            self.anterior,self.base=self.base,valores
            self.r.after(50,lambda:self.aviso.configure(text="Preferências salvas") if self.dados()==self.base else None)
        self.tarefa(lambda:imp.aplicar(d,self.base),pronto)
    def imprimir(self,teste):
        if self.ocupado or not self.online:return
        d=self.dados()
        if teste:
            d["PageSize"]="A4"
            d["Duplex"]="None"
            if not d["MediaType"].startswith("PLAIN_"):
                d["MediaType"]="PLAIN_NORMAL"
        arquivo=imp.TESTE if teste else filedialog.askopenfilename(title="Escolha um PDF",filetypes=[("Documento PDF","*.pdf *.PDF")])
        if not arquivo:return
        a,b=dividir(d["MediaType"])
        resumo="Enviar uma cópia para "+imp.FILA+"?\n\n"+Path(arquivo).name+"\n"+d["PageSize"]+" • "+PAPEIS.get(a,a)+" • "+QUAL.get(b,b)+"\n"+CORES.get(d["Ink"],d["Ink"])+" • "+("Somente frente" if teste else LADOS.get(d["Duplex"],d["Duplex"]))
        resumo+="\n\n"+("Coloque papel comum A4. A folha será impressa a 100%. Seus ajustes salvos serão preservados." if teste else "Todas as páginas do PDF serão enviadas.")
        if not msg.askyesno("Confirmar impressão",resumo,default=msg.NO):return
        self.tarefa(lambda:imp.imprimir(d,arquivo,teste),lambda r:msg.showinfo("Enviado à fila","O CUPS recebeu o trabalho.\n\n"+r))
    def fechar(self):
        if self.ocupado:msg.showinfo("Aguarde","Aguarde a resposta do CUPS.");return
        if self.descartar():self.r.destroy()

if __name__=="__main__":
    r=tk.Tk(className="PainelL4260"); Painel(r,"--demo" in sys.argv);r.mainloop()
