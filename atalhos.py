import json,subprocess,re,unicodedata,threading
from pathlib import Path
from santa import render
def check():
 try:
  p=subprocess.run(['node','cota.cjs'],capture_output=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
  r=json.loads(p.stdout)
  return max(r[k]['usedPercent'] for k in ('primary','secondary'))
 except Exception:return None
lines={
 'bem':'Tudo ótimo! As renas acabaram de aprender a estacionar o trenó. E você?',
 'nome':'Sou o Papai Noel! E você, como gosta de ser chamado?',
 'oi':'Olá! Me conta, o que você mais gosta de fazer no Natal?',
 'tchau':'Um abraço bem apertado e um feliz Natal pra você!',
 'obrigado':'Eu que agradeço! Quer ouvir um segredo das renas?',
}
def match(q):
 s=' '.join(re.findall('[a-z]+',unicodedata.normalize('NFD',q.lower()).encode('ascii','ignore').decode()))
 s=' '.join(s.replace('papai noel','').split())
 for k,rx in [('bem',r'((oi|ola) )?(tudo bem( com voce)?|como (vai|voce esta))'),('oi','oi|ola|bom dia|boa noite'),('tchau','tchau( tchau)?|ate logo|adeus'),('nome','qual (e )?(o )?seu nome|quem e voce'),('obrigado','(muito )?obrigad[oa]')]:
  if re.fullmatch(rx,s):return k
if __name__=='__main__':
 for k,v in lines.items():Path('voz/'+k+'.wav').write_bytes(render(v))


def hint(history):
 if not history:
  return 'Pode pular o nome! Quer conhecer as renas ou pilotar o trenó?'
 last=history[-1][1]
 if '?' in last:
  question=re.split(r'[.!?]',last)[-2].strip()
  if question and 'chamado' not in question:
   return 'Vale inventar! '+question+'?'
 return 'Se quiser, diga uma palavra, como neve, e eu invento uma história!'
