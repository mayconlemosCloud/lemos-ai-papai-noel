from pathlib import Path
import os,sys,queue,threading,time,random,math
os.chdir(Path(__file__).resolve().parent)
import numpy as np
sys.path.insert(0,'palco')
import pyglet as pg
pg.options.dpi_scaling='real'
from pyglet.gl import *
from pyglet.graphics.shader import Shader,ShaderProgram
from pyglet import shapes
from pyglet.window import key
from pyglet.math import Mat4
from math import sin,cos,exp
test='--test' in sys.argv
win=pg.window.Window(1152,648,caption='Noel ao vivo   •   Oficina do Polo Norte',resizable=True,visible=not test,vsync=True)
win.set_minimum_size(800,450)
@win.event
def on_resize(width,height):
 global scale,dx,dy
 scale=min(width/1280,height/720);dx=int((width-1280*scale)/2);dy=int((height-720*scale)/2)
 win.viewport=(dx,dy,round(1280*scale),round(720*scale))
 win.projection=Mat4.orthogonal_projection(0,1280,0,720,-1,1)
 return pg.event.EVENT_HANDLED
on_resize(*win.get_size())
room=pg.image.load('sala.png')
person=pg.image.load('noel.png').get_texture()
shader=ShaderProgram(Shader(Path('actor.vert').read_text(),'vertex'),Shader(Path('actor.frag').read_text(),'fragment'))
nx,ny=136,190
y,x=np.mgrid[0:ny,0:nx]
points=np.stack((x/(nx-1),y/(ny-1)),axis=-1).astype('f').ravel()
i=(y[:-1,:-1]*nx+x[:-1,:-1]).ravel()
idx=np.stack([i,i+1,i+nx,i+nx,i+1,i+1+nx],axis=1).ravel()
mesh=shader.vertex_list_indexed(nx*ny,GL_TRIANGLES,idx.tolist(),coord=('f',points))
shadows=[shapes.Ellipse(865,57,248-i*6,46-i, color=(8,4,9,18)) for i in range(23)]
veil=shapes.Rectangle(0,0,1280,720,color=(3,10,20,35))
gold=(255,214,147,255);white=(255,248,232,255);blue=(193,217,233,255)
def label(text,x,y,size,color=white,font='Segoe UI',width=None):
 return pg.text.Label(text,dpi=96,font_name=font,font_size=size,x=x,y=y,anchor_y='top',color=color,width=width,multiline=bool(width))
brand=label('✦    O F I C I N A    D O    P O L O    N O R T E',65,659,11,gold)
title=label('Papai Noel',61,615,43,white,'Georgia')
status=label('PRONTO PARA CONVERSAR',98,487,12,gold)
caption=label('Vamos conversar?\nQuero saber como está o seu Natal.',64,434,22,white,'Georgia',460)
heard=label('',65,248,13,blue,width=455)
note=label('Microfone desligado   ·   F11 para tela cheia',66,88,11,blue)
sub=label('Áudio local   •   Texto enviado ao ChatGPT Plus',66,57,10,blue)
meter=[shapes.Rectangle(65+j*5,217,3,4,color=gold) for j in range(5)]
lamp=shapes.Circle(73,475,7,color=gold)
button=shapes.RoundedRectangle(64,125,207,55,26,color=gold)
alt=shapes.RoundedRectangle(287,125,176,55,26,color=(29,55,69,255))
primary=label('Começar',0,0,14,(21,33,42,255))
secondary=label('Reiniciar',0,0,14,white)
for l,x in [(primary,167),(secondary,375)]:l.anchor_x='center';l.anchor_y='center';l.x=x;l.y=153
snow=[(shapes.Circle(0,0,random.uniform(.65,1.8),color=(234,244,255,145)),random.uniform(540,862),random.uniform(0,240),random.uniform(10,27)) for _ in range(44)]
events=queue.Queue()
state='idle';active=False;intro=True;track=None;volume=0;stop=None;failed=False
now=time.perf_counter;start=since=now();blinkat=2.5;engine=None;restart=False
pose=dict(tilt=0.,yaw=0.,nod=0.,lean=0.,jaw=0.,rounding=0.,eyes=0.,brow=0.,zoom=0.)
def emit(*a):events.put(a)
def run(cancel,greet):
 global engine
 try:
  import dialogo as engine
  if greet:engine.reset()
  engine.run(cancel,emit,greet)
 except Exception as e:emit('error','Falha ao iniciar o áudio. '+str(e)[:86])
 finally:emit('done')
def change(s):
 global state,since
 state=s;since=now()
 status.text={'idle':'CONVERSA PAUSADA','loading':'ABRINDO A OFICINA','listen':'ESTOU OUVINDO','speak':'PAPAI NOEL FALANDO','think':'PENSANDO NA SUA RESPOSTA','prepare':'JÁ VOU RESPONDER','stop':'PAUSANDO'}[s]
 note.text=('Microfone aberto   ·   Fale naturalmente' if s=='listen' else 'Microfone desligado   ·   F11 para tela cheia')
 lamp.color=(126,240,196,255) if s=='listen' else gold
