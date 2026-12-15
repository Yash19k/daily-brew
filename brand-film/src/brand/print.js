// Small reusable printing blocks for the pack, review postcards and footer.
const row=(count,draw)=>Array.from({length:count},(_,i)=>draw(i)).join('')
const birds=(x,y)=>`<g transform="translate(${x} ${y})" fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="2.4">
 <path d="M0 0q11-1 16 9q4-14 20-17M37 17q7-2 12 5q3-9 12-9M-19 27q7-1 10 5q3-10 12-10"/></g>`

export function hills(footer=false){
 const width=footer?1500:800, height=footer?190:800
 const horizon=footer?100:475, sunX=width/2, sunY=footer?110:356
 const colors=footer?['#efb472','#d56936','#8e351d','#25150f']:['#f9ba64','#df6530','#ab391e','#602014']
 const layers=colors.map((color,i)=>{
   const edge=x=>horizon+i*(footer?22:45)+(footer?1:1.45)*(32*Math.sin(x*.009+i*3.8)+10*Math.cos(x*.025-i)+2*Math.sin(x*.095)+Math.sin(x*.39)*1.5)
   const path=row(width/3+1|0,j=> (j?'L':'M')+(j*3)+' '+edge(j*3).toFixed(1))+'L'+width+' '+height+'H0Z'
   const trees=i<2?'':row(width/5,j=>{
    const x=j*5,h=4+Math.sin(j*94)**6*(footer?18:37)
    return `M${x} ${edge(x)+5}l-4 -3 3 -4 -2 0 4 -${h} 4 ${h} -2 0 4 10z`
   })
   return `<path fill="${color}" d="${path}${trees}"/>`
 }).join('')
 return `<svg class="hills" viewBox="0 0 ${width} ${height}" preserveAspectRatio="${footer?'xMidYMid slice':'none'}" aria-hidden="true">
 <g transform="translate(${sunX} ${sunY})">
 ${row(84,i=>`<path transform="rotate(${i*360/84})" d="M0 -${footer?86:213}v-${footer?i%2?8:15:i%2?72:140}" stroke="${footer?'#da5220':'#fff7be'}" stroke-width="${footer?2:1.7}" opacity=".52"/>`)}
 <circle r="${footer?78:204}" fill="${footer?'#e85b25':'#ffe5a0'}"/></g>
 ${birds(footer?885:615,footer?42:108)}
 ${layers}
 ${footer?'':row(66,i=>`<path d="M${i*13} ${676+26*Math.cos(i/9)}q-21 60 ${(i-40)*6} 164" stroke="#ffad63" stroke-width="2" fill="none" opacity=".65"/>`)}
 </svg>`
}

