import tkinter as t,subprocess as sp,threading,time,json,sys,os,shutil,glob
os.chdir(os.path.dirname(os.path.abspath(__file__)))
exe=shutil.which('codex.exe') or next(iter(glob.glob(r'C:\Program Files\WindowsApps\OpenAI.Codex_*\app\resources\codex.exe')),None)
def ask(name,e):
 if not name.replace(' ','').isalpha() or len(name)>24:raise ValueError()
 start=time.monotonic()
 p=sp.run([exe,'exec','--ignore-user-config','-m','gpt-5.6-luna','-c','model_reasoning_effort=low','--ephemeral','--skip-git-repo-check','--sandbox','read-only','--output-schema','schema.json','Sem ferramentas. Seja Papai Noel em português brasileiro. Não escreva risadas. Fala divertida até 15 palavras com meu nome e efeito pedido. Meu nome é '+name+'. Quero '+e+'!'],capture_output=True,stdin=sp.DEVNULL,timeout=50,creationflags=sp.CREATE_NO_WINDOW)
 if p.returncode or b'model: gpt-5.6-luna' not in p.stderr:raise ValueError()
 r=json.loads(p.stdout)
 if r['efeito']!=e:raise ValueError()
 return r['fala'],e.upper()+'   •   %.1f s'%(time.monotonic()-start)
if '--teste' in sys.argv:
 print(ask('Maicon','neve')[0]);sys.exit()
w=t.Tk();w.title('Oficina do Noel | Kokoro • GPT-5.6 Luna • baixo');bg='#091b29';w.configure(bg=bg)
photo=t.PhotoImage(file='oficina.png').subsample(2)
t.Label(w,image=photo,borderwidth=0).pack()
def label(txt,size,color):
 a=t.Label(w,text=txt,bg=bg,fg=color,font=('Segoe UI',size),wraplength=790);a.pack(pady=5);return a
msg=label('Escolha uma magia para testar a resposta do Noel.',15,'ivory')
bar=t.Frame(w,bg=bg);bar.pack()
entry=t.Entry(bar,font=('Segoe UI',14),width=14);entry.insert(0,'Maicon');entry.pack(side='left',padx=8)
import winsound
def tocar(frase=None,rir=False):
 def play():
  try:
   if frase:
    from santa import render
    data=render(frase,rir)
   else:
    with open("Noel-Kokoro.wav","rb") as f:data=f.read()
   winsound.PlaySound(data,winsound.SND_MEMORY)
  except Exception:w.after(0,lambda:info.config(text="Falha ao tocar a voz local."))
 threading.Thread(target=play,daemon=True).start()
def run(e):
 name=entry.get().strip()
 for b in buttons:b.config(state='disabled')
 msg.config(text='O Noel está pensando…')
 def work():
  try:a,c=ask(name,e)
  except Exception:a,c='Confira o nome, o login do Codex e a conexão.','Sem resposta'
  def done():
   msg.config(text=a);info.config(text=c)
   for b in buttons:b.config(state='normal')
   if speak.get() and c!='Sem resposta':
    tocar(a,risada.get())
  w.after(0,done)
 threading.Thread(target=work,daemon=True).start()
buttons=[]
for e in ['luvas','gorro','neve']:
 b=t.Button(bar,text=e.title(),command=lambda e=e:run(e),font=('Segoe UI',12),bg='#ffda99',width=9);buttons.append(b);b.pack(side='left',padx=4)
speak=t.BooleanVar(value=True)
t.Checkbutton(bar,text='Noel',variable=speak,bg=bg,fg='white',selectcolor=bg).pack(side='left')
risada=t.BooleanVar(value=True)
t.Checkbutton(bar,text='Risada',variable=risada,bg=bg,fg='white',selectcolor=bg).pack(side='left')
t.Button(bar,text='Ouvir Noel',command=tocar,bg='#ffda99').pack(side='left')
info=label('GPT-5.6 LUNA   •   RACIOCÍNIO BAIXO',11,'#ffda99')
label('Use um apelido. Cada pedido envia nome e escolha pelo Codex e consome cota. Sem câmera ou microfone.',10,'#c2d4de')
if '--ui' in sys.argv:w.after(400,w.destroy)
w.mainloop()


