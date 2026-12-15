import React from 'react'
import {Composition, Still} from 'remotion'
import {Film} from './Film'
import {Reel, REEL_MAP} from './Reel'
// @ts-ignore
import {TOTAL, FPS, W, H} from './timeline.js'

const LOOP = [{id: 'loop', name: 'Hero loop', from: 0, to: 100000}]
export const Root: React.FC = () => (
  <>
    {/* The 60-second brand film (render at --scale=2 for 3840 x 2160) */}
    <Composition id="Film" component={Film} durationInFrames={TOTAL} fps={FPS} width={W} height={H} defaultProps={{offset: 0}} />
    {/* Source footage for the vertical reel: six segments, no 16:9 typography; render at scale 2 */}
    <Composition id="ReelSource" component={Film} durationInFrames={450} fps={FPS} width={W} height={H} defaultProps={{map: REEL_MAP, options: {noType: true, noDrop: true}}} />
    {/* 15-second vertical reel, 1080 x 1920 (needs public/reel/reel-src.mp4 from ReelSource) */}
    <Composition id="Reel" component={Reel} durationInFrames={450} fps={FPS} width={1080} height={1920} />
    {/* 8-second seamless website hero loop */}
    <Composition id="HeroLoop" component={Film} durationInFrames={240} fps={FPS} width={W} height={H} defaultProps={{scenes: LOOP}} />
    {/* Poster frame */}
    <Still id="Poster" component={Film} width={W} height={H} defaultProps={{offset: 1745}} />
  </>
)
