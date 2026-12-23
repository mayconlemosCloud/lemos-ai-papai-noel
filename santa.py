import sys, wave,io,re,threading
from pathlib import Path
base=Path(__file__).resolve().parent/'voz'
sys.path.insert(0,str(base/'santa'))
import numpy as np
from kokoro_onnx import Kokoro
lock=threading.Lock()
engine=None
def render(text,laugh=False):
 global engine
 text=re.sub(r'(?i)\b(?:h[oóô]+[\s,.!?-]*){2,}','',text).strip() or 'Feliz Natal!'
 with lock:
  if engine is None:engine=Kokoro(str(base/'kokoro-v1.0.onnx'),str(base/'voices-v1.0.bin'))
  a,rate=engine.create(text,voice='pm_santa',speed=0.88,lang='pt-br')
 buf=io.BytesIO()
 with wave.open(buf,'wb') as w:
  w.setparams((1,2,rate,0,'NONE',''))
  if laugh:
   with wave.open(str(base/'riso.wav'),'rb') as r:w.writeframes(r.readframes(r.getnframes()))
  w.writeframes((np.clip(a,-1,1)*32000).astype('<i2').tobytes())
 return buf.getvalue()

