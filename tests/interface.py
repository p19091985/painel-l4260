import sys,time
import os, tempfile
_temporario=tempfile.TemporaryDirectory()
os.environ["XDG_DATA_HOME"]=_temporario.name
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from painel import *
import unittest.mock as mock

ops,initial=imp.carregar(True)
raw='\n'.join(k+'/Option: '+v for k,v in imp.EXEMPLO.items())
assert imp.analisar(raw)[1]==initial
assert imp.analisar(raw,'MediaType=PLAIN_HIGH Brightness=-2')[1]['Brightness']=='-2'
try:imp.analisar('PageSize: *A4')
except RuntimeError:pass
else:raise AssertionError
saved={};prints=[];errors=[]
def executar(*args):
    assert args[2]==imp.FILA
    if args[0]=='lpoptions':
        if args[-1]=='-l':return raw
        if len(args)>3:
            for option in args[4::2]:
                k,v=option.split('=');saved[k]=v
        return ' '.join(k+'='+v for k,v in saved.items())
    if args[0]=='lp':
        prints.append(args)
        return "request id is sample"
    raise AssertionError(args)
imp.executar=executar
imp.cups_linux.descobrir=lambda:[imp._legada()]
imp.cups_linux.restricoes=lambda nome:[]
imp.cups_linux.fila_atual=lambda nome:({"printer-state":3},[])
msg.showerror=lambda *a:errors.append(a)
msg.showwarning=lambda *a:errors.append(a)
msg.showinfo=lambda *a:None
msg.askyesno=lambda *a,**kw:True
imp.os.geteuid = lambda:1000
r=tk.Tk();a=Painel(r)
def esperar():
    for i in range(80):
        r.update();time.sleep(.02)
        if not a.ocupado: break
    assert not a.ocupado and not errors,errors
    r.update()
def selecionar(k,v):
    a.campos[k].current(a.menus[k].index(v));a.escolher(k);r.update()
esperar()
assert a.online and a.base==initial
selecionar('papel','PMPHOTO');selecionar('qualidade','DRAFT');assert a.dados()['MediaType']=='PMPHOTO_DRAFT'
selecionar('papel','PLAIN');assert a.dados()['MediaType']=='PLAIN_NORMAL'
selecionar('qualidade','HIGH');selecionar('Duplex','DuplexTumble');selecionar('Ink','MONO')
a.abrir(1);r.update()
a.escalas['Brightness'].set(-15);a.ajustar('Brightness')
a.salvar();esperar()
assert saved['MediaType']=='PLAIN_HIGH' and saved['Ink']=='MONO' and saved['Brightness']=='-15', saved
a.zerar();a.desfazer();assert a.dados()['Brightness']=='-15'
a.imprimir(True);esperar()
assert len(prints)==1 and 'Duplex=None' in prints[0] and 'MediaType=PLAIN_HIGH' in prints[0]
a.restaurar();assert a.dados()==initial
a.salvar();esperar();assert a.base==initial
msg.askyesno=lambda *a,**kw:False
a.imprimir(True);esperar();assert len(prints)==1
msg.askyesno=lambda *a,**kw:True
a.recarregar();esperar(); assert a.base==initial
a.abrir(1);r.update()
for w in a.telas[1].winfo_children():
    for item in w.winfo_children():
        if isinstance(item,tk.Scale): item.set(10)
r.update()
assert a.dados()['Saturation']=='10',a.dados()
a.zerar();r.update();assert a.dados()==initial
for k,vals in ops.items():
    for v in vals:
        par=dict(initial);par[k]=v;a.preencher(par)
        assert a.dados()==par
a.preencher(initial)
a.abrir(3)
with mock.patch.object(man,"localizar",return_value=None),mock.patch.object(man,"iniciar") as iniciar:
    for chave in ("jatos","limpeza"):
        tela=a.assistente(chave);r.update()
        assert tela.title()==man.ACOES[chave][0]
        tela.destroy()
    iniciar.assert_not_called()
with mock.patch.object(man,"localizar",return_value="/usr/bin/epson-printer-utility"),mock.patch.object(man,"iniciar") as iniciar:
    iniciar.return_value.poll.return_value=None
    def botoes(p):
        for w in p.winfo_children():
            if isinstance(w,tk.Button):yield w
            yield from botoes(w)
    for chave in ("jatos","limpeza"):
        tela=a.assistente(chave);r.update()
        next(b for b in botoes(tela) if b["text"]=="Abrir utilitário").invoke()
    iniciar.assert_called_once_with()
    a.demo=True
    a.abrir_utilitario()
    iniciar.assert_called_once_with()
    a.demo=False
assert len(prints)==1
assert a.aba_atual==3 and a.teste_png.height()==298
selecionar("PageSize","4X6FULL")
selecionar("papel","PMPHOTO")
antes=a.dados()
a.teste_aba.invoke();esperar()
assert len(prints)==2
assert {"PageSize=A4","MediaType=PLAIN_NORMAL","Duplex=None","print-scaling=none"} <= set(prints[-1])
assert prints[-1][-1]==str(imp.TESTE) and a.dados()==antes
a.desfazer()
imp.executar=lambda *a: (_ for _ in ()).throw(RuntimeError("no printer"))
a.recarregar()
for i in range(20):r.update();time.sleep(.01)
assert not a.online and errors and a.teste['state']=='disabled',errors
a.controle.fechar()
r.destroy()
_temporario.cleanup()
print('OK - initialization, combinations, scales, save, read-back, restore, test job, cancel, offline')
