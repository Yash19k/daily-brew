"""Generate the two original product illustrations from one silhouette.

Run from the repo root: python -X utf8 tools/artwork.py
Writes static/classic.svg and static/hazelnut.svg. Each shows one 200 ml bottle beside its
six-pack carrier, matching the alt text in products/*.json. Only colours and the label motif differ.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = "Bahnschrift, 'Arial Narrow', sans-serif"

FLAVOURS = {
    'classic': dict(name='Classic', liquid='#4A2A16', air='#7A5A44', label='#FAF6EC', label_ink='#271910',
                    band='#96391D', cap='#96391D', glass='#FAF6EC', carrier='#C9A27A',
                    carrier_side='#A27A55', carrier_rim='#3B2416', carrier_ink='#271910',
                    # coffee bean
                    motif='<ellipse cx="50" cy="212" rx="7" ry="10" fill="#96391D"/>'
                          '<path d="M50 202.5c-4 5 4 10 0 19" fill="none" stroke="#FAF6EC" stroke-width="1.6"/>'),
    'hazelnut': dict(name='Hazelnut', liquid='#4A2A16', air='#8A6A50', label='#6E3F22', label_ink='#FAF6EC',
                     band='#D9A35F', cap='#D9A35F', glass='#271910', carrier='#6E3F22',
                     carrier_side='#55301A', carrier_rim='#2A170C', carrier_ink='#FAF6EC',
                     # hazelnut with its pale base
                     motif='<path d="M50 200c7 3 10 11 9 17-1 6-5 9-9 9s-8-3-9-9c-1-6 2-14 9-17z" fill="#D9A35F"/>'
                           '<path d="M41.5 219q8.5-4 17 0-2 7-8.5 7t-8.5-7z" fill="#F3DDB4"/>'),
}

BODY = 'M36 26H64V50C64 68 90 76 90 102V282Q90 298 74 298H26Q10 298 10 282V102C10 76 36 68 36 50Z'


def svg(f):
    bottle = f'''<symbol id="bottle" viewBox="0 0 100 300">
    <clipPath id="glass"><path d="{BODY}"/></clipPath>
    <g clip-path="url(#glass)">
      <rect width="100" height="300" fill="{f['liquid']}"/>
      <rect y="26" width="100" height="36" fill="{f['air']}"/>
      <rect y="132" width="100" height="118" fill="{f['label']}"/>
      <rect y="132" width="100" height="7" fill="{f['band']}"/>
      <rect y="243" width="100" height="7" fill="{f['band']}"/>
      <text x="50" y="160" text-anchor="middle" font-family="{FONT}" font-size="9" letter-spacing=".6" fill="{f['label_ink']}">Daily Brew</text>
      <text x="50" y="190" text-anchor="middle" font-family="{FONT}" font-size="{19 if len(f['name']) < 8 else 15}" font-weight="700" font-stretch="condensed" fill="{f['label_ink']}">{f['name']}</text>
      {f['motif']}
      <text x="50" y="239" text-anchor="middle" font-family="{FONT}" font-size="8.5" fill="{f['label_ink']}">200 ml</text>
      <rect x="15" y="98" width="6" height="182" rx="3" fill="#fff" opacity=".22"/>
      <rect x="76" y="90" width="14" height="210" fill="#000" opacity=".16"/>
    </g>
    <path d="{BODY}" fill="none" stroke="{f['glass']}" stroke-opacity=".35" stroke-width="1.2"/>
    <rect x="33" y="3" width="34" height="25" rx="3.5" fill="{f['cap']}"/>
    <path d="M39 7v17M44 7v17M49 7v17M54 7v17M59 7v17" stroke="#000" stroke-opacity=".18" stroke-width="1.4"/>
  </symbol>'''
    back = ''.join(f'<use href="#bottle" x="{x}" y="304" width="62" height="186"/>' for x in (252, 314, 376))
    front = ''.join(f'<use href="#bottle" x="{x}" y="322" width="62" height="186"/>' for x in (280, 342, 404))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 600" role="img" aria-label="Daily Brew {f['name']} 200 ml bottle beside its six-pack">
  <defs>
  {bottle}
  <filter id="dim"><feColorMatrix type="matrix" values=".72 0 0 0 0 0 .72 0 0 0 0 0 .72 0 0 0 0 0 1 0"/></filter>
  </defs>
  <ellipse cx="360" cy="520" rx="122" ry="10" fill="#000" opacity=".22"/>
  <ellipse cx="130" cy="588" rx="96" ry="10" fill="#000" opacity=".28"/>
  <g filter="url(#dim)">{back}</g>
  <path d="M244 398H446L472 412H270Z" fill="{f['carrier_rim']}"/>
  {front}
  <path d="M244 398L270 412V522L244 508Z" fill="{f['carrier_side']}"/>
  <rect x="270" y="412" width="202" height="110" fill="{f['carrier']}"/>
  <rect x="270" y="412" width="202" height="5" fill="#000" opacity=".12"/>
  <text x="371" y="456" text-anchor="middle" font-family="{FONT}" font-size="26" font-weight="700" font-stretch="condensed" fill="{f['carrier_ink']}">Daily Brew</text>
  <text x="371" y="481" text-anchor="middle" font-family="{FONT}" font-size="15" fill="{f['carrier_ink']}">{f['name']} Cold Brew</text>
  <text x="371" y="503" text-anchor="middle" font-family="{FONT}" font-size="13" fill="{f['carrier_ink']}" opacity=".8">6 × 200 ml</text>
  <use href="#bottle" x="40" y="48" width="180" height="540"/>
</svg>
'''


if __name__ == '__main__':
    for slug, flavour in FLAVOURS.items():
        (ROOT / 'static' / f'{slug}.svg').write_text(svg(flavour), encoding='utf-8', newline='\n')
        print(f'wrote static/{slug}.svg')
