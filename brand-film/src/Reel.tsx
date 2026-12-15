import React from 'react'
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame, interpolate, spring, useVideoConfig, Img} from 'remotion'
import '@fontsource/anton/latin.css'
import '@fontsource-variable/dm-sans'
import '@fontsource-variable/fraunces'
import '@fontsource-variable/fraunces/wght-italic.css'
import '@fontsource/caveat/latin-700.css'

// 15 s vertical reel, 1080 x 1920. The footage is the film re-rendered at
// 3840 x 2160 for six beat-aligned segments (composition ReelSource, without
// its 16:9 typography), cropped to 9:16 and scaled DOWN to 1080 x 1920.
// Typography is re-set natively for the vertical frame.
export const REEL_MAP: [number, number][] = [[45, 75], [630, 90], [780, 45], [1050, 75], [1245, 42], [1662, 123]]
// crop centre per segment, in 1920-wide film pixels; [from, to, f0, f1] eases between two
// centres over local frames f0..f1 (the pour: hold the bottle and glass, then settle on the glass)
const CROP_X: (number | [number, number, number, number])[] = [960, 960, 960, [1065, 945, 8, 26], 960, 948]
const cropAt = (i: number, local: number) => {
  const c = CROP_X[i]
  if (typeof c === 'number') return c
  const t = interpolate(local, [c[2], c[3]], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})
  return c[0] + (c[1] - c[0]) * (t * t * (3 - 2 * t))
}
const INK = '#291710', CREAM = '#F8EFDF', ORANGE = '#C84317'

const seg = (f: number) => {
  let acc = 0
  for (let i = 0; i < REEL_MAP.length; i++) { if (f < acc + REEL_MAP[i][1]) return {i, local: f - acc, start: acc}; acc += REEL_MAP[i][1] }
  return {i: REEL_MAP.length - 1, local: f - acc + REEL_MAP[REEL_MAP.length - 1][1], start: acc - REEL_MAP[REEL_MAP.length - 1][1]}
}

const Word: React.FC<{text: string; at: number; y: number; size?: number; color?: string; font?: string; italic?: boolean; weight?: number; from?: 'up' | 'down' | 'scale'; left?: number}> = ({text, at, y, size = 220, color = INK, font = 'Anton', italic = false, weight = 400, from = 'scale', left}) => {
  const f = useCurrentFrame()
  const {fps} = useVideoConfig()
  if (f < at) return null
  const s = spring({frame: f - at, fps, config: {damping: 13, stiffness: 160}})
  const o = interpolate(f - at, [0, 4], [0, 1], {extrapolateRight: 'clamp'})
  const ty = from === 'up' ? (1 - s) * -80 : from === 'down' ? (1 - s) * 80 : 0
  const sc = from === 'scale' ? 1.2 - .2 * s : 1
  return <div style={{position: 'absolute', left: left ?? 0, right: left === undefined ? 0 : undefined, top: y, textAlign: left === undefined ? 'center' : 'left', transformOrigin: left === undefined ? '50% 50%' : '0 50%', font: `${italic ? 'italic ' : ''}${weight} ${size}px/${1} ${font === 'Anton' ? 'Anton' : `"${font}"`}`, letterSpacing: font === 'Anton' ? -size * .02 : -size * .05, color, opacity: o, transform: `translateY(${ty}px) scale(${sc}, ${sc * (font === 'Anton' ? .92 : 1)})`}}>{text}</div>
}

export const Reel: React.FC = () => {
  const f = useCurrentFrame()
  const {i, start, local} = seg(f)
  const k = 1920 / 2160
  const left = 540 - cropAt(i, local) * 2 * k
  return (
    <AbsoluteFill style={{background: '#000', overflow: 'hidden'}}>
      <OffthreadVideo src={staticFile('reel/reel-src.mp4')} style={{position: 'absolute', top: 0, left, width: 3840 * k, height: 1920}} muted />
      {i === 0 && <><Word text="GOOD" at={start + 52} y={300} color={CREAM} size={240} from="down" /><Word text="MORNING." at={start + 55} y={1420} color={CREAM} size={200} from="up" /></>}
      {i === 1 && <><Word text="DAILY" at={start + 31} y={210} color={CREAM} size={300} from="down" /><Word text="BREW" at={start + 33} y={1440} color={CREAM} size={300} from="up" /></>}
      {i === 2 && (f < start + 30 ? <Word text="CLASSIC." at={start} y={200} size={230} /> : <Word text="HAZELNUT." at={start + 30} y={200} size={210} color="#411F12" />)}
      {i === 3 && <><Word text="ICE." at={start + 2} y={150} size={200} left={84} /><Word text="POUR." at={start + 16} y={360} size={200} left={84} /><Word text="ENJOY." at={start + 60} y={1600} size={180} color={ORANGE} /></>}
      {i === 4 && <><Word text="6 BOTTLES." at={start + 2} y={150} size={210} /><Word text="200 ML EACH." at={start + 14} y={1640} size={150} color={ORANGE} /></>}
      {i === 5 && <EndCard start={start} />}
    </AbsoluteFill>
  )
}

const EndCard: React.FC<{start: number}> = ({start}) => {
  const f = useCurrentFrame()
  const {fps} = useVideoConfig()
  const s = (at: number) => spring({frame: f - start - at, fps, config: {damping: 14, stiffness: 140}})
  const o = (at: number) => interpolate(f - start - at, [0, 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})
  return <>
    <Img src={staticFile('sun.svg')} style={{position: 'absolute', left: 540 - 60, top: 120, width: 120, opacity: o(28), transform: `scale(${.5 + .5 * s(28)}) rotate(${(1 - s(28)) * -30}deg)`}} />
    <div style={{position: 'absolute', top: 250, width: '100%', textAlign: 'center', font: '400 172px/1 Anton', letterSpacing: -4, color: INK, opacity: o(32), transform: `translateY(${(1 - s(32)) * 30}px) scaleY(.92)`}}>DAILY BREW.</div>
    <div style={{position: 'absolute', top: 452, width: '100%', textAlign: 'center', font: '570 76px/1.04 "Fraunces Variable"', letterSpacing: -4, color: INK, opacity: o(40), transform: `translateY(${(1 - s(40)) * 24}px)`}}>Slow brewed.<br /><i style={{fontWeight: 470, color: ORANGE}}>Worth the wait.</i></div>
    <div style={{position: 'absolute', top: 1720, left: 540 - 250, width: 500, height: 96, borderRadius: 48, background: ORANGE, color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 26, font: '650 30px "DM Sans Variable"', letterSpacing: 2.5, opacity: o(50), transform: `scale(${.85 + .15 * s(50)})`}}>EXPLORE THE 6-PACK <span style={{fontSize: 34}}>→</span></div>
  </>
}
