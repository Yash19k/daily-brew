import * as T from 'three'
import { labelArt,seedRandom } from './artwork'

const vert=`
varying vec3 n,v,p;
varying vec2 st;
void main(){
p=position;
st=uv;
vec4 mv=modelViewMatrix*vec4(position,1.);
n=normalMatrix*normal;
v=-mv.xyz;
gl_Position=projectionMatrix*mv;
}`
const frag=`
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
}`
export function createBottle(product,initialArt){
const group=new T.Group(),cap=new T.Group()
cap.name='cap';group.add(cap)
const art=new T.CanvasTexture(initialArt||labelArt(product));art.anisotropy=4
const uniforms={art:{value:art},warm:{value:+(product.id==='hazelnut')}}
function lathe(points,part=0,parent=group){
 const geometry=new T.LatheGeometry(points.map(([x,y])=>new T.Vector2(x,y)),160,Math.PI)
 const material=new T.ShaderMaterial({vertexShader:vert,fragmentShader:frag,uniforms:{...uniforms,part:{value:part}}})
 const model=new T.Mesh(geometry,material)
 parent.add(model);return model
}
const profile=[[0,-2],[.6,-2],[.65,-1.993],[.695,-1.97],[.715,-1.93],[.72,-1.865],[.715,-1.78],[.715,.52],[.712,.615],[.7,.692],[.67,.77],[.622,.841],[.49,.956],[.425,1.01],[.39,1.07],[.37,1.155],[.356,1.52],[.36,1.555],[.388,1.57],[.396,1.6],[.385,1.63],[.36,1.645],[.36,1.925],[.31,1.925],[.31,1.83],[0,1.83]]
lathe(profile)
lathe([[.718,-1.54],[.718,.39]],1)
lathe([[.35,1.645],[.409,1.645],[.42,1.66],[.42,1.705],[.406,1.712],[.42,1.725],[.422,1.95],[.413,1.98],[.39,1.999],[0,2]],2,cap)
const drops=new T.InstancedMesh(new T.SphereGeometry(1,8,6),new T.ShaderMaterial({
 transparent:true,depthWrite:false,
 vertexShader:`varying vec3 normalV;void main(){normalV=normalMatrix*mat3(instanceMatrix)*normal;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}`,
 fragmentShader:`varying vec3 normalV;void main(){vec3 N=normalize(normalV);float a=pow(max(0.,dot(N,vec3(-.46,.57,.68))),10.)+.7*smoothstep(.43,.96,-N.y);gl_FragColor=vec4(vec3(.04+a),.41+.55*a);}`
}),1400)
const rand=seedRandom(31), o=new T.Object3D()
for(let i=0;i<drops.count;i++){
 let y=rand()*3.42-1.86
 if(y<.39&&y>-1.54&&rand()<.86)y=.41+rand()*.86
 const j=profile.findIndex(q=>q[1]>y), [r0,y0]=profile[j-1], [r1,y1]=profile[j]
 const a=rand()*Math.PI*2, size=.003+rand()**4*.019, r=r0+(r1-r0)*(y-y0)/(y1-y0)+.001
 o.position.set(Math.sin(a)*r,y,Math.cos(a)*r);o.rotation.y=a;o.scale.set(size,size*(1+rand()*.45),size*.65);o.updateMatrix()
 drops.setMatrixAt(i,o.matrix)
}
group.add(drops)
return {group,setProduct(p,img){art.image=img||labelArt(p);art.needsUpdate=true;uniforms.warm.value=+(p.id==='hazelnut')},dispose(){group.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});drops.dispose();art.dispose()}}
}
