"""Puts the title on the rendered cover and writes every size, with and without text.
python3 media/cover/title.py RENDER.png OUT_DIR [FONT_DIR]   (FONT_DIR holds Inter-Bold.otf and Inter-SemiBold.otf)
Writes cover_4k.png / cover_4k_notext.png (3840x2160), cover.png / cover_notext.png (1920x1080),
cover_1280x720.jpg / cover_1280x720_notext.jpg."""
import sys, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
FONTS = pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else '/usr/share/fonts/opentype/inter')
TITLE, TAG = 'Mochi', 'one desk robot, endless skins'
CREAM, ORANGE = (255, 248, 238), (255, 190, 120)

base = Image.open(SRC).convert('RGB').resize((3840, 2160), Image.LANCZOS)
W, H = base.size
big = ImageFont.truetype(str(FONTS / 'Inter-Bold.otf'), 300)
small = ImageFont.truetype(str(FONTS / 'Inter-SemiBold.otf'), 100)

text = Image.new('RGBA', base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(text)
d.text((W / 2, 400), TITLE, font=big, fill=CREAM + (255,), anchor='mm')
d.text((W / 2, 640), TAG, font=small, fill=ORANGE + (255,), anchor='mm')
shadow = Image.new('RGBA', base.size, (0, 0, 0, 0))
shadow.putalpha(text.getchannel('A').point(lambda a: a * 0.55).filter(ImageFilter.GaussianBlur(18)))
shadow = shadow.transform(base.size, Image.AFFINE, (1, 0, 0, 0, 1, -10))
titled = Image.alpha_composite(Image.alpha_composite(base.convert('RGBA'), shadow), text).convert('RGB')

OUT.mkdir(parents=True, exist_ok=True)
for img, suffix in ((titled, ''), (base, '_notext')):
    img.save(OUT / f'cover_4k{suffix}.png', optimize=True)
    img.resize((1920, 1080), Image.LANCZOS).save(OUT / f'cover{suffix}.png', optimize=True)
    img.resize((1280, 720), Image.LANCZOS).save(OUT / f'cover_1280x720{suffix}.jpg', quality=92)
print('written to', OUT)