def toggle():
 global active,stop,intro,failed
 if active:
  stop.set();change('stop');return
 failed=False;active=True;stop=threading.Event();primary.text='Pausar';change('loading')
 threading.Thread(target=run,args=(stop,intro),daemon=True).start();intro=False
def reset():
 global intro,restart
 if active:
  restart=True;stop.set();change('stop');return
 intro=True;restart=False
 if engine:engine.reset()
 primary.text='Começar';caption.text='Quem vem conversar comigo agora?';heard.text='';status.text='NOVA CONVERSA'
@win.event
def on_mouse_press(x,y,b,m):
 x=(x-dx)/scale;y=(y-dy)/scale
 if 125<y<180:
  if 64<x<271:toggle()
  if 287<x<463:reset()
@win.event
def on_key_press(k,m):
 if k in (key.SPACE,key.ENTER):toggle()
 if k==key.F11:win.set_fullscreen(not win.fullscreen)
 if k==key.ESCAPE:
  if active:toggle()
  elif win.fullscreen:win.set_fullscreen(False)
  else:win.close()
 return pg.event.EVENT_HANDLED
@win.event
def on_close():
 if stop:stop.set()
 win.close()
def tick(dt):
 global track,active,volume,blinkat,failed
 while not events.empty():
  kind,*d=events.get()
  if kind=='done':
   active=False;track=None;volume=0;change('idle');primary.text='Retomar'
   if restart:reset()
  elif stop and stop.is_set():continue
  elif kind=='state':change(d[0])
  elif kind=='audio':track=d
  elif kind=='level':volume=d[0]
  elif kind=='heard':heard.text='Você  ·  '+d[0][:93]
  elif kind=='say' or kind=='error':
   caption.text=d[0];caption.font_size=22 if len(d[0])<99 else 17
   if kind=='error':failed=True
 t=now()-start;age=now()-since
 if t>blinkat+.22:blinkat=t+random.uniform(2.6,5.3)
 blink=exp(-((t-blinkat)/.064)**2)
 jaw=ro=0.
 if state=='speak' and track:
  a,j,l=track;f=(now()-a)*40;k=int(f)
  if 0<=f<len(j)-1:
   frac=f-k
   jaw=float(j[k]*(1-frac)+j[k+1]*frac)
   ro=min(1.,float(l[k]*(1-frac)+l[k+1]*frac)*1.4)*jaw
 speaking=state=='speak';listening=state=='listen';thinking=state in ('think','prepare')
 gaze=sin(min(1.,age/2.4)*math.pi)**2 if thinking else 0
 breath=sin(t*1.48)+.2*sin(t*2.91)
 nod=.014*breath+.066*gaze+.028*speaking*jaw+.021*speaking*sin(age*2.4)+.082*listening*exp(-((age-1.35)/.32)**2)+.022*listening*min(1.,volume*4)
 target=dict(zoom=.12 if listening else .055 if speaking else 0.,tilt=.018*sin(t*1.2)+.034*listening-.054*gaze,yaw=.027*sin(t*.88)+.073*gaze+.024*speaking*sin(age*1.37),nod=nod,lean=.93*listening+.36*speaking,jaw=jaw,rounding=ro,eyes=gaze+.14*sin(t*1.7),brow=.5*listening+.36*speaking*sin(t*3)+.2*breath)
 for n,val in target.items():
  speed=31 if n in ('jaw','rounding') else 1.45 if n=='zoom' else 3.7
  pose[n]+=(val-pose[n])*(1-exp(-dt*speed))
 shader.use()
 for n,v in dict(pose,breath=breath,blink=blink,glow=sin(t*4)*.38+.23*cos(t*9.7)+.25).items():shader[n]=float(v)
 shader.stop()
 for dot,x,y,v in snow:dot.position=x+4*sin(t*.7+y),387+(y-t*v)%204
 for k,m in enumerate(meter):
  h=3+(min(volume*50,23) if listening else 10 if thinking else 15*jaw)*(.65+.35*sin(t*7+k))
  m.height=h;m.y=194-h*.5
 lamp.radius=6+1.4*sin(t*4) if active else 6
@win.event
def on_draw():
 win.clear();room.blit(0,0,width=1280,height=720);veil.draw()
 for d,*_ in snow:d.draw()
 for d in shadows:d.draw()
 glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
 shader.use();glActiveTexture(GL_TEXTURE0);glBindTexture(person.target,person.id)
 mesh.draw(GL_TRIANGLES);shader.stop()
 for obj in [brand,title,status,caption,heard,button,alt,primary,secondary,note,sub,lamp,*meter]:obj.draw()
pg.clock.schedule_interval(tick,1/60)
if test:
 tick(.02);on_draw();pg.image.get_buffer_manager().get_color_buffer().save('../work/preview.png');win.close()
else:pg.app.run()



