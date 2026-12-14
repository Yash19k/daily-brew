import{WebGLRenderer as te}from"./three.module-BV1BXIjl.js";import{c as oe}from"./bottle-DFRuoIJr.js";import{createIngredients as ae}from"./ingredients-CKGHMZd3.js";import{O as ne,S as se,D as ie,H as re,G as le,V as E,a as ce,P as pe,L as K,C as de,I as fe,b as ue,M as he,c as me,d as ve,e as ge,f as xe}from"./three.core-D1lpBJ8d.js";import"./app.js";const{clamp:O,lerp:$,smoothstep:P}=xe,D=-2.96,U=-1.22,R=10.5,be=[0,3.4,8.15],J=[1.4,6.3,R];function ye(){const s=[[0,0],[.87,0],[.94,.015],[.972,.04],[.99,.09],[.99,.12]];for(let t=0;t<=24;t++){const n=.16+2.18*t/24;s.push([.982+.045*n,n])}s.push([1.087,2.36],[1.08,2.372],[1.06,2.376],[1.04,2.366],[1.036,2.34],[.948,.34],[.941,.3],[.91,.25],[.85,.225],[0,.225]);const i=new K(s.map(([t,n])=>new E(t,n)),256),c=i.attributes.position;for(let t=0;t<c.count;t++){const n=c.getX(t),z=c.getY(t),r=c.getZ(t),g=1-.017*P(z,.1,.32)*(1-P(z,1.24,1.85))*(.5+.5*Math.cos(32*Math.atan2(n,r)));c.setXYZ(t,n*g,z,r*g)}return i.computeVertexNormals(),i}const _=`
  varying vec3 p, n;
  uniform float t, fill, agitation;
  float band(float x, float width) { return exp(-x*x/(width*width)); }
`,we=_+`
  uniform float sideSign;
  void main() {
    if (sideSign * p.z < 0.) discard;
    vec3 N = normalize(n);
    float x = N.x;
    float fresnel = pow(1. - abs(N.z), 3.);
    float panel = .68 * band(x+.58,.062) + .38 * band(x-.68,.036)
                + .94 * band(x+.88,.022) + .8 * band(x-.92,.018)
                + .18 * band(x+.42,.22);
    float foot = 1. - smoothstep(.12,.29,p.y);
    float rim = smoothstep(2.33,2.37,p.y);
    float edge = max(rim,foot);
    float streaks = .5 + .5*sin(51.*N.y + 1.6*x + 4.*p.y);
    float dark = band(x-.83,.075) + band(x+.78,.053);
    float shine = panel + .56*fresnel + edge*(.22 + .73*streaks);
    vec3 c = mix(vec3(.21,.084,.034),vec3(1.,.94,.82),smoothstep(.01,.59,shine));
    c += .15*band(x+.59,.015);
    float alpha = clamp(.045 + .70*shine + .45*dark + .25*edge, .0, .99);
    gl_FragColor = vec4(c,alpha);
  }
`,Me=_+`
  void main(){
    p = position;
    p.xz *= .925 + .043*fill*position.y;
    float r = length(p.xz);
    float ripple = sin(24.*r - 16.*t) + .6*cos(12.*p.x + 20.*p.z + 11.*t);
    float meniscus = .036*smoothstep(.94,.99,r);
    p.y = .226 + (fill + meniscus + .024*agitation*ripple)*position.y;
    n = normalMatrix*normal;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p,1.);
  }
`,ke=_+`
  uniform float roast;
  void main() {
    float edge = pow(min(1., abs(p.x)), 4.);
    vec3 coffee = mix(vec3(.138,.046,.014),vec3(.224,.079,.022),roast);
    float light = .26 + .6*edge + .24*band(p.x-.73,.18);
    vec3 c = coffee + vec3(.53,.17,.02)*light*(.55+.34*p.y);
    float h = p.y - fill - .226;
    float foamBand = band(h+.032, .023);
    if (normalize(n).y > .52 && abs(h) < .09) {
      vec3 normal = normalize(cross(dFdx(p), dFdy(p)));
      float r = length(p.xz);
      float glint = band(normal.x-.24, .10) + .96*band(normal.z+.21, .075);
      c = coffee + vec3(.31,.14,.055) * (glint + .57*r);
      vec2 grid = p.xz * 23.;
      float bubbles = band(length(fract(grid)-.5)-.29,.14);
      float foam = smoothstep(.74,1.0,r) + agitation*(1.-smoothstep(.16,.43,r));
      c += vec3(.57,.38,.17) * foam*(.51 + bubbles);
    } else {
      c += vec3(.65,.42,.23)*foamBand + .105*band(p.x+.57,.1);
    }
    gl_FragColor = vec4(c, .96 - .22*edge);
  }
`,ze=_+`
  uniform vec3 mouth;
  uniform vec2 span;
  uniform float targetY;
  void main(){
    float u = mix(span.x, span.y, position.y + .5);
    float phase = 24.*u - 18.*t;
    float wobble = .006*sin(phase) + .003*sin(2.7*phase + 2.*position.x);
    float radius = (.14 + wobble) / sqrt(1. + 1.9*u);
    radius *= .33 + .67*agitation;
    vec3 axis = vec3(mouth.x*(1.-u) + wobble,
                    mix(mouth.y, targetY, .15*u+.85*u*u),
                    mouth.z*(1.-u) + .005*cos(phase));
    vec3 across = normalize(vec3((mouth.y-targetY)*(.15+1.7*u),-mouth.x,0.));
    p = vec3(position.x, u, position.z);
    n = vec3(normal.x + wobble*6.,normal.y,normal.z);
    vec3 world = axis + radius*(position.x*across + vec3(0,0,position.z));
    gl_Position = projectionMatrix * modelViewMatrix * vec4(world,1.);
  }
`,Se=_+`
  void main(){
    float x = n.x;
    float wave = sin(58.*p.y - 35.*t);
    float glint = band(x+.62,.11) + .72*band(x-.8,.09);
    vec3 c = mix(vec3(.225,.054,.013),vec3(.91,.39,.1), pow(abs(p.x),1.85));
    c += vec3(.8,.72,.54)*glint*(.8 + .18*wave);
    gl_FragColor = vec4(c,.975);
  }
`;function Ce(s,i){const c=new te({canvas:s,alpha:!0,antialias:!0,powerPreference:"low-power"}),t=new ne(-3.5,3.5,3.5,-3.5,.1,40),n=new se,z=new ie(16769469,2.3);z.position.set(-4,5,4),n.add(new re(16774891,12877909,1.7),z);const r=oe(i);n.add(r.group);const L=r.group.getObjectByName("cap"),g=new le;g.position.set(U,D,0),n.add(g);const d={t:{value:0},fill:{value:0},agitation:{value:0},roast:{value:+(i.id==="hazelnut")},mouth:{value:new ce},span:{value:new E},targetY:{value:0}},G=[];function y(e,p,u,v,o={}){const k=new ve({uniforms:{...d,...o},vertexShader:p,fragmentShader:u,transparent:!0,depthWrite:!1}),h=new ge(e,k);return h.renderOrder=v,G.push(h),g.add(h),h}const m=new pe(4.5,4.5);function B(e,p,u){const v=y(m,"varying vec2 v; void main(){v=uv-.5; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",`varying vec2 v;
       void main(){
         float d = length(v);
         float a = .81*(1.-smoothstep(.14,.25,d)) + .25*exp(-21.*d*d);
         gl_FragColor = vec4(.05,.017,.008,min(a,.94));
       }`,-5);return v.rotation.x=-Math.PI/2,v.position.set(e,0,p),v.scale.setScalar(u),v}B(0,0,1.04);const F=B(2.34,-.22,.75),V=ye();for(const e of[-1,1])y(V,_+`
      void main(){
        p = position;
        n = normalMatrix*normal;
        gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,we,e*5,{sideSign:{value:e}});const x=ae(),w=Array.from({length:5},(e,p)=>{const u=x.ice(p);return u.children[0].material.depthWrite=!0,u.scale.setScalar(p===4?.89:.97),g.add(u),u}),M=[new E(0,0),new E(1,0),new E(1,.99),new E(1,.999)];for(let e=52;e>=0;e--)M.push(new E(e/52,1));const H=y(new K(M,96),Me,ke,2);H.material.depthWrite=!0;const W=y(new de(1,1,1,20,64),ze,Se,3);W.frustumCulled=!1;const f=new fe(new ue(1,8,6),new he({color:14980931}),34);f.frustumCulled=!1,g.add(f);const S=new me;let C=1,b=1;function I(){C=s.clientWidth||1,b=s.clientHeight||1,c.setPixelRatio(Math.min(window.devicePixelRatio||1,C<500?2:1.5)),c.setSize(C,b,!1);const e=Math.max(6.95,6.55*b/C);t.top=e/2,t.right=t.top*C/b,t.bottom=-t.top,t.left=-t.right}function Y(e){const p=P(e,1.1,2.6),u=P(e,1.56,2.65),v=P(e,7.93,9.7),o=P(e,8.4,R),k=P(e,2.65,2.96)*(1-P(e,7.55,8.02)),h=1.64*O((e-2.98)/4.98,0,1);if(d.t.value=e,d.fill.value=h,d.agitation.value=k,H.visible=h>.001,L&&(L.visible=e<1.1),F.visible=p<.04,r.group.position.set(1.12-.16*p+5.65*v,D+2+2.61*p-.42*v,-.22*(1-p)),r.group.rotation.set(0,.11-.11*u,2.04*u+.026*k*Math.sin(e*2.5)-1.64*v),d.mouth.value.set(-.15,1.925,0).applyQuaternion(r.group.quaternion).add(r.group.position).sub(g.position),d.span.value.set(O((e-7.74)/.26,0,1),O((e-2.65)/.32,0,1)),d.targetY.value=.22+h,W.visible=e>2.65&&e<8,f.visible=e>2.98&&e<8.02,f.visible){for(let a=0;a<f.count;a++){const l=(e*3.3+a*.387)%1,N=.09+l*(.22+.26*Math.cos(a*2)**2),A=(.011+.025*Math.sin(a)**2)*k;S.position.set(N*Math.sin(a*7),.22+h+l*(1-l)*(.42+.5*Math.cos(a)**2),N*Math.cos(a*7)),S.scale.set(A,A*(1+l),A),S.updateMatrix(),f.setMatrixAt(a,S.matrix)}f.instanceMatrix.needsUpdate=!0}w.forEach((a,l)=>{const N=l*Math.PI/2+.56,A=O((e-l*.272)/.63,0,1),X=O((e-l*.272-.63)/.26,0,1),Q=l===4?.055:.527,Z=Math.sin(e*4+l)*k,ee=Math.max(l===4?1.46:.71,.226+h+(l===4?.095:-.118));a.visible=e>=l*.272,a.position.set(Q*Math.cos(N)+.034*Z,$(5.65,ee,A*A)+.78*X*(1-X)+.04*Z,Q*Math.sin(N)),a.rotation.set(.11*Z-.3*l,(1-A)*2+l*.67,.5*Z+.32*l+(1-A)*3)});const q=$(.24,U,o),j=$(0,D+1.18,o);t.zoom=1+o*.96,t.position.set(q,j+3.1,17),t.lookAt(q,j,0),t.updateProjectionMatrix(),c.render(n,t)}return{render:Y,resize:I,update(e){r.setProduct(e),d.roast.value=+(e.id==="hazelnut")},dispose(){r.dispose(),x.dispose();for(const e of G)e.material.dispose();for(const e of new Set(G.map(p=>p.geometry)))e.dispose();f.geometry.dispose(),f.material.dispose(),f.dispose(),c.dispose()}}}const qe=`<svg class="pour-fallback" viewBox="0 0 500 500" aria-hidden="true" fill="none">
  <defs>
    <linearGradient id="coffee" x2="1" y2="0">
      <stop stop-color="#95320b"/><stop offset=".14" stop-color="#230e05"/>
      <stop offset=".56" stop-color="#481807"/><stop offset="1" stop-color="#170903"/>
    </linearGradient>
  </defs>
  <g transform="translate(210 157) rotate(-64)">
    <path fill="url(#coffee)" stroke="#f2b268" stroke-width="2"
      d="M-20 0v-43q0-12-15-22t-15-26v-173q0-12 12-12h76q12 0 12 12v173q0 16-15 26t-15 22V0Z"/>
    <path fill="#ffedce" d="M-50-244H50v144H-50z"/>
    <text transform="rotate(180)" y="151" fill="#39170c" text-anchor="middle" font-family="var(--display)" font-size="34">DAILY<tspan x="0" dy="37">BREW</tspan></text>
  </g>
  <path stroke="url(#coffee)" stroke-width="14" d="M209 155Q154 180 154 335"/>
  <ellipse cx="154" cy="443" rx="101" ry="11" fill="#130606" opacity=".64"/>
  <path fill="url(#coffee)" d="M79 325h150l-8 99H87Z"/>
  <ellipse cx="154" cy="325" rx="75" ry="15" fill="#a54a1a"/>
  <g fill="#fff1cc" fill-opacity=".46" stroke="#fff1cc" stroke-width="2">
    <rect x="100" y="296" width="42" height="42" rx="9" transform="rotate(-26 121 317)"/>
    <rect x="164" y="292" width="48" height="48" rx="9" transform="rotate(27 188 316)"/>
  </g>
  <g stroke="#fff1cc" stroke-width="3">
    <path d="M72 277l10 154q2 16 72 16t72-16l10-154"/>
    <ellipse cx="154" cy="277" rx="82" ry="15"/>
    <path d="M88 295l7 117M221 295l-7 117M85 420q69 22 138 0" opacity=".6"/>
  </g>
</svg>`,Ae={pause:'<path d="M7 4v16M17 4v16" stroke-width="4"/>',play:'<path d="M5 3v18l15-9Z" fill="currentColor"/>',replay:'<path d="M4 4v6h6M4 10a8.5 8.5 0 1 1 1 7"/>'};function T(s,i){return`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">${Ae[s]}</svg>${i}`}function Ve(s,i){s.setAttribute("aria-labelledby","pour-title"),s.innerHTML=`<div class="pour-copy">
    <p class="pour-eyebrow">Serving guide</p>
    <h2 id="pour-title" class="pour-title">The perfect <br>pour<span>.</span></h2>
    <ol class="pour-list"></ol>
    <div class="pour-controls" data-pending>
      <button type="button"></button>
      <button type="button">${T("replay","Replay")}</button>
    </div>
  </div><div class="pour-stage" role="img" aria-label="Cold brew pouring over ice in a short glass">
    ${qe}<canvas hidden></canvas>
  </div>`;const c=s.querySelector(".pour-stage"),t=c.querySelector("svg"),n=c.querySelector("canvas"),z=s.querySelector(".pour-list"),r=s.querySelector(".pour-controls"),[L,g]=r.querySelectorAll("button"),d=matchMedia("(prefers-reduced-motion: reduce)"),G=new AbortController,{signal:y}=G;let m,B=!1,F=0,V=0,x=!1,w=d.matches?J[1]:0,M=!d.matches,H=-1;function W(o){H!==o&&(H=o,Array.from(z.children).forEach((k,h)=>{const q=k.firstElementChild;o===h&&!x?q.setAttribute("aria-current","step"):q.removeAttribute("aria-current")}))}function f(o){i=o,s.dataset.flavour=i.id,z.replaceChildren(...i.steps.map(({title:k,text:h},q)=>{const j=document.createElement("li"),a=document.createElement(x?"div":"button");return x||(a.type="button"),a.className="pour-row",a.innerHTML=`<span class="pour-index">0${q+1}</span><span><span class="pour-step-title"></span><span class="pour-details"></span></span>`,a.querySelector(".pour-step-title").textContent=k,a.querySelector(".pour-details").textContent=h,x||a.addEventListener("click",()=>I(q)),j.append(a),j})),H=-1,m?.update(i),S()}function S(){W(w<2.1?0:w<8.12?1:2),m?.render(w)}function C(o){F=0,V&&(w=Math.min(R,w+Math.min(.08,(o-V)/1e3))),V=o,S(),w===R?(M=!1,b()):F=requestAnimationFrame(C)}function b(){cancelAnimationFrame(F),V=0,!x&&(r.hidden=d.matches,r.toggleAttribute("data-pending",!m),L.disabled=w===R,L.innerHTML=M?T("pause","Pause"):T("play","Play"),m&&M&&B&&!document.hidden&&(F=requestAnimationFrame(C)))}function I(o){M=!d.matches,w=M?be[o]:J[o],S(),b()}function Y(){x=!0,b(),r.hidden=n.hidden=!0,t.removeAttribute("hidden"),m?.dispose(),m=null,f(i)}function e(){!m||x||(m.resize(),S())}function p(){if(!(m||x))try{if(n.hidden=!1,!n.getContext("webgl2",{alpha:!0,antialias:!0,powerPreference:"low-power"}))return Y();m=Ce(n,i),e(),t.setAttribute("hidden","")}catch(o){console.warn("Serving illustration in use.",o),Y()}}f(i);const u=new IntersectionObserver(([o])=>{B=o.intersectionRatio>=.24,o.isIntersecting&&p(),b()},{threshold:[0,.24]});u.observe(c);const v=new ResizeObserver(e);return v.observe(c),n.addEventListener("webglcontextlost",Y,{signal:y}),document.addEventListener("visibilitychange",b,{signal:y}),d.addEventListener("change",()=>I(1),{signal:y}),L.addEventListener("click",()=>{M=!M,b()},{signal:y}),g.addEventListener("click",()=>I(0),{signal:y}),{update:f,dispose(){G.abort(),u.disconnect(),v.disconnect(),cancelAnimationFrame(F),m?.dispose(),s.replaceChildren()}}}export{Ve as mountPour};
