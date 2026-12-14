import * as T from 'three'
import {createBottle} from './bottle'
import {createIngredients} from './ingredients'
export function mount(product,art){
 const host=document.querySelector('#motion'),handle=document.querySelector('.handle'),shadow=host.querySelector('.shadow')
 const r=new T.WebGLRenderer({alpha:true,antialias:true}), scene=new T.Scene(),camera=new T.PerspectiveCamera(24,1,.1,80)
 host.append(r.domElement)
 const bottle=createBottle(product,art), bottles=[bottle.group,...Array.from({length:5},()=>bottle.group.clone())]
 scene.add(...bottles)
 const parts=createIngredients(), props=[
 [.18,.217,.067,1.1],[.315,.64,.084,-.83],[.71,.235,.097,.43,1],[.855,.6,.058,-.68],[.641,.734,.083,1.2],[.073,.58,.098,-.45,1],[.927,.23,.049,-1.2]
 ].map(([x,y,size,a,ice],i)=>{
 const g=new T.Group();g.add(...(ice?[parts.ice(i)]:[parts.bean(i),parts.nut(i)]));scene.add(g);return {x,y,size,a,g}
 })
 let W,H,mobile,spin=0,vel=0,drag=false,last,dx=0,dy=0,yaw=0,pitch=0,time=0,changeTime=-5000,swap=null,id,prev=0
 const reduce=matchMedia('(prefers-reduced-motion: reduce)'), controller=new AbortController()
 const listen=(el,type,fn)=>el.addEventListener(type,fn,{signal:controller.signal})
 // A separate, document-anchored surface lets the compositor scroll the pack
 // at native speed. Share the WebGL renderer and redraw only when it changes.
 const pack=document.createElement('canvas')
 pack.className='mobile-pack'
 pack.setAttribute('aria-hidden','true')
 document.querySelector('.pack-scene').append(pack)
 const ctx=pack.getContext('2d')
 let packDirty=true, wasTurning=false, heroVisible=true
 function resize(){
 const phone=matchMedia('(max-width:700px)').matches
 if(!host.clientWidth || !host.clientHeight)return
 if(W===host.clientWidth && H===host.clientHeight && phone===mobile)return
 W=host.clientWidth;H=host.clientHeight;mobile=phone;packDirty=true
 r.setPixelRatio(Math.min(devicePixelRatio,mobile?1.6:1.4));r.setSize(W,H,false);camera.aspect=W/H;camera.updateProjectionMatrix()
 }
 const bounds=new ResizeObserver(resize)
 bounds.observe(host)
 resize();listen(window,'resize',resize)
 const visibility=new IntersectionObserver(([entry])=>{heroVisible=entry.isIntersecting},{rootMargin:'64px'})
 visibility.observe(host)
 listen(window,'pointermove',e=>{
 if(!W || !H || e.pointerType==='touch' && !drag)return
 dx=e.clientX/W-.5;dy=e.clientY/H-.5
 if(drag){vel=(e.clientX-last)*.012;spin+=vel;last=e.clientX}
 })
 listen(handle,'pointerdown',e=>{handle.setPointerCapture(e.pointerId);drag=true;last=e.clientX;vel=0})
 listen(handle,'lostpointercapture',()=>drag=false)
 listen(handle,'keydown',e=>{if(['ArrowLeft','ArrowRight','Enter',' '].includes(e.key)){e.preventDefault();spin+=e.key==='ArrowLeft'?-.45:.45}})
 const mix=T.MathUtils.lerp
 function frame(now){
 id=requestAnimationFrame(frame)
 if(!W || !H || !r.domElement.width || !r.domElement.height || r.getContext().isContextLost())return
 if(now-prev<30 && !drag && now-changeTime>1200)return; if(document.hidden || (!heroVisible && !packDirty && !wasTurning && !swap))return
 const dt=Math.min(.05,(now-prev)/1000);prev=now
 const reduced=reduce.matches
 time+=reduced?0:dt
 const k=T.MathUtils.smoothstep((now-changeTime)/1050,0,1)
 if(k>=.49&&swap){packDirty=true;product=swap.p;bottle.setProduct(product,swap.img);swap=null}
 if(!drag){spin+=vel;vel*=.89;if(reduced)vel=0}
 yaw+=((reduced?0:dx*.36)-yaw)*.08;pitch+=((reduced?0:dy*.23)-pitch)*.08
 function draw(progress,packOnly=false){
 const y=packOnly?H/2:H*mix(mobile?.446:.516,.5,progress)-Math.sin(time*1.55)*4
 const x=W*mix(mobile?.467:.5,mobile?.48:.225,progress)
 const height=mix(Math.min(H*(mobile?.48:.70),W*(mobile?.99:.68)),Math.min(W*(mobile?.56:.269),mobile?214:H*.55),progress)
 camera.position.z=mix(14,11,progress)
 const unit=camera.position.z*2*Math.tan(Math.PI/15)/H
 const scale=height*unit/4
 bottles.forEach((b,i)=>{
 const [xx,zz]=[[0,0],[-.38,-.18],[.38,-.18],[-.22,-.59],[.18,-.59],[.55,-.59]][i]
 b.visible=!i||progress>.06
 b.position.set((x-W/2)*unit+xx*height*unit*progress,(H/2-y-zz*height*(mobile?.4:.27)*progress)*unit,zz*height*unit*progress)
 b.scale.setScalar(scale*(i?progress:1))
 b.rotation.order='ZXY'
 b.rotation.set(mix(.04+pitch,.26,progress),mix(spin+yaw+Math.sin(time*.83)*.047,xx*.56+.12+(mobile?0:yaw*.8),progress)+k*Math.PI*2,mix(-.19+Math.sin(time)*.014,0,progress)+.1*Math.sin(k*Math.PI))
 })
 props.forEach(({x,y,size,a,g},i)=>{
 g.visible=progress<1
 if(!g.visible)return
 if(g.children.length===2){g.children[0].visible=product.id==='classic';g.children[1].visible=!g.children[0].visible}
 const px= !mobile && W<1050 && i===1 ? .19 : mobile?[.105,.13,.814,.89,.805,.116,.94][i]:x
 const py= !mobile && W<1050 && i===4 ? .62 : mobile?[.212,.56,.201,.45,.6,.417,.14][i]:y
 g.position.set(((px-.5)*W+dx*18)*unit,((.5-py)*H+Math.sin(time*1.1+i)*6+dy*13)*unit,0)
 g.scale.setScalar(size*Math.min(H,W*.99)*unit*(1-progress)*(1-.95*Math.sin(k*Math.PI)))
 g.rotation.set(.23*Math.sin(time*.75+i),.45*Math.cos(i+time*.36)+k*6.283,a+.17*Math.sin(time*.56+i))
 })
 if(!packOnly){
 shadow.style.top=(y+height*.54)+'px';shadow.style.left=(x-height*.066*(1-progress))+'px'
 }
 r.render(scene,camera)
 }
 if(!mobile){
   packDirty=false;wasTurning=false
   draw(T.MathUtils.smoothstep(scrollY/H,0,1))
   return
 }
 if(packDirty || k<1 || wasTurning){
   draw(1,true)
   const width=r.domElement.width
   const height=Math.round(360*width/W)
   if(pack.width!==width||pack.height!==height){
     pack.width=width
     pack.height=height
   }
   ctx.clearRect(0,0,width,height)
   ctx.drawImage(r.domElement,0,Math.round(r.domElement.height/2-196*width/W),width,height,0,0,width,height)
   packDirty=false
   wasTurning=k<1
 }
 // Restore the hero before the browser composites the shared drawing buffer.
 if(heroVisible || scene.children[1].visible)draw(0)
 }
 frame(performance.now());host.classList.add('live')
 return {change(p,img){swap={p,img};changeTime=reduce.matches?-5000:performance.now();spin=0;vel=0},dispose(){cancelAnimationFrame(id);controller.abort();bounds.disconnect();visibility.disconnect();pack.remove();bottle.dispose();parts.dispose();r.dispose();r.domElement.remove()}}
}


