// Master timeline. One source of truth for picture and sound:
// scripts/export-timeline.mjs writes this to audio/timeline.json for the audio engine.
// 30 fps, 120 BPM: one beat = 15 frames, one bar = 60 frames.
export const FPS = 30
export const W = 1920
export const H = 1080
export const TOTAL = 1800

// [id, from, to) in frames. Neighbouring scenes overlap during their transition.
export const SCENES = [
  { id: 's01', name: 'The drop', from: 0, to: 124 },
  { id: 's02', name: 'The coffee universe', from: 110, to: 276 },
  { id: 's03', name: 'The impossible brewing machine', from: 262, to: 456 },
  { id: 's04', name: 'Slow brewed', from: 440, to: 606 },
  { id: 's05', name: 'The bottle reveal', from: 596, to: 780 },
  { id: 's06', name: 'Two flavours', from: 780, to: 996 },
  { id: 's07', name: 'The perfect pour', from: 984, to: 1172 },
  { id: 's08', name: 'The impossible six-pack', from: 1166, to: 1324 },
  { id: 's09', name: 'From product to website', from: 1320, to: 1662 },
  { id: 's10', name: 'The final brand moment', from: 1646, to: 1800 },
]

// Key sync points (frames). Audio events are placed on these.
export const SYNC = {
  dropAppear: 10,
  dropPush: 24,
  dropFall: 50,
  impact: 70,
  goodMorning: 98,
  universe: 120,
  itStarts: 150,
  withABean: 180,
  crack: 255,
  machine: 270,
  beanTrigger: 300,
  chain: [300, 315, 330, 345, 360, 375, 390, 405],
  goodThings: 330,
  takeTime: 390,
  waterUp: 360,
  water: 450,
  slow: 480,
  brewed: 540,
  silence: 585,
  beansEmerge: 600,
  burst: 660,
  macro: [675, 690, 705],
  land: 735,
  dailyBrew: 742,
  portal: 795,
  classicWord: 840,
  hazelnutWord: 870,
  mood: 915,
  iceTransition: 990,
  iceDrops: [1000, 1008, 1016, 1024, 1032],
  capTwist: 1050,
  pourStart: 1065,
  pourEnd: 1125,
  enjoy: 1140,
  sixFirst: 1170,
  sixBottles: [1185, 1200, 1215, 1230, 1245, 1260],
  sixLock: 1290,
  labelDive: 1320,
  siteLive: 1410,
  drag: 1410,
  hazelnutClick: 1470,
  scrollPack: 1530,
  qty: [1560, 1575],
  ingredients: 1590,
  serve: 1620,
  typeExpand: 1650,
  final: 1680,
  sonicLogo: [1710, 1716, 1722],
  cta: 1725,
  finalDrop: 1770,
}