const roof=(x,y,r)=>`<g transform="translate(${x} ${y})"><path d="M-${r} 0Q-${r} -${r*.78} 0 -${r*1.2}Q${r} -${r*.78} ${r} 0Z M-2 -${r}v-15h4v15z"/><rect x="-${r+3}" width="${2*r+6}" height="4"/></g>`
const arches=(x,y,n,w,h)=>row(n,i=>`<path fill="var(--light)" d="M${x+i*w} ${y}v-${h}q0-8 ${w*.33}-12q${w*.33} 4 ${w*.33} 12v${h}Z"/>`)
function landmark(city){
 switch(city){
 case 'Pune':return `<path d="M80 244v-76h113v-35h94v35h113v76Z"/>
 ${[96,185,295,384].map(x=>`<path d="M${x-16} 244v-95h32v95ZM${x-20} 149l20-17 20 17Z"/>${arches(x-10,170,2,12,4)}`).join('')}
 <path d="M183 130h114l-17-11h-80zM202 116h76l-38-23Z"/>${arches(215,154,4,14,4)}${arches(220,242,1,60,43)}`
 case 'Delhi':return `<path d="M161 242v-16h12V117h-10v-13h12V81h21V70h88v11h21v23h12v13h-10v109h12v16Z"/>
 <path stroke="var(--light)" stroke-width="3" d="M167 108h146m-120-24h94m-99 40v94m104-94v94"/>
 <path fill="var(--light)" d="M207 244v-75a33 33 0 0 1 66 0v75Z"/><text x="240" y="100" font-size="12" letter-spacing="3" text-anchor="middle" fill="var(--light)">INDIA</text>`
 case 'Chennai':return `<path d="M185 245L197 72h49l17 173ZM186 72V60h70v12zm14-15V35h41v22z"/>${row(4,i=>`<path d="M196 ${85+i*40}h51l2 20h-55Z" fill="var(--light)"/>`)}<path d="M202 39L0 25v56Z" fill="var(--light)"/>`
 case 'Hyderabad':return `<path d="M149 244V122h182v122Z"/>${arches(204,244,1,108,65)}${arches(178,151,8,16,9)}${[157,323].map(x=>`<path d="M${x-14} 244V57h28v187Z"/>${roof(x,54,14)}${row(3,i=>`<path stroke="var(--light)" stroke-width="2" d="M${x-19} ${74+i*24}h38v7h-38z"/>`)}`).join('')}`
 default:{
 const gate=city==='Mumbai'
 return `<path d="M96 244v-87h82v-39h124v39h82v87Z"/>
 ${roof(240,117,gate?20:42)}${[105,180,300,375].map(x=>`<path d="M${x-12} 244V${x===105||x===375?144:111}h24v140Z"/>${roof(x,x===105||x===375?144:111,13)}`).join('')}
 ${arches(120,215,3,17,33)}${arches(316,215,3,17,33)}${arches(196,146,6,15,6)}
 ${gate?arches(204,244,1,108,64):arches(196,223,6,15,53)}`
 }
 }
}
export function postcard(city,i){
 const [sky,light,land]=[['#ffa355','#ffde8e','#7e3521'],['#f28a68','#ffda9c','#542437'],['#6eb6b0','#f7e5a9','#214f50']][i%3]
 return `<div class="print" style="--light:${light};--land:${land}">
 <svg viewBox="0 0 480 286" aria-hidden="true">
 <path fill="${sky}" d="M0 0h480v286H0z"/>
 <circle cx="300" cy="139" r="99" fill="${light}"/>
 ${birds(96,64)}
 <path d="M0 110Q125 181 174 155T480 108V252H0Z" fill="${land}" opacity=".26"/>
 <path d="M0 175Q125 133 225 201T480 143V252H0Z" fill="${land}" opacity=".48"/>
 <g fill="${land}">${landmark(city)}
 ${[16,59,408,461].map((x,j)=>`<g transform="translate(${x} ${112+j%2*56}) rotate(${j%2?10:-9})"><path d="M-4 170L-1 0H2L7 170Z"/>${row(9,k=>`<path transform="rotate(${k*35})" d="M0 0Q24-31 61-5Q36-10 28-5l-1-7-4 8Z"/>`)}</g>`).join('')}
 <path d="M0 233h480v54H0Z"/></g>
 ${row(33,j=>`<path stroke="${light}" opacity=".65" d="M${j*89%480} ${239+j*11%46}h${24+j*3%60}"/>`)}
 </svg><div>Greetings from <strong>${city}</strong><img src="${import.meta.env.BASE_URL}sun.svg" alt=""></div></div>`
}

// Wide panoramic wash, with fine cut lines in the foreground like the label.
export function dawn(){
 const ridge=(level,offset,amp)=>{
   const y=x=>level+amp*(.52*Math.sin(x*.006+offset)+.28*Math.cos(x*.012+offset)+.15*Math.sin(x*.023-offset)+.04*Math.sin(x*.051)+.018*Math.sin(x*.19)+.011*Math.sin(x*.72))
   return 'M0 900 '+row(401,i=>'L'+(i*4)+' '+y(i*4).toFixed(1))+'V900Z'
 }
 const peaks=[ridge(480,3.1,114),ridge(550,2.6,86),ridge(609,4.7,90),ridge(705,4,98)]
 return `<div class="dawn" aria-hidden="true">
 <div class="halo"></div>
 <svg viewBox="0 0 1600 900" preserveAspectRatio="none">
 <defs>
   <linearGradient id="slope" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".2"/><stop offset="1" stop-color="currentColor" stop-opacity=".02"/></linearGradient>
   <clipPath id="farm"><path d="${peaks[3]}"/></clipPath>
 </defs>
 ${peaks.map(d=>'<path fill="url(#slope)" d="'+d+'"/>').join('')}
 <g clip-path="url(#farm)" stroke="currentColor" opacity=".23" fill="none" stroke-width="1.4">
 ${row(112,i=>'<path d="M'+i*15+' 576Q'+(i*18-90)+' 770 '+(i*24-610)+' 902"/>')}
 </g>
 <g class="dawn-birds" opacity=".55">${birds(124,200)}${birds(1255,149)}</g>
 </svg></div>`
}
