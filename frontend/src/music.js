// Original, slow electric-piano loop. All notes are generated on the device.
const score = [
  [[38,54,57,61,64], [69, null, 66, 64]],
  [[42,52,57,61], [null, 61, 64, null]],
  [[43,54,59,62], [66, 69, null, 71]],
  [[45,52,59,62], [69, null, null, 64]],
  [[47,54,57,62], [66, null, 64, 62]],
  [[42,52,57,61], [61, null, null, 57]],
  [[43,50,59,62], [59, 62, 66, null]],
  [[45,52,59,61], [64, null, 61, null]],
]
const beat = 60 / 66

function instrument(ctx) {
  const out = ctx.createGain()
  const space = ctx.createDelay()
  const echo = ctx.createGain()
  const tone = ctx.createBiquadFilter()
  tone.frequency.value = 1800
  out.gain.value = 0
  space.delayTime.value = beat * .75
  echo.gain.value = .19
  tone.connect(out).connect(ctx.destination)
  tone.connect(space).connect(echo)
  echo.connect(space)
  echo.connect(out)

  function note(key, when, volume, length, attack = .035) {
    const hz = 440 * 2 ** ((key - 69) / 12)
    for (const [ratio, weight] of [[1,1],[2.003,.18],[3.99,.045]]) {
      const voice = ctx.createOscillator()
      const gain = ctx.createGain()
      const end = when + length / Math.sqrt(ratio)
      voice.frequency.value = hz * ratio
      gain.gain.setValueAtTime(0,when)
      gain.gain.linearRampToValueAtTime(volume*weight,when+attack)
      gain.gain.exponentialRampToValueAtTime(.00001,end)
      voice.connect(gain).connect(tone)
      voice.start(when)
      voice.stop(end+.01)
    }
  }
  let bar=0, next=ctx.currentTime+.05
  function schedule(){
    while(next < ctx.currentTime+.35){
      const [chord,phrase] = score[bar%score.length]
      chord.forEach((n,i)=>note(n,next+i*.072,i===0?.11:.055,6.8,.12))
      phrase.forEach((n,i)=>{
        if(n) note(n,next+beat*(i+.38),.082,3.9)
      })
      next+=4*beat
      bar++
    }
  }
  return {
    schedule,
    fade(on){out.gain.setTargetAtTime(on?.48:0,ctx.currentTime,on?.3:.045)},
    tap(key){note(key,ctx.currentTime+.01,.066,.52,.012)}
  }
}

export function mountMusic(){
  const toggle=document.createElement('button')
  toggle.className='music'
  toggle.type='button'
  toggle.innerHTML='<span aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>'
  const slot=document.createElement('div')
  slot.className='music-slot'
  document.querySelector('header .cta').before(slot)
  slot.append(toggle)
  const AC=window.AudioContext||window.webkitAudioContext
  if(!AC){slot.remove();return ()=>{}}
  let context, piano, timer, stop, enabled=false, floating=false
  function display(){
    const label=enabled?'Pause music':'Play music'
    toggle.title=label
    toggle.setAttribute('aria-label',label)
    toggle.setAttribute('aria-pressed',String(enabled))
    if(floating && enabled){
      if(toggle.parentNode!==document.body)document.body.append(toggle)
    } else if(toggle.parentNode!==slot) slot.append(toggle)
  }
  function playback(){
    clearTimeout(stop)
    clearInterval(timer)
    if(!context)return
    if(!enabled || document.hidden){
      piano.fade(false)
      stop=setTimeout(()=>context.suspend(),250)
      return
    }
    context.resume().catch(()=>{enabled=false;display();playback()})
    piano.fade(true)
    piano.schedule()
    timer=setInterval(piano.schedule,160)
  }
  function touch(e){
    const control=e.target.closest('button,a')
    if(!enabled || !control || control===toggle || control.disabled)return
    piano.tap(control.dataset.id ? 76 : control.matches('a') ? 69 : 73)
  }
  // The brand film has its own sound: starting any video or audio stops the piano (ADR-059).
  function quiet(e){
    if(!enabled || !(e.target instanceof HTMLMediaElement))return
    enabled=false
    display()
    playback()
  }
  toggle.onclick=()=>{
    if(!context){
      context=new AC()
      piano=instrument(context)
    }
    enabled=!enabled
    display()
    playback()
  }
  const observer=new IntersectionObserver(([entry])=>{
    floating=!entry.isIntersecting
    display()
  })
  observer.observe(slot)
  document.addEventListener('click',touch,true)
  document.addEventListener('visibilitychange',playback)
  document.addEventListener('play',quiet,true)
  display()
  return ()=>{
    observer.disconnect()
    document.removeEventListener('click',touch,true)
    document.removeEventListener('visibilitychange',playback)
    document.removeEventListener('play',quiet,true)
    clearInterval(timer)
    clearTimeout(stop)
    context?.close()
    toggle.remove()
    slot.remove()
  }
}
