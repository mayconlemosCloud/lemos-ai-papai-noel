import os,sys,re,subprocess as sp,io,wave,shutil
from pathlib import Path
base=Path(__file__).resolve().parent/'voz'
sys.path.insert(0,str(base/'lib'))
from piper_tts import PiperVoice,SynthesisConfig
model=None
def render(text,laugh=True):
 global model
 if model is None:model=PiperVoice.load(str(base/'pt_BR-faber-medium.onnx'))
 text=re.sub(r'(?i)\b(?:h[oóô]+[\s,.!?-]*){2,}','',text).strip() or 'Feliz Natal!'
 buf=io.BytesIO()
 with wave.open(buf,'wb') as w:model.synthesize_wav(text,w,syn_config=SynthesisConfig(length_scale=1.0,noise_scale=.65,noise_w_scale=.36))
 def pcm(src,fx,data=None):
  return sp.run([shutil.which('ffmpeg') or str(base/'ffmpeg.exe'),'-loglevel','error','-i',str(src),'-af',fx,'-ar','22050','-ac','1','-f','s16le','-'],input=data,capture_output=True,check=True,creationflags=sp.CREATE_NO_WINDOW).stdout
 a=pcm('pipe:0','asetrate=18632,aresample=22050,atempo=1.14,bass=g=3:f=145,loudnorm=I=-17:TP=-2:LRA=9',buf.getvalue())
 if laugh:a=pcm(base/'risada.mp3','asetrate=39000,aresample=22050,atempo=1.24,loudnorm=I=-18:TP=-2:LRA=9')+a
 out=io.BytesIO()
 with wave.open(out,'wb') as w:
  w.setparams((1,2,22050,0,'NONE',''));w.writeframes(a)
 return out.getvalue()
if __name__=='__main__':
 (base.parent/'Papai-Noel.wav').write_bytes(render('Ora, Maicon, que alegria te ver aqui! Que tal a gente fazer nevar?'))

