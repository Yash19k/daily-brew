import {mountMusic} from './music'
import {hills,dawn} from './print'
import '@fontsource/anton/latin.css'
import '@fontsource-variable/dm-sans'
import '@fontsource-variable/fraunces'
import '@fontsource-variable/fraunces/wght-italic.css'
import '@fontsource/caveat/latin-700.css'
import './style.css'
// Product data and offer state come from Flask (templates/product.html), not from bundled JSON.
const data=JSON.parse(document.getElementById('brew-data').textContent)
const esc=v=>typeof v==='string'?v.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]):Array.isArray(v)?v.map(esc):v&&typeof v==='object'?Object.fromEntries(Object.entries(v).map(([k,x])=>[k,esc(x)])):v
const sun=import.meta.env.BASE_URL+'sun.svg', promo=data.offer
import {labelArt,paintPoster} from './artwork'
import {mountEditorial} from './editorial'
import './collection.css'
import './film.css'
const $=s=>document.querySelector(s)
const products=esc(data.products), parts=[]
let product=products.find(p=>p.id===data.slug)??products[0], count=1, stage
const arrow='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>'
const nav='<a href="#product">The brew</a><a href="#ingredients">Ingredients</a><a href="#pour">How to serve</a><a href="#faq">FAQs</a>'
const choices=()=>'<div class="choices">'+products.map((p,i)=>'<button data-id="'+p.id+'"><span class="seed '+p.id+'"></span>'+p.flavour+'</button>').join('')+'</div>'
$('#hero').innerHTML=`
${dawn()}${promo?`<div class="offer" role="note" aria-label="Current offer" ${promo.active?'':'hidden'}>✦ &nbsp; Flat ${promo.percent}% off with code <strong>${esc(promo.code)}</strong> <small>Ends ${esc(promo.ends)}</small> &nbsp; ✦</div>`:''}
<header><a href="#top" class="brand"><img src="${sun}" alt="">DAILY BREW<sup>™</sup></a>
<nav>${nav}</nav><a class="cta" href="#product">View 6-pack ${arrow}</a><button aria-expanded="false" class="menu" aria-label="Menu"><span></span></button></header>
<h1><span>DAILY</span><span>BREW</span></h1>
<div class="hand"><span></span><svg width="76" height="43" viewBox="0 0 76 43" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M3 3Q19 36 69 28M56 18L70 28L58 39"/></svg></div>
<div class="motto">Slow brewed.<br><i>Worth the wait.</i></div>
<div class="select"><div class="micro">Choose flavour</div>${choices()}<div class="cost" aria-live="polite"></div></div>
<a class="scroll micro" href="#product"><b>${arrow}</b> Scroll to explore</a>
<div class="turn micro">↶ &nbsp; Drag to rotate &nbsp; ↷</div>
<div class="handle" role="button" tabindex="0" aria-label="Rotate bottle with arrow keys or drag"></div>
`
const disposeMusic=mountMusic()
const offer=$('.offer')
// The server decides the initial state. This flips the banner at the exact start and end:
// server time plus the larger of the monotonic and wall-clock elapsed times, so a sleeping
// device cannot keep an expired offer visible. Long waits are capped; tab focus rechecks.
const perf0=performance.now(), wall0=Date.now()
const serverNow=()=>promo.now_ms+Math.max(performance.now()-perf0,Date.now()-wall0)
let offerTimer
function schedule(){
 if(!offer)return
 clearTimeout(offerTimer)
 const now=serverNow()
 if(now>=promo.end_ms){offer.remove();return}
 offer.hidden=now<promo.start_ms||!promo.eligible.includes(product.id)
 offerTimer=setTimeout(schedule,Math.min(3600000,(now<promo.start_ms?promo.start_ms:promo.end_ms)-now+25))
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden)schedule()})
schedule()
$('.menu').onclick=()=>{const on=$('header').classList.toggle('open');$('.menu').setAttribute('aria-expanded',on)}
$('nav').onclick=()=>{if($('.open'))$('.menu').click()}
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('.open'))$('.menu').click()})
$('#product').innerHTML=`<div class="pack-scene">${hills()}<div class="pack-sticker"><span></span><small>per bottle</small></div><div class="tasting"></div></div><div class="details"><div class="micro"><img src="${sun}" alt=""> Daily Brew &nbsp; / &nbsp; <span class="pack"></span></div>
<h2></h2><p></p>${choices()}<div class="prices"></div><div class="quantity"><div><button aria-label="Remove a pack">−</button><output></output><button aria-label="Add a pack">+</button></div><strong></strong></div><a class="micro" href="#ingredients">Explore ingredients ${arrow}</a></div>`
function totals(){
 $('output').textContent=count
 $('.quantity button').disabled=count===1
 $('.quantity strong').textContent='Total ₹'+(product.price*count).toLocaleString('en-IN')
}
$('.quantity button').onclick=()=>{count--;totals()}
$('.quantity button:last-child').onclick=()=>{count++;totals()}
const arts={}
function render(){
 const p=product
 document.body.dataset.flavour=p.id
 $('.hand span').textContent=p.flavour
 const pack=p.volumeMl+' ml × '+p.packSize+' pack'
 $('.cost').innerHTML='<b>₹'+p.price+'</b> <span>'+pack+'</span>'
 $('.pack').textContent=pack
 $('.details h2').innerHTML='<i>'+p.flavour+'</i> Cold Brew'
 $('.pack-sticker span').textContent='₹'+p.perBottle
 $('.tasting').innerHTML=p.notes.map(note=>'<span>'+note+'</span>').join('')
 $('.details p').textContent=p.description
 $('.prices').innerHTML='<b>₹'+p.price+'</b> <s>MRP ₹'+p.mrp+'</s> <em>Save ₹'+p.savings+'</em>'
 totals()
 document.querySelectorAll('[data-id]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.id===p.id))
 parts.forEach(part=>part.update(p))
 schedule()
}
function paint(){
 const art=arts[product.id]??=labelArt(product)
 paintPoster($('#poster'),art)
 stage?.change(product,art); if(!stage) document.body.style.setProperty('--fallback','url('+document.querySelector('#poster').toDataURL()+')')
}
document.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>{
 if(product.id===b.dataset.id)return
 product=products.find(p=>p.id===b.dataset.id)
 history.replaceState(null,'','/products/'+product.id)
 document.title=data.titles[product.id]
 render();paint()
 if(!matchMedia('(prefers-reduced-motion: reduce)').matches)document.querySelectorAll('h1 span,.hand span').forEach(el=>el.animate([{opacity:.15,translate:'0 30px'},{}],{duration:650,easing:'ease-out'}))
})
render()
parts.push(mountEditorial(product))
const extras=import.meta.glob(['./inside.js','./pour.js'])
for(const mod of Object.values(extras))mod().then(m=>parts.push(m.mountInside?m.mountInside(product):m.mountPour(document.querySelector('#pour'),product)))
Promise.all([document.fonts.load('100px Anton'),document.fonts.ready]).then(async()=>{
 paint()
 try{const {mount}=await import('./stage');stage=mount(product,arts[product.id])}
 catch(e){console.warn(e);document.body.classList.add('flat')}
})
if(import.meta.hot)import.meta.hot.dispose(()=>{disposeMusic();stage?.dispose();parts.forEach(p=>p.dispose())})


