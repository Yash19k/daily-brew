// Writes the picture timeline for the audio engine: node scripts/export-timeline.mjs
import fs from 'node:fs'
import {SCENES, SYNC, FPS, TOTAL} from '../src/timeline.js'
fs.writeFileSync('audio/timeline.json', JSON.stringify({FPS, TOTAL, SCENES, SYNC}, null, 1))
console.log('audio/timeline.json')
