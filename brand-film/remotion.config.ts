import {Config} from '@remotion/cli/config'
Config.setBrowserExecutable('/usr/bin/google-chrome')
Config.setChromiumOpenGlRenderer('swiftshader')
Config.setVideoImageFormat('jpeg')
Config.setJpegQuality(92)
// The storefront modules in src/brand are byte-for-byte copies of the site's
// Vite sources, which import siblings without file extensions.
Config.overrideWebpackConfig((c) => ({
  ...c,
  module: {...c.module, rules: [...(c.module?.rules ?? []), {test: /\.m?js$/, resolve: {fullySpecified: false}}]},
}))
