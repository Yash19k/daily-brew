import React, {useEffect, useLayoutEffect, useRef, useState} from 'react'
import {AbsoluteFill, continueRender, delayRender, useCurrentFrame, useVideoConfig, cancelRender} from 'remotion'
import '@fontsource/anton/latin.css'
import '@fontsource-variable/dm-sans'
import '@fontsource-variable/fraunces'
import '@fontsource-variable/fraunces/wght-italic.css'
import '@fontsource/caveat/latin-700.css'
// @ts-ignore
import {Engine} from './engine/core.js'
// @ts-ignore
import {FACTORIES} from './factories.js'
// @ts-ignore
import {SCENES} from './timeline.js'

// The whole picture is drawn by one WebGL engine; React only hands it the frame.
export const Film: React.FC<{offset?: number; scenes?: any[]; options?: any; map?: number[][]}> = ({offset = 0, scenes = SCENES, options = {}, map}) => {
  const local = useCurrentFrame()
  // optional edit list: [[sourceFrom, length], ...] played back to back
  let frame = local + offset
  if (map) { let acc = 0; for (const [from, len] of map) { if (local < acc + len) { frame = from + local - acc; break } acc += len } }
  const {width, height} = useVideoConfig()
  const canvas = useRef<HTMLCanvasElement>(null)
  const engine = useRef<any>(null)
  const [handle] = useState(() => delayRender('engine'))
  useEffect(() => () => engine.current?.renderer.dispose(), [])
  useLayoutEffect(() => {
    if (!canvas.current) return
    if (!engine.current) {
      const dpr = typeof window !== 'undefined' ? window.devicePixelRatio || 1 : 1
      engine.current = new Engine(canvas.current, {width, height, dpr, scenes: scenes.filter((s: any) => FACTORIES[s.id]), factories: FACTORIES, options})
    }
    const h = delayRender('frame ' + frame)
    engine.current.prepare(frame)
      .then(() => {
        engine.current.render(frame)
        // SwiftShader renders asynchronously: make sure the frame is complete and
        // presented before Remotion takes its screenshot (avoids torn/tiled frames)
        engine.current.renderer.getContext().finish()
        requestAnimationFrame(() => requestAnimationFrame(() => { continueRender(h); continueRender(handle) }))
      })
      .catch((e: Error) => cancelRender(e))
  }, [frame])
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <canvas ref={canvas} style={{width, height}} width={width} height={height} />
    </AbsoluteFill>
  )
}
