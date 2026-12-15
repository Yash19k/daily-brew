// Shared print artwork for the cylindrical label and the 2D fallback.
export function seedRandom(seed) {
  return () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296)
}
export function labelArt(p) {
  const canvas = document.createElement('canvas')
  canvas.width = 3072
  canvas.height = 1536
  const c = canvas.getContext('2d')
  const hazel = p.id === 'hazelnut'
  const paper = hazel ? '#efb567' : '#f9ecd3'
  const ink = hazel ? '#401d10' : '#24140e'
  const accent = hazel ? '#83371b' : '#d54818'
  const light = '#ffefd0'
  const rng = seedRandom(98)
  c.translate(1536,0)
  c.fillStyle = paper
  c.fillRect(-1536,0,3072,1536)
  c.textAlign='center'
  function type(t,y,size,font='Anton',colour=ink,kern=0,max=940) {
    c.fillStyle=colour
    c.font=size+'px '+font
    c.letterSpacing=kern+'px'
    c.fillText(t,0,y,max)
  }
  function lines(points, col, stroke=0) {
    c.beginPath()
    for (const [x,y] of points) c.lineTo(x,y)
    if (stroke) { c.strokeStyle=col; c.lineWidth=stroke; c.stroke() }
    else { c.fillStyle=col; c.fill() }
  }
  function circle(x,y,r,col) {
    c.beginPath()
    c.arc(x,y,r,0,2*Math.PI)
    c.fillStyle=col
    c.fill()
  }
  function star(x,y,r,col) {
    const pts=Array.from({length:16},(_,i)=>{
      const a=Math.PI*i/8, rad=i%2?r*.34:r
      return [x+Math.cos(a)*rad,y+Math.sin(a)*rad]
    })
    lines(pts,col)
  }
  // Tiny sun and letterpress rules
  circle(0,94,39,accent)
  for(let i=0;i<=14;i++){
    const a=i*Math.PI/14
    lines([[50*Math.cos(a),94-50*Math.sin(a)],[73*Math.cos(a),94-73*Math.sin(a)]],accent,6)
  }
  c.fillStyle=paper
  c.fillRect(-50,94,100,44)
  for(let i=0;i<3;i++)lines([[-48+i*9,99+i*9],[48-i*9,99+i*9]],accent,5)
  for(const m of [-1,1])lines([[98*m,95],[432*m,95]],ink,3)
  type('DAILY',445,353,'Anton',ink,-8,830)
  type('BREW',782,353,'Anton',ink,-8,830)
  type('COLD BREW COFFEE',873,54,'Arial Black, sans-serif',ink,9,830)
  // Layered woodcut coffee country panorama
  const hill=(x,i)=> 1047+i*63+49*Math.sin(x*.009+i*4)+36*Math.sin(x*.0042+i)+
    Math.sin(x*.033+i)*7+Math.sin(x*.115+i)*2
  circle(0,1074,144,accent)
  for(let i=0;i<3;i++){
    const pts=[]
    for(let x=-1536;x<=1536;x+=3) pts.push([x,hill(x,i)+rng()*4])
    const tone = [hazel?'#bc6d2d':'#df884c',hazel?'#8b461e':'#b64215',ink][i]
    lines([...pts,[1536,1280],[-1536,1280]],tone)
    if(i<2) continue
    for(let x=-1528;x<1536;x+=11){
      const y=hill(x,2)
      const h=rng()**3*63
      lines([[x-7,y+8],[x,y-h],[x+8,y+7]],ink)
    }
    for(let j=-65;j<65;j++){
      const x=j*24,y=hill(x,2)+16
      c.strokeStyle=paper
      c.lineWidth=3
      c.beginPath()
      c.moveTo(x,y)
      c.quadraticCurveTo(x+Math.sin(x*.006)*70,y+27,x*1.19,1290)
      c.stroke()
    }
  }
  c.fillStyle=ink
  c.fillRect(-1536,1244,3072,292)
  c.fillStyle=accent
  c.fillRect(-1536,1250,3072,187)
  type(p.flavour.toUpperCase(),1392,124,'Anton',light,6,665)
  for(const m of [-1,1])star(394*m,1345,33,light)
  type('NET VOL.  '+p.volumeMl+' ml',1505,46,'Arial Black, sans-serif',light,5)
  for (const m of [-1,1]) {
    c.save()
    c.translate(804*m,0)
    lines([[0,95],[0,930]],ink,2)
    c.rotate(-Math.PI/2)
    c.translate(-515,0)
    type('SLOW BREWED   ✦   SERVE COLD',-28,32,'Arial Black, sans-serif',ink,5)
    c.restore()
  }
  c.save()
  c.translate(1160,0)
  type('DAILY BREW',300,118,'Anton',ink,1,510)
  type(p.flavour.toUpperCase(),404,63,'Anton',accent,6,530)
  type('INGREDIENTS',570,39,'Arial Black, sans-serif',ink,4)
  p.ingredients.forEach((s,i)=>type(s,640+i*50,39,'Arial',ink,2))
  c.restore()
  c.save()
  c.translate(-1140,0)
  type('TASTING NOTES',260,41,'Arial Black, sans-serif',ink,3)
  p.notes.forEach((s,i)=>type(s,340+i*58,42,'Arial',ink,2))
  for(let i=0;i<90;i++){
    c.fillStyle=ink
    c.fillRect(-205+4.6*i,625,1+rng()*5,140)
  }
  type('DAILY BREW',830,37,'Arial Black, sans-serif',ink,6)
  c.restore()
  // Subtle fibre grain, including the ink
  const pixels=c.getImageData(0,0,3072,1536), d=pixels.data
  for(let i=0;i<d.length;i+=4){
    const n=(rng()-.5)*19
    d[i]+=n;d[i+1]+=n;d[i+2]+=n
  }
  c.putImageData(pixels,0,0)
  return canvas
}

export function paintPoster(canvas,art) {
  canvas.width=440
  canvas.height=1100
  const c=canvas.getContext('2d')
  function grad(x,w,stops) {
    const g=c.createLinearGradient(x,0,x+w,0)
    stops.forEach(([p,col])=>g.addColorStop(p,col))
    return g
  }
  const body=new Path2D('M122 60H318V208Q318 250 356 276Q415 312 415 385V1050Q415 1095 374 1095H66Q25 1095 25 1050V385Q25 312 84 276Q122 250 122 208Z')
  c.fillStyle=grad(25,390,[[0,'#20100b'],[.04,'#814323'],[.08,'#241109'],[.16,'#553931'],[.19,'#957061'],[.24,'#462f25'],[.52,'#22120a'],[.85,'#120807'],[.94,'#543429'],[1,'#120a08']])
  c.fill(body)
  c.fillStyle=grad(103,234,[[0,'#0b0a09'],[.24,'#494341'],[.57,'#211d1a'],[1,'#090706']])
  c.beginPath();c.roundRect(103,6,234,94,16);c.fill()
  for(let i=112;i<332;i+=5){c.fillStyle='#0007';c.fillRect(i,14,2,64)}
  for(let x=-195;x<195;x++){
    const u=Math.asin(x/195)/(Math.PI*2)+.5
    c.drawImage(art,u*3072,0,4,1536,220+x,456,1.3,485)
  }
  c.fillStyle=grad(25,390,[[0,'#230f0988'],[.2,'#fff2d82a'],[.48,'#210c0000'],[.8,'#1f0b0020'],[1,'#1d0b00ac']])
  c.fillRect(25,456,390,485)
}
