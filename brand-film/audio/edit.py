"""Cut-down audio: splice the mastered mix on beat-aligned boundaries.

python3 audio/edit.py out.wav "0:3.5,20:32,34:38,46:50,53.5:60" [--fade-out 0.6] [--master]
Segments are source seconds; joins use 25 ms equal-power crossfades, which on
beat boundaries keep the groove intact. --master brings the cut back to -14 LUFS
with a -2.5 dBTP ceiling, which leaves room for the AAC encoder's overshoot so the
delivered file stays at or under -1 dBTP.
"""
import os, sys
import numpy as np
import soundfile as sf
import pyloudnorm as pyln

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from master import limiter_gain, true_peak  # noqa: E402

TARGET, CEIL_DB = -14.0, -2.5

def remaster(y, sr):
    meter = pyln.Meter(sr)
    ceil = 10 ** (CEIL_DB / 20)
    x = y.T
    g = 10 ** ((TARGET - meter.integrated_loudness(y)) / 20)
    for _ in range(6):
        z = x * g
        z = z * limiter_gain(z, ceil)
        l = meter.integrated_loudness(z.T)
        if abs(l - TARGET) < .1 and true_peak(z) <= ceil * 1.0001:
            break
        g *= 10 ** ((TARGET - l) / 20)
    return z.T

def main():
    out, spec = sys.argv[1], sys.argv[2]
    fade_out = float(sys.argv[sys.argv.index('--fade-out') + 1]) if '--fade-out' in sys.argv else 0.0
    src = sys.argv[sys.argv.index('--src') + 1] if '--src' in sys.argv else 'audio/out/mix.wav'
    x, sr = sf.read(src, always_2d=True)
    xf = int(.025 * sr)
    y = None
    for item in spec.split(','):
        a_, b_ = (float(v) for v in item.split(':'))
        i0, i1 = int(round(a_ * sr)), int(round(b_ * sr))
        seg = x[i0:i1].copy()
        if y is None:
            y = seg
            continue
        # equal-power crossfade: the outgoing tail overlaps a 25 ms pre-roll of
        # the incoming segment, so the total length stays sample-exact
        t = np.linspace(0, np.pi / 2, xf)[:, None]
        pre = x[max(0, i0 - xf):i0]
        if len(pre) < xf:
            pre = np.concatenate([np.zeros((xf - len(pre), 2)), pre])
        y[-xf:] = y[-xf:] * np.cos(t) + pre * np.sin(t)
        y = np.concatenate([y, seg])
    if fade_out:
        n = int(fade_out * sr)
        y[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.5
    if '--master' in sys.argv:
        y = remaster(y, sr)
    sf.write(out, y.astype(np.float32), sr, subtype='PCM_24')
    print(out, f'{len(y) / sr:.3f} s')

if __name__ == '__main__':
    main()
