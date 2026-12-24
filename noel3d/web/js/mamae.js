// Mamãe Noel: usa o corpo, os clipes e a atuação do Papai Noel; muda o tamanho e o rosto (medidas da malha dela, em metros).
import * as T from 'three';
import { Noel, FRAG_TOPO } from './noel.js';

const ESCALA = 84.355 / 94.116; // altura do quadril dela sobre a dele: os clipes foram feitos para o esqueleto do Papai Noel
const VERT_TOPO = /* glsl */`
uniform float uJaw,uRound,uSorriso,uSobE,uSobD,uFranze,uBoch,uResp; varying vec3 vBind; varying float vBoca;
float gss(float d,float s){return exp(-d*d/(s*s));}
`;
const VERT = /* glsl */`
#include <begin_vertex>
{ vec3 p=position; vBind=p; vBoca=0.; float frente=smoothstep(.03,.07,p.z), ax=abs(p.x);
  if(p.y>1.2 && p.y<1.5 && frente>0.){
    float linha=1.3388+min(ax*ax*9.,.0145), larg=.0009+.05*smoothstep(.034,.07,ax);
    float w=1.-smoothstep(linha-larg,linha+larg,p.y);
    vBoca=w*frente;
    float desce=w*frente*smoothstep(1.255,1.31,p.y)*(1.-smoothstep(.012,.075,ax));
    transformed.y-=desce*uJaw*.019; transformed.z-=desce*uJaw*.004;
    float labio=gss(p.y-1.343,.014)*gss(ax,.04)*frente;
    transformed.x-=p.x*labio*uRound*.38; transformed.z+=labio*uRound*.005;
    float canto=gss(ax-.036,.016)*gss(p.y-1.354,.016)*frente; transformed.y+=canto*(uSorriso-.3)*.004;
    float boch=gss(ax-.055,.022)*gss(p.y-1.372,.018)*frente; transformed.y+=boch*uBoch*.004; transformed.z+=boch*uBoch*.004;
    float sob=smoothstep(1.422,1.431,p.y)*(1.-smoothstep(1.447,1.46,p.y))*(1.-smoothstep(.075,.09,ax))*frente;
    transformed.y+=sob*(p.x>0.?uSobE:uSobD)*.0065;
  }
  float peito=gss(p.y-1.05,.17)*(1.-smoothstep(.16,.24,ax)); transformed+=normalize(vec3(p.x,0.,p.z+.001))*peito*uResp*.005;
}`;
const FRAG_COR = /* glsl */`
#include <map_fragment>
{ vec3 antes=diffuseColor.rgb; olho(vec2(.0437,1.4095),1.,uPiscaE,diffuseColor.rgb); olho(vec2(-.0437,1.4095),-1.,uPiscaD,diffuseColor.rgb);
  float b=smoothstep(.05,.14,vBoca)*(1.-smoothstep(.86,.95,vBoca))*smoothstep(.03,.12,uJaw)*step(1.329,vBind.y)*step(vBind.y,1.36)*(1.-smoothstep(.028,.036,abs(vBind.x)))*step(.05,vBind.z);
  if(b>0.){ float v=vBoca; vec3 dentro=mix(vec3(.10,.012,.012),vec3(.022,.003,.004),smoothstep(.1,.5,v)); float arco=1.-smoothstep(.018,.027,abs(vBind.x));
    dentro=mix(dentro,vec3(.80,.74,.66),smoothstep(.08,.13,v)*(1.-smoothstep(.27,.33,v))*arco*smoothstep(.22,.5,uJaw)*(1.-.7*uRound));
    dentro=mix(dentro,vec3(.42,.10,.10),smoothstep(.60,.8,v)*(1.-smoothstep(.015,.025,abs(vBind.x)))*.85);
    diffuseColor.rgb=mix(diffuseColor.rgb,dentro,b); gBoca=b; }
}`;

export class Mamae extends Noel {
  constructor(gltf, anima) {
    super(gltf, anima); this.grupo.scale.setScalar(ESCALA); this.modelo.scale.setScalar(1 / ESCALA); // alvos das mãos são medidos no corpo dele
    for (const c of Object.values(this.clip)) for (const f of c.tracks) if (f.name === 'Hips.position') for (let i = 0; i < f.values.length; i++) f.values[i] *= ESCALA;
  }
  _rosto(dt) { super._rosto(dt); this.u.uAperta.value = Math.max(this.u.uAperta.value, .55); } // olhar doce: nunca arregala
  _material(m) {
    m.castShadow = m.receiveShadow = true; m.frustumCulled = false; const mat = m.material; mat.metalness = 0; mat.metalnessMap = null; mat.envMapIntensity = .75;
    for (const t of [mat.map, mat.normalMap, mat.roughnessMap]) if (t) t.anisotropy = 8;
    mat.customProgramCacheKey = () => 'mamae';
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, this.u); s.vertexShader = VERT_TOPO + s.vertexShader.replace('#include <begin_vertex>', VERT);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG_TOPO).replace('#include <map_fragment>', FRAG_COR)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.12,gOlho);roughnessFactor=mix(roughnessFactor,.45,gBoca);')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal=normalize(mix(normal,nonPerturbedNormal,max(gOlho,gBoca)));');
    };
  }
}
