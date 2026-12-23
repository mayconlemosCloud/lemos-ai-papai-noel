#version 330 core
in vec2 uv;
out vec4 color;
uniform sampler2D pic;
uniform float jaw,rounding,blink,eyes,brow,glow;
vec4 sampleAt(vec2 p){return texture(pic,vec2(p.x/1024.,1.-p.y/1536.));}
float sq(float a){return a*a;}
void main(){
 vec2 p=uv*vec2(1024.,1536.);
 vec2 q=p;
 if(p.y>129. && p.y<219.){
  vec2 d=p-(p.x<499.?vec2(463.,187.):vec2(534.,184.));
  float eyelid=exp(-sq(d.x/17.)-sq(d.y/8.));
  q.y+=blink*11.*eyelid;
  q.x-=eyes*3.7*eyelid;
  q.y+=brow*4.*exp(-sq(d.x/26.)-sq((d.y+23.)/11.));
 }
 float x=(p.x-502.)/(31.-8.*rounding);
 float dy=p.y-261.5-2.1*x*x;
 float w=max(0.,1.-x*x);
 float gap=jaw*18.*w;
 float v=dy+.24*gap;
 q.y+=gap*(.24-smoothstep(-1.,gap+1.,v))*exp(-sq(dy/26.));
 color=sampleAt(q);
 if(v>0. && v<gap && gap>.35){
  float h=v/gap;
  vec3 interior=mix(vec3(.095,.024,.018),vec3(.53,.155,.115),smoothstep(.56,.95,h)*w);
  float teeth=(1.-smoothstep(.13,.31,h))*smoothstep(4.,12.,gap)*(1.-abs(x)*.5);
  interior=mix(interior,vec3(.91,.78,.62),teeth);
  color.rgb=mix(color.rgb,interior,smoothstep(0.,1.2,min(v,gap-v)));
 }
 color.rgb*=vec3(1.+glow*.06,1.+glow*.021,1.)*(.94+.06*uv.x);
}
