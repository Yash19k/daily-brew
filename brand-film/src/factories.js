// Scene registry: id -> factory(engine)
import { s01 } from './scenes/s01.js'
import { s02 } from './scenes/s02.js'
import { s03 } from './scenes/s03.js'
import { s04 } from './scenes/s04.js'
import { s05 } from './scenes/s05.js'
import { s06 } from './scenes/s06.js'
import { s07 } from './scenes/s07.js'
import { s08 } from './scenes/s08.js'
import { s09 } from './scenes/s09.js'
import { s10 } from './scenes/s10.js'
import { loop } from './scenes/loop.js'
export const FACTORIES = { s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, loop }
