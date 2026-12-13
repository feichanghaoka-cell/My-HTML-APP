"""Generate logo and display UI textures (original artwork, vector-drawn with PIL)."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
F = "/usr/share/fonts/opentype/inter/"
# --- round display UI ---
S = 1024
im = Image.new("RGB", (S, S), (0, 0, 0)); d = ImageDraw.Draw(im)
c = S / 2
def arc(r, a0, a1, col, w):
    d.arc((c - r, c - r, c + r, c + r), a0, a1, fill=col, width=w)
arc(430, 135, 405, (38, 40, 44), 22)
arc(430, 135, 135 + 270 * 0.62, (255, 176, 84), 22)
for i in range(0, 13):
    a = math.radians(135 + i * 22.5)
    r0, r1 = 372, 392 if i % 2 else 352
    d.line((c + r0 * math.cos(a), c + r0 * math.sin(a), c + 392 * math.cos(a), c + 392 * math.sin(a)), fill=(120, 124, 130), width=5)
d.text((c, c - 30), "9.0", font=ImageFont.truetype(F + "InterDisplay-Medium.otf", 250), fill=(245, 245, 245), anchor="mm")
d.text((c, c + 130), "bar", font=ImageFont.truetype(F + "Inter-Regular.otf", 70), fill=(150, 154, 160), anchor="mm")
d.text((c - 150, c + 285), "93°C", font=ImageFont.truetype(F + "Inter-Medium.otf", 58), fill=(255, 176, 84), anchor="mm")
d.text((c + 150, c + 285), "36.0 g", font=ImageFont.truetype(F + "Inter-Medium.otf", 58), fill=(200, 204, 210), anchor="mm")
im = im.filter(ImageFilter.GaussianBlur(0.8))
im.save(os.path.join(out, "screen.png"))
print("textures ok")
