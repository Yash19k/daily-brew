# Contact sheet: python3 scripts/sheet.py out.jpg img1 img2 ... (2 columns)
import sys
from PIL import Image, ImageDraw
out, files = sys.argv[1], sys.argv[2:]
ims = [Image.open(f).convert('RGB').resize((800, 450)) for f in files]
cols = 2; rows = (len(ims) + 1) // 2
sheet = Image.new('RGB', (800 * cols, 450 * rows), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for i, (im, f) in enumerate(zip(ims, files)):
    x, y = (i % cols) * 800, (i // cols) * 450
    sheet.paste(im, (x, y)); d.text((x + 8, y + 6), f.split('/')[-1], fill=(255, 255, 0))
sheet.save(out, quality=85)
