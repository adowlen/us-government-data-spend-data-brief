import pathlib
from PIL import Image, ImageDraw, ImageFont
PKG = pathlib.Path(__file__).resolve().parent.parent
src = sorted((PKG / "hero_source").glob("*.webp"))[0]
im = Image.open(src).convert("RGB")
W, H = im.size
# dark gradient scrim over the top 55%
overlay = Image.new("RGB", (W, H), (18, 18, 18))
mask = Image.new("L", (W, H), 0)
md = ImageDraw.Draw(mask)
for y in range(H):
    a = int(235 * max(0, 1 - y / (H * 0.55)))
    md.line([(0, y), (W, y)], fill=a)
im = Image.composite(overlay, im, mask)
d = ImageDraw.Draw(im)


def font(sz):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    return ImageFont.load_default()


d.text((70, 55), "$98.8 billion a year", font=font(110), fill=(232, 163, 23))
d.text((70, 195), "to collect and administer America's public data", font=font(56), fill=(255, 255, 255))
d.text((70, 275), "and no national count of how much of it is ever read together", font=font(44), fill=(255, 255, 255))
d.text((70, 345), "The Data Collection Bill  |  Machine Readable", font=font(36), fill=(160, 215, 205))
d.text((70, H - 60), "Source: U.S. Census Bureau, Annual Survey of State and Local Government Finances, FY2024", font=font(28), fill=(225, 225, 225))
im.save(PKG / "hero.png")
(PKG / "hero-headline.txt").write_text("$98.8 billion a year to collect and administer public data\n")
print("hero", im.size)
