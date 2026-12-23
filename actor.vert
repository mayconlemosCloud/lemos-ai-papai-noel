#version 330 core
in vec2 coord;
out vec2 uv;
uniform float breath,tilt,yaw,nod,lean,jaw,zoom;
float sq(float a){return a*a;}
mat2 rotate(float a){
 return mat2(cos(a),sin(a),-sin(a),cos(a));
}
void main(){
 uv=coord;
 vec2 p=coord*vec2(1024.,1536.);
 float dx=abs(p.x-504.);
 float head=(1.-smoothstep(309.,432.,p.y))*(1.-smoothstep(116.,181.,dx));
 float chest=(1.-smoothstep(334.,621.,p.y))*(1.-smoothstep(121.,204.,dx));
 // Orthographic projection of a rigid plane in front of the neck.
 vec2 neck=vec2(504.,301.);
 vec3 v=vec3(p-neck,94.);
 v.xz=rotate(-yaw)*v.xz;
 v.yz=rotate(-nod)*v.yz;
 v.xy=rotate(tilt)*v.xy;
 vec2 pos=mix(p,neck+v.xy,head);
 pos.y+=jaw*4.*exp(-sq((p.y-318.)/51.)-sq((p.x-501.)/69.));
 // Torso rocks about the waist. The listening cue lifts the shoulders.
 vec2 waist=vec2(504.,565.);
 pos+=chest*((rotate(.11*tilt)*(p-waist)-(p-waist))+vec2(0.,5.*lean-3.*breath));
 float side=sign(p.x-504.);
 vec2 shoulder=vec2(504.+side*122.,385.);
 float sleeve=smoothstep(74.,135.,dx)*(1.-smoothstep(154.,204.,dx))
              *smoothstep(316.,397.,p.y)*(1.-smoothstep(458.,570.,p.y));
 pos+=sleeve*(rotate(side*(.023*lean+.009*breath)+.09*yaw)*(p-shoulder)
             -(p-shoulder)-vec2(0.,21.*zoom+1.6*breath));
 vec2 screen=vec2(864.,27.)+.437*(pos-vec2(512.,0.));
 gl_Position=vec4(screen.x/640.-1.,1.-screen.y/360.,0.,1.);
}
