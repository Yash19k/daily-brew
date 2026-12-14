import{l as u,s as N}from"./app.js";import{G as w,h as R,I as S,b as I,d as M,c as P,L as _,V as j,e as C}from"./three.core-D1lpBJ8d.js";const G=`
varying vec3 n,v,p;
varying vec2 st;
void main(){
p=position;
st=uv;
vec4 mv=modelViewMatrix*vec4(position,1.);
n=normalMatrix*normal;
v=-mv.xyz;
gl_Position=projectionMatrix*mv;
}`,D=`
varying vec3 n,v,p;
varying vec2 st;
uniform sampler2D art;
uniform float part,warm;
float band(float x,float t,float w,float b){return 1.-smoothstep(w,w+b,abs(x-t));}
void main(){
vec3 N=normalize(n), V=normalize(v), R=reflect(-V,N);
float x=R.x-.14*R.y;
float y=R.y;
float f=1.-max(dot(N,V),0.);
float grain=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.54)-.5;
vec3 col;
if(part==1.){
col=texture2D(art,st).rgb;
float shade=.44+.55*max(0.,dot(N,normalize(vec3(-.45,.32,1.))));
col*=shade*(1.-.42*f)+.065;
col+=.033*band(x,-.88,.04,.32);
}else{
float front=smoothstep(-.5,.05,R.z);
float box=band(x,-.81,.06,.12)*band(y,.29,.54,.27)*front;
float edge=band(x,.84,.016,.07)*band(y,.12,.7,.27)*front;
float strip=band(x,-.68,.01,.038)*band(y,.35,.6,.09)*front;
float side=(band(x,.46,.025,.11)+band(x,-.39,.02,.12))*step(R.z,0.);
float l=box*.32+edge*.31+strip*.35+side*.46+band(x,-.26,.21,.4)*smoothstep(.42,.86,y)*.27;
if(part==2.){
float rib=sin(st.x*6.283*112.);
float val=.044+.077*band(x,-.55,.12,.55)*front+.03*N.y+.11*l;
if(p.y>1.742 && p.y<1.963) val*=.72+.46*rib;
col=vec3(val+grain*.018);
}else{
float bottom=band(p.y,-1.887,.013,.046);
float amber=.03+.38*pow(f,1.6)+bottom*.26+smoothstep(1.47,1.5,p.y)*.59;
col=vec3(.036,.014,.009)+vec3(.59,.173,.028)*amber;
col+=vec3(.072,.059,.053)*front*band(x,-.34,.18,.7);
col+=vec3(1.,.956,.9-warm*.11)*(l+.23*pow(f,4.));
col+=grain*.018;
}
}
gl_FragColor=vec4(col,1.);
}`;function L(b,V){const o=new w,v=new w;v.name="cap",o.add(v);const r=new R(V||u(b));r.anisotropy=4;const g={art:{value:r},warm:{value:+(b.id==="hazelnut")}};function p(a,t=0,c=o){const d=new _(a.map(([x,s])=>new j(x,s)),160,Math.PI),m=new M({vertexShader:G,fragmentShader:D,uniforms:{...g,part:{value:t}}}),f=new C(d,m);return c.add(f),f}const i=[[0,-2],[.6,-2],[.65,-1.993],[.695,-1.97],[.715,-1.93],[.72,-1.865],[.715,-1.78],[.715,.52],[.712,.615],[.7,.692],[.67,.77],[.622,.841],[.49,.956],[.425,1.01],[.39,1.07],[.37,1.155],[.356,1.52],[.36,1.555],[.388,1.57],[.396,1.6],[.385,1.63],[.36,1.645],[.36,1.925],[.31,1.925],[.31,1.83],[0,1.83]];p(i),p([[.718,-1.54],[.718,.39]],1),p([[.35,1.645],[.409,1.645],[.42,1.66],[.42,1.705],[.406,1.712],[.42,1.725],[.422,1.95],[.413,1.98],[.39,1.999],[0,2]],2,v);const l=new S(new I(1,8,6),new M({transparent:!0,depthWrite:!1,vertexShader:"varying vec3 normalV;void main(){normalV=normalMatrix*mat3(instanceMatrix)*normal;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}",fragmentShader:"varying vec3 normalV;void main(){vec3 N=normalize(normalV);float a=pow(max(0.,dot(N,vec3(-.46,.57,.68))),10.)+.7*smoothstep(.43,.96,-N.y);gl_FragColor=vec4(vec3(.04+a),.41+.55*a);}"}),1400),e=N(31),n=new P;for(let a=0;a<l.count;a++){let t=e()*3.42-1.86;t<.39&&t>-1.54&&e()<.86&&(t=.41+e()*.86);const c=i.findIndex(z=>z[1]>t),[d,m]=i[c-1],[f,x]=i[c],s=e()*Math.PI*2,y=.003+e()**4*.019,h=d+(f-d)*(t-m)/(x-m)+.001;n.position.set(Math.sin(s)*h,t,Math.cos(s)*h),n.rotation.y=s,n.scale.set(y,y*(1+e()*.45),y*.65),n.updateMatrix(),l.setMatrixAt(a,n.matrix)}return o.add(l),{group:o,setProduct(a,t){r.image=t||u(a),r.needsUpdate=!0,g.warm.value=+(a.id==="hazelnut")},dispose(){o.traverse(a=>{a.geometry?.dispose(),a.material?.dispose()}),l.dispose(),r.dispose()}}}export{L as c};
