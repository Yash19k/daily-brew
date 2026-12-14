import{d as w,c9 as G,y as I,am as L,ao as V,G as D,e as E,_ as N,a as T,dn as M,aE as U}from"./three.core-D1lpBJ8d.js";const q=Math.PI*2,S=i=>i*i;function O(){const o=new Uint8Array(131072);let l=43219;for(let n=0;n<o.length;n++)l=Math.imul(1664525,l)+1013904223|0,o[n]=l>>>24;const e=new G(o,32,32,32);return e.format=I,e.wrapS=e.wrapT=e.wrapR=L,e.minFilter=e.magFilter=V,e.needsUpdate=!0,e}function W(i,o){const l=[],e=[],n=[],a=i?32:42,f=i?56:72;for(let t=0;t<=a;t++){const c=Math.PI*(t/a-.5),s=Math.sin(c),d=Math.cos(c),p=s/2;for(let v=0;v<f&&!(v>0&&(t===0||t===a));v++){const b=q*v/f,g=Math.sin(b),j=Math.cos(b),k=Math.sin(7*b+s*3+o)+Math.cos(13*b-s*5);if(i){const u=Math.sin(19*b+.8*s)*.0035,h=(.47-.072*s-.107*Math.max(0,s)**3+k*.006+u)*d,x=g*h+.032*s*s,y=j*h*.95,z=Math.max(0,-s-.81)*.3;l.push(x,p+z-d*.025+.012*x,y),e.push(0,0,o)}else{const u=g*(.26+Math.abs(g)*.74),h=Math.sign(j)*Math.sqrt(1-u*u),x=d**.88*(1+k*.012),y=u+.018*Math.sin(19*s+o)+.007*Math.cos(51*s),z=h>0?Math.abs(y):2,R=.11*Math.exp(-z*31)+.043*Math.exp(-z*6),_=.067*Math.sin(s*3.65+.52*o)+.019*Math.sin(9*s+o),F=(.35*u*(1-s*.07)+_*.56)*x,C=(h*(h>0?.208:.264)-R+.012*u)*x;l.push(F,p+.042*F,C),e.push(h>0?y:g<0?-2:2,h,o)}}}const m=(t,c)=>t===0?0:1+(t-1)*f+(t===a?0:c%f);for(let t=0;t<a;t++)for(let c=0;c<f;c++){const s=m(t,c),d=m(t,c+1),p=m(t+1,c),v=m(t+1,c+1);t>0&&n.push(s,d,p),t<a-1&&n.push(d,v,p)}const r=new U;return r.setAttribute("position",new M(l,3)),r.setAttribute("feature",new M(e,3)),r.setIndex(n),r.computeVertexNormals(),r.center()}function X(i){const o=new N(2,2,2,16,16,16),l=o.attributes.position,e=new T,n=new T,a=[];for(let f=0;f<l.count;f++){e.fromBufferAttribute(l,f);for(let p=0;p<3;p++)e.setComponent(p,Math.sin(Math.PI*e.getComponent(p)/2));n.copy(e).clampScalar(-.73,.73),e.sub(n).setLength(.27).add(n);const{x:m,y:r,z:t}=e,c=.023*Math.sin(3*m+5*r+i)*Math.cos(t*5-r),s=.008*Math.sin(m*7-r*8+5*t+i),d=.083*Math.exp(-5*(S(m)+S(r-.17)));e.multiplyScalar(.365*(1+c+s-d)),l.setXYZ(f,e.x+.012*r*t,e.y*.99,e.z),a.push(0,0,i)}return o.setAttribute("feature",new M(a,3)),o.computeVertexNormals(),o}const A=`
  varying vec3 obj, norm, eye, point, shape, objectRay;
`,Y=A+`
  attribute vec3 feature;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.);
    point = mv.xyz;
    eye = isOrthographic ? vec3(0., 0., 1.) : -mv.xyz;
    objectRay = -eye * normalMatrix;
    norm = normalMatrix * normal;
    obj = position;
    shape = feature;
    gl_Position = projectionMatrix * mv;
  }
`,P=A+`
  uniform highp sampler3D field;

  vec4 grain(vec3 p) {
    return texture(field, (p + vec3(shape.z * 3.19)) / 32.) - 0.5;
  }

  // Differentiate local relief in view space using the object's projected
  // scale, so a close-up and a tiny seed have the same surface roughness.
  vec3 embossed(vec3 n, float height) {
    vec3 dx = dFdx(point), dy = dFdy(point);
    vec3 s = cross(dy, n), t = cross(n, dx);
    float det = dot(dx, s);
    float units = length(norm);
    vec3 gradient = dFdx(height) * s + dFdy(height) * t;
    return normalize(n - gradient * sign(det) / max(abs(det) * units, 1e-10));
  }

  vec3 srgbToLinear(vec3 c) {
    return pow(max(vec3(0.), c + .055) / 1.055, vec3(2.4));
  }
`,B=P+`
  void main() {
    vec4 cloudy = grain(obj * 6.);
    vec4 mid = grain(obj * 23. + cloudy.xyz * .75);
    vec4 fine = grain(obj * 84.);
    vec3 n = normalize(norm);
    vec3 v = normalize(eye);
    vec3 l = normalize(vec3(-.67, .84, .55));
    vec3 r = normalize(vec3(1., .2, -.42));
    float patina = .46 * cloudy.x + .4 * mid.x + .32 * fine.x;
    float relief = .0085 * cloudy.z + .0048 * mid.y + .0025 * fine.y;

    #ifdef NUT
      vec3 fibres = vec3(obj.x - .02 * obj.y, obj.y * .14, obj.z);
      vec4 stripes = grain(42. * fibres + .54 * cloudy.xyz);
      vec4 thin = grain(131. * fibres + cloudy.xyz);
      float cut = smoothstep(.21, .45, stripes.g + thin.z * .35);
      relief += .0026 * stripes.r - .002 * cut;
      float crown = smoothstep(.24, .29, -obj.y + .26 * obj.z + .032 * mid.z + cloudy.x * .044);
      vec3 bark = mix(vec3(.39, .151, .052), vec3(.97, .61, .31),
                       .54 + patina * .47 + .55 * stripes.x + .3 * thin.x - .32 * cut);
      vec3 husk = vec3(.94, .746, .494) + (.53 * mid.w + fine.z) * .18;
      float pale = smoothstep(.19, .49, obj.y + .07 * stripes.x + .04 * mid.r);
      vec3 colour = mix(bark, husk, max(crown, pale * .9));
      float occlusion = 1.;
      float gloss = mix(.24, .095, crown);
    #else
      float d = shape.y > 0. ? abs(shape.x) : 1.;
      float crease = 1. - smoothstep(.005, .099, d + .02 * mid.x);
      float occlusion = 1. - .41 * exp(-12. * d) - .52 * crease;
      vec3 colour = mix(vec3(.19,.062,.026), vec3(.68,.32,.13),
                        .52 + patina * 1.3 + .16 * cloudy.w + .07 * fine.w);
      float parchment = smoothstep(.01,.068,d) * (1. - smoothstep(.068,.16,d));
      float flecks = smoothstep(-.04,.29, mid.z + .5 * fine.y + .1 * cloudy.z);
      colour = mix(colour, vec3(.85,.57,.29), parchment * (.14 + .77 * flecks));
      relief += .005 * mid.r + .0027 * fine.z;
      float gloss = .33 + .22 * cloudy.x;
    #endif

    n = embossed(n, relief);
    float diffuse = max(0., dot(n, l) * .68 + .32);
    float edge = pow(clamp(1. - dot(v, n), 0., 1.), 3.);
    float key = max(0., dot(n, normalize(l + v)));
    float fill = max(0., dot(n, normalize(r + v)));
    float sheen = gloss * (.5 * pow(key, 12.) + .72 * pow(key, 78.) + .87 * pow(fill, 40.));
    vec3 warm = vec3(1., .827, .68);
    vec3 c = colour * (.36 + .73 * diffuse + .1 * n.y);
    c += warm * (.19 * edge + .23 * pow(max(dot(r, n), 0.), 4.));
    c += sheen * vec3(1., .925, .84);
    gl_FragColor = vec4(srgbToLinear(c * occlusion), 1.);
    #include <colorspace_fragment>
  }
`,Z=P+`
  float glint(float x, float width) {
    return 1. - smoothstep(width * .35, width, abs(x));
  }

  void main() {
    vec4 warp = grain(obj * 5.);
    vec4 haze = grain(obj * 14.);
    vec4 crystal = grain(obj * 47.);
    vec3 n = embossed(normalize(norm), .011 * warp.y + .003 * haze.z + .0014 * crystal.y);
    vec3 view = normalize(eye);
    vec3 reflected = reflect(-view, n);
    float rim = pow(clamp(1. - dot(n, view), 0., 1.), 2.1);
    float strip = glint(reflected.x + .74, .17) + glint(reflected.y - .78, .15);
    float dark = glint(reflected.x - .87, .14) + glint(reflected.y + .86, .19);

    // Refract through the entrance face, then intersect the three rear
    // slabs. Close pairs of intersections catch light at a submerged edge.
    vec3 p = obj / .365;
    vec3 face = normalize(p - clamp(p, -.7, .7));
    vec3 ray = refract(normalize(objectRay), face, .752);
    ray = normalize(ray + .063 * warp.xyz + .029 * haze.xyz);
    vec3 distanceToBack = (vec3(1.) - p * sign(ray)) / max(abs(ray), vec3(.001));
    float depth = max(0., min(min(distanceToBack.x, distanceToBack.y), distanceToBack.z));
    vec3 exitPoint = p + depth * ray;
    vec3 b = abs(exitPoint);
    float join = max(max(min(b.x,b.y), min(b.x,b.z)), min(b.y,b.z));
    float backEdge = smoothstep(.73, .97, join + .081 * haze.x);
    float border = glint(join - .795 + .048 * haze.y, .041);

    vec3 local = p + .51 * depth * ray;
    vec4 faults = grain(local * 3.4);
    vec4 facets = grain(exitPoint * 2.8);
    float vein = local.y - .48 * local.x + .29 * local.z + .16 * faults.r;
    float splits = glint(vein + .24, .04) + glint(vein + .44 * local.x - .47, .021);
    splits += glint(local.z + .26 * local.x - .36 + .09 * facets.g, .032);
    float bubbles = smoothstep(.26, .49, crystal.r + .27 * faults.r);
    float frost = smoothstep(-.04, .39, faults.b + facets.r * .38 + .38 * crystal.w);
    float diffuse = .5 + .5 * dot(n, normalize(vec3(-.47,.88,.24)));
    vec3 silver = vec3(.64,.631,.603);
    vec3 c = mix(silver, vec3(.993,.996,1.), diffuse);
    c += .15 * facets.r + .096 * haze.w + .068 * crystal.b;
    c -= vec3(.36,.32,.28) * (backEdge * (.78 + .66 * facets.w) + dark * .57);
    c = mix(c, vec3(1.), clamp(frost * .53 + bubbles + splits * .69 + border * .43, 0., 1.));
    c += .46 * strip + .23 * rim;
    c -= .26 * smoothstep(.46, .99, rim);
    float opacity = clamp(.42 + .5 * (backEdge + rim + strip + dark + splits + bubbles + frost), .0, .97);
    gl_FragColor = vec4(srgbToLinear(c), opacity);
    #include <colorspace_fragment>
  }
`;function J(){const i=O(),o={vertexShader:Y,uniforms:{field:{value:i}}},l={bean:new w({...o,fragmentShader:B}),nut:new w({...o,fragmentShader:B,defines:{NUT:1}}),ice:new w({...o,fragmentShader:Z,transparent:!0,depthWrite:!1})},e=new Map;function n(a){return(f=1)=>{const m=Math.abs(Math.floor(f))%3,r=a+m;e.has(r)||e.set(r,a==="ice"?X(m):W(a==="nut",m));const t=new D,c=new E(e.get(r),l[a]);return a==="ice"&&c.rotation.set(.29,-.36,.08),t.add(c),t}}return{bean:n("bean"),nut:n("nut"),ice:n("ice"),dispose(){for(const a of e.values())a.dispose();e.clear();for(const a of Object.values(l))a.dispose();i.dispose()}}}export{J as createIngredients};
