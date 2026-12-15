"""Mastering: -14 LUFS integrated, true peak <= -1 dBTP, 48 kHz stereo.

python3 audio/master.py [in_prefix]   (default audio/out/)
Writes mix.wav plus music.wav and sfx.wav stems carrying the same master gain
and limiter envelope, so the two stems sum back to the mix.
"""
import os, sys
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy import signal
from scipy.ndimage import minimum_filter1d

SR = 48000
TARGET = -14.0
CEIL_DB = -1.25  # a little under -1 dBTP for encoder headroom

def true_peak(x):
    up = signal.resample_poly(x, 4, 1, axis=1)
    return np.abs(up).max()

def limiter_gain(x, ceil):
    up = signal.resample_poly(x, 4, 1, axis=1)
    pk = np.abs(up).max(axis=0).reshape(-1, 4).max(axis=1)[:x.shape[1]]
    req = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    la = int(.003 * SR)
    g = minimum_filter1d(req, size=2 * la + 1)
    # smooth: instant attack (already looked ahead), ~90 ms release
    rel = 1 - np.exp(-1 / (.09 * SR))
    out = np.empty_like(g)
    prev = 1.0
    for i in range(len(g)):
        v = g[i]
        prev = v if v < prev else prev + (v - prev) * rel
        out[i] = prev
    # a short symmetric smoothing so the gain never steps
    k = np.hanning(2 * la + 1); k /= k.sum()
    out = np.minimum(out, np.convolve(out, k, mode='same'))
    return out

def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), 'out')
    mix, sr = sf.read(os.path.join(d, 'mix_raw.wav'), always_2d=True)
    mus, _ = sf.read(os.path.join(d, 'music_raw.wav'), always_2d=True)
    fx, _ = sf.read(os.path.join(d, 'sfx_raw.wav'), always_2d=True)
    assert sr == SR
    meter = pyln.Meter(SR)
    lufs = meter.integrated_loudness(mix)
    gain = 10 ** ((TARGET - lufs) / 20)
    ceil = 10 ** (CEIL_DB / 20)
    x = (mix * gain).T
    g = np.ones(x.shape[1])
    for _ in range(4):
        gi = limiter_gain(x * g, ceil)
        g *= gi
        y = x * g
        # limiting lowers loudness: nudge the input gain back up and repeat
        l2 = meter.integrated_loudness(y.T)
        if abs(l2 - TARGET) < .15 and true_peak(y) <= ceil * 1.0001:
            break
        x *= 10 ** ((TARGET - l2) / 20)
        gain *= 10 ** ((TARGET - l2) / 20)
    y = x * g
    tp = 20 * np.log10(true_peak(y))
    l2 = meter.integrated_loudness(y.T)
    sf.write(os.path.join(d, 'mix.wav'), y.T.astype(np.float32), SR, subtype='PCM_24')
    for name, s in (('music', mus), ('sfx', fx)):
        sf.write(os.path.join(d, name + '.wav'), (s.T * gain * g).T.astype(np.float32), SR, subtype='PCM_24')
    print(f'input {lufs:.2f} LUFS -> {l2:.2f} LUFS, true peak {tp:.2f} dBTP, max limiting {20*np.log10(g.min()):.2f} dB')

if __name__ == '__main__':
    main()
