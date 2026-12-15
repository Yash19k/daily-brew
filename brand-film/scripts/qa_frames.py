"""Find single-frame glitches: a frame that differs sharply from both
neighbours while the neighbours agree with each other.
python3 scripts/qa_frames.py renders/chunks/Film-*.mp4  -> prints global frame numbers"""
import sys, subprocess, numpy as np
offsets = [0, 124, 276, 456, 606, 780, 996, 1172, 1324, 1662]
frames = []
for path in sorted(sys.argv[1:]):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', 'scale=192:108,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 108, 192).astype(np.float32)
    frames.append(a)
allf = np.concatenate(frames)
bad = []
for i in range(1, len(allf) - 1):
    p, c, n = allf[i - 1], allf[i], allf[i + 1]
    dp, dn, pn = np.abs(c - p).mean(), np.abs(c - n).mean(), np.abs(p - n).mean()
    if dp > 6 and dn > 6 and pn < .55 * min(dp, dn):
        bad.append((i, round(float(dp), 1), round(float(dn), 1), round(float(pn), 1)))
print(len(allf), 'frames'); print('suspect:', bad)
