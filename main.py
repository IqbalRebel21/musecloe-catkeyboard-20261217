#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One-frame gag, drawn programmatically with Pillow at 2x and downscaled:
a huge orange tabby sits ON the keyboard, one paw still planted on the
glowing red ENTER key, the other paw raised in a "who, me?" denial,
eyes darting sideways under a crooked halo, while the monitor behind
it glows with gibberish already stamped SENT to 47 people.
Writes /output/entry.png (1024x1024, well under 1 MiB).
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 2                      # supersample factor
W = H = 1024

# palette -------------------------------------------------------------
INK      = (38, 28, 24)
ORANGE   = (244, 141, 52)
ORANGE_D = (214, 104, 32)
ORANGE_L = (255, 178, 102)
CREAM    = (255, 240, 214)
PINK     = (244, 130, 150)
PINK_D   = (222, 92, 118)
RED      = (226, 48, 48)
GOLD     = (255, 205, 64)
SCREEN   = (196, 240, 238)
SCREEN_D = (140, 214, 218)
NAVY     = (24, 34, 64)
SLATE    = (52, 60, 84)
SLATE_D  = (34, 40, 60)
KEY      = (232, 236, 246)
KEY_D    = (196, 204, 224)


def font(size, bold=True, mono=False):
    names = []
    if mono:
        names += ["DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"]
    names += ["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
              "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"]
    for base in ("/usr/share/fonts/truetype/dejavu/",
                 "/usr/share/fonts/truetype/liberation/", "/usr/share/fonts/"):
        for n in names:
            p = base + n
            if os.path.exists(p):
                return ImageFont.truetype(p, size * SS)
    try:
        return ImageFont.load_default(size=size * SS)
    except TypeError:
        return ImageFont.load_default()


class Canvas:
    """Draw in 1024-space; everything is scaled by SS underneath."""

    def __init__(self):
        self.img = Image.new("RGB", (W * SS, H * SS), (16, 20, 42))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    @staticmethod
    def _s(box):
        return [v * SS for v in box]

    def ellipse(self, box, **kw):
        if "width" in kw:
            kw["width"] = max(1, kw["width"] * SS)
        self.d.ellipse(self._s(box), **kw)

    def rect(self, box, **kw):
        if "width" in kw:
            kw["width"] = max(1, kw["width"] * SS)
        self.d.rectangle(self._s(box), **kw)

    def rrect(self, box, radius, **kw):
        if "width" in kw:
            kw["width"] = max(1, kw["width"] * SS)
        self.d.rounded_rectangle(self._s(box), radius=radius * SS, **kw)

    def poly(self, pts, **kw):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], **kw)

    def line(self, pts, fill, width=4):
        self.d.line([(x * SS, y * SS) for x, y in pts],
                    fill=fill, width=max(1, width * SS), joint="curve")

    def arc(self, box, start, end, fill, width=5):
        self.d.arc(self._s(box), start, end, fill=fill,
                   width=max(1, width * SS))

    def text(self, xy, s, fnt, fill, anchor="la", stroke=0, stroke_fill=None):
        self.d.text((xy[0] * SS, xy[1] * SS), s, font=fnt, fill=fill,
                    anchor=anchor, stroke_width=stroke * SS,
                    stroke_fill=stroke_fill)

    def text_w(self, s, fnt):
        return self.d.textlength(s, font=fnt) / SS


def gradient_bg(c):
    top, bot = (30, 38, 78), (10, 13, 32)
    for y in range(H):
        t = y / H
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        c.rect([0, y, W, y + 1], fill=col)
    # soft spotlight behind the cat
    glow = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([(512 - 470) * SS, (470 - 470) * SS,
                (512 + 470) * SS, (470 + 470) * SS], fill=(120, 170, 255, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(90 * SS))
    c.img.paste(Image.alpha_composite(c.img.convert("RGBA"), glow).convert("RGB"),
                (0, 0))
    c.d = ImageDraw.Draw(c.img, "RGBA")


def monitor(c):
    # stand + frame
    c.poly([(462, 500), (562, 500), (592, 566), (432, 566)], fill=SLATE_D)
    c.rrect([392, 556, 632, 586], 14, fill=SLATE_D)
    c.rrect([64, 46, 960, 506], 30, fill=(16, 20, 34), outline=(70, 84, 120), width=4)
    # screen
    for i in range(46):
        t = i / 45
        col = tuple(int(SCREEN[j] + (SCREEN_D[j] - SCREEN[j]) * t) for j in range(3))
        y0 = 74 + i * 8.7
        c.rect([92, y0, 932, y0 + 9], fill=col)
    c.rrect([92, 74, 932, 474], 16, outline=(16, 20, 34), width=3)
    # window bar
    c.rrect([92, 74, 932, 122], 16, fill=(255, 255, 255, 235))
    c.rect([92, 104, 932, 122], fill=(255, 255, 255, 235))
    for i, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        c.ellipse([116 + i * 42, 86, 142 + i * 42, 112], fill=col)
    c.text((512, 99), "important-work-email.txt", font(25), (90, 100, 125),
           anchor="mm")
    # the gibberish it just typed -- huge, readable at thumbnail size
    lines = ["asdfghjkl;;",
             "qwertyuiop]",
             "zxcvbnm,,,"]
    for i, s in enumerate(lines):
        c.text((258, 138 + i * 68), s, font(56, mono=True), NAVY)
    # blinking cursor block after last line
    cw = c.text_w(lines[2], font(56, mono=True))
    c.rect([258 + cw + 8, 278, 258 + cw + 40, 326], fill=NAVY)
    # sticky note on the corner: DO NOT TOUCH!
    note = Image.new("RGBA", (230 * SS, 210 * SS), (0, 0, 0, 0))
    nd = ImageDraw.Draw(note)
    nd.rounded_rectangle([6 * SS, 6 * SS, 224 * SS, 204 * SS], 10 * SS,
                         fill=(255, 224, 92, 255), outline=(214, 178, 40, 255),
                         width=3 * SS)
    nd.rectangle([6 * SS, 6 * SS, 224 * SS, 40 * SS], fill=(255, 205, 60, 255))
    f1, f2 = font(37), font(30)
    for j, (s, f) in enumerate([("DO NOT", f1), ("TOUCH!!", f1)]):
        w = nd.textlength(s, font=f)
        nd.text(((230 * SS - w) / 2, (58 + j * 46) * SS), s, font=f, fill=(120, 84, 10, 255))
    # little paw print under the warning
    for dx, dy, r in [(0, 14, 17), (-30, -8, 10), (-10, -18, 10),
                      (12, -18, 10), (32, -8, 10)]:
        nd.ellipse([(115 + dx - r) * SS, (168 + dy - r) * SS,
                    (115 + dx + r) * SS, (168 + dy + r) * SS],
                   fill=(190, 130, 40, 200))
    note = note.rotate(9, resample=Image.BICUBIC, expand=True)
    c.img.paste(note, (int(28 * SS), int(30 * SS)), note)
    c.d = ImageDraw.Draw(c.img, "RGBA")


def sent_stamp(c):
    """Red rubber stamp, rotated, over the gibberish: the crime is done."""
    st = Image.new("RGBA", (330 * SS, 176 * SS), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([10 * SS, 10 * SS, 320 * SS, 166 * SS], 18 * SS,
                         outline=RED + (255,), width=9 * SS)
    sd.rounded_rectangle([27 * SS, 27 * SS, 303 * SS, 149 * SS], 12 * SS,
                         outline=RED + (200,), width=3 * SS)
    f1, f2 = font(70), font(37)
    for s, f, y in [("SENT!", f1, 36), ("to 47 people", f2, 112)]:
        w = sd.textlength(s, font=f)
        sd.text(((330 * SS - w) / 2, y * SS), s, font=f, fill=RED + (255,))
    st = st.rotate(-12, resample=Image.BICUBIC, expand=True)
    c.img.paste(st, (int(606 * SS), int(112 * SS)), st)
    c.d = ImageDraw.Draw(c.img, "RGBA")


def desk_and_keyboard(c):
    # desk
    c.rect([0, 756, W, H], fill=(122, 78, 48))
    c.rect([0, 756, W, 782], fill=(150, 100, 62))
    for x in range(60, W, 150):
        c.line([(x, 820), (x - 40, 1024)], (104, 64, 38), 4)
    # keyboard base, slight perspective -- tall enough to read as a keyboard
    c.poly([(92, 738), (932, 738), (994, 1008), (30, 1008)], fill=SLATE_D)
    c.poly([(92, 738), (932, 738), (944, 770), (80, 770)], fill=SLATE)
    # key rows: y, height, left x, right x, count
    rows = [(778, 42, 116, 908, 13),
            (828, 46, 102, 922, 13),
            (882, 50, 86, 716, 10)]
    labels = ["1234567890-=", "QWERTYUIOP[]\\", "ASDFGHJKL;"]
    for (y, h, x0, x1, n), lab in zip(rows, labels):
        kw = (x1 - x0) / n
        for i in range(n):
            kx = x0 + i * kw
            c.rrect([kx + 4, y, kx + kw - 4, y + h], 9, fill=KEY,
                    outline=KEY_D, width=2)
            if i < len(lab):
                c.text((kx + kw / 2, y + h / 2 + 1), lab[i], font(24),
                       (90, 100, 130), anchor="mm")
    # bottom row: modifiers + long spacebar
    y, h = 944, 48
    for x0, x1, lab in [(68, 172, "CTRL"), (184, 268, "ALT"),
                        (280, 706, ""), (718, 806, "ALT"), (818, 956, "CTRL")]:
        c.rrect([x0, y, x1, y + h], 9, fill=KEY, outline=KEY_D, width=2)
        if lab:
            c.text(((x0 + x1) / 2, y + h / 2), lab, font(22), (90, 100, 130),
                   anchor="mm")
    # the ENTER key, right of the home row: big, red, glowing.
    # The paw will squash its left half; the label stays readable right.
    glow = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle([728 * SS, 878 * SS, 952 * SS, 936 * SS], 14 * SS,
                         fill=(255, 60, 50, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(16 * SS))
    c.img.paste(Image.alpha_composite(c.img.convert("RGBA"), glow).convert("RGB"),
                (0, 0))
    c.d = ImageDraw.Draw(c.img, "RGBA")
    c.rrect([728, 878, 952, 934], 14, fill=RED, outline=(160, 24, 24), width=4)
    c.text((894, 906), "ENTER", font(29), (255, 255, 255), anchor="mm")


def tail(c):
    """Striped tail curling in from the left, tip resting on the keys."""
    pts = []
    for i in range(41):
        t = i / 40
        x = 310 - 215 * math.sin(t * math.pi * 0.72)
        y = 806 + 104 * t - 30 * math.sin(t * math.pi)
        pts.append((x, y))
    c.line(pts, ORANGE_D, 46)
    c.line(pts, ORANGE, 36)
    for t in (0.18, 0.38, 0.58, 0.78):
        i = int(t * 40)
        x, y = pts[i]
        c.line([(x - 14, y - 16), (x + 14, y + 16)], ORANGE_D, 13)
    x, y = pts[-1]
    c.ellipse([x - 24, y - 24, x + 24, y + 24], fill=CREAM, outline=ORANGE_D, width=3)


def cat_body(c):
    # sitting body, planted in the middle of the keyboard
    c.ellipse([300, 596, 724, 922], fill=ORANGE, outline=INK, width=7)
    # side stripes
    for sx, flip in [(344, 1), (680, -1)]:
        for j in range(3):
            y = 676 + j * 58
            c.line([(sx, y), (sx + flip * 54, y + 18)], ORANGE_D, 15)
    # cream belly
    c.ellipse([404, 656, 620, 908], fill=CREAM)
    # haunches / feet splayed on the keys
    for cx in (336, 636):
        c.ellipse([cx - 84, 838, cx + 84, 942], fill=ORANGE, outline=INK, width=6)
        for dx in (-36, 0, 36):
            c.line([(cx + dx, 880), (cx + dx, 920)], ORANGE_D, 7)


def raised_paw(c):
    """Left arm raised, pink beans to the viewer: 'who, me? not me!'"""
    c.line([(356, 712), (216, 652)], ORANGE, 84)
    c.line([(330, 756), (222, 706)], INK, 6)
    # paw pad facing viewer, clear of the cheek and whiskers
    c.ellipse([118, 556, 258, 706], fill=ORANGE, outline=INK, width=7)
    c.ellipse([154, 626, 222, 686], fill=PINK)
    for dx, dy in [(-46, -36), (-16, -54), (16, -54), (46, -36)]:
        c.ellipse([188 + dx - 15, 626 + dy - 19, 188 + dx + 15, 626 + dy + 19],
                  fill=PINK)
    # denial motion arcs
    for r in (108, 144):
        c.arc([188 - r, 631 - r, 188 + r, 631 + r], 145, 232, (255, 255, 255), 8)


def enter_paw(c):
    """Right arm reaching down, paw still planted on the ENTER key."""
    c.line([(664, 700), (772, 868)], ORANGE, 86)
    c.line([(636, 682), (736, 846)], INK, 6)
    c.line([(700, 726), (802, 878)], INK, 6)
    # paw squashing the left half of ENTER, label readable on the right
    c.ellipse([688, 848, 834, 940], fill=ORANGE, outline=INK, width=7)
    for dx in (-42, 0, 42):
        c.line([(761 + dx, 868), (761 + dx, 910)], ORANGE_D, 8)
    for dx in (-42, 0, 42):
        c.ellipse([761 + dx - 16, 900, 761 + dx + 16, 930], fill=PINK_D)
    # impact ticks: the key is DOWN
    for ang in (-64, -34, 28):
        a = math.radians(ang)
        x0, y0 = 796 + 128 * math.cos(a), 900 + 72 * math.sin(a)
        x1, y1 = 796 + 164 * math.cos(a), 900 + 96 * math.sin(a)
        c.line([(x0, y0), (x1, y1)], GOLD, 9)


def cat_head(c):
    cx, cy = 512, 528
    # ears, tips below the gibberish so the screen stays readable
    c.poly([(330, 428), (288, 300), (458, 356)], fill=ORANGE, outline=INK)
    c.poly([(694, 428), (736, 300), (566, 356)], fill=ORANGE, outline=INK)
    c.poly([(344, 402), (320, 334), (426, 370)], fill=PINK)
    c.poly([(680, 402), (704, 334), (598, 370)], fill=PINK)
    for pts in ([(330, 428), (288, 300), (458, 356)],
                [(694, 428), (736, 300), (566, 356)]):
        c.line(pts + [pts[0]], INK, 7)
    # head
    c.ellipse([cx - 258, cy - 218, cx + 258, cy + 218], fill=ORANGE,
              outline=INK, width=8)
    # forehead stripes
    for dx, ln in [(-92, 60), (-34, 78), (34, 78), (92, 60)]:
        c.line([(cx + dx, cy - 206), (cx + dx, cy - 206 + ln)], ORANGE_D, 17)
    # cheek stripes
    for sx, flip in [(cx - 248, 1), (cx + 248, -1)]:
        for j in range(2):
            y = cy + 30 + j * 58
            c.line([(sx, y), (sx + flip * 72, y + 16)], ORANGE_D, 14)
    # cream muzzle
    c.ellipse([cx - 150, cy + 52, cx + 150, cy + 222], fill=CREAM)
    # blush
    for bx in (cx - 196, cx + 196):
        c.ellipse([bx - 46, cy + 78, bx + 46, cy + 128], fill=(255, 150, 130, 170))
    # huge innocent eyes, pupils darting far away from the crime
    for ex in (cx - 118, cx + 118):
        c.ellipse([ex - 66, cy - 96, ex + 66, cy + 62], fill=(255, 255, 255),
                  outline=INK, width=7)
        px, py = ex - 34, cy - 46          # looking up-left, anywhere but here
        c.ellipse([px - 27, py - 40, px + 27, py + 40], fill=(30, 26, 30))
        c.ellipse([px - 20, py - 34, px + 2, py - 12], fill=(255, 255, 255))
        c.ellipse([px + 6, py + 8, px + 20, py + 22], fill=(255, 255, 255))
    # raised brows: the picture of innocence
    for ex in (cx - 118, cx + 118):
        c.arc([ex - 70, cy - 156, ex + 70, cy - 76], 200, 340, INK, 12)
    # nose + tiny 'o' mouth of denial
    c.poly([(cx - 30, cy + 96), (cx + 30, cy + 96), (cx, cy + 128)],
           fill=PINK_D, outline=INK)
    c.ellipse([cx - 21, cy + 146, cx + 21, cy + 196], fill=(120, 52, 52),
              outline=INK, width=5)
    c.ellipse([cx - 12, cy + 172, cx + 12, cy + 194], fill=PINK)
    # whiskers
    for sx, flip in [(cx - 128, -1), (cx + 128, 1)]:
        for j, dy in enumerate((-16, 12, 40)):
            c.line([(sx, cy + 108 + dy),
                    (sx + flip * 104, cy + 84 + dy + j * 16)], (255, 255, 255), 6)
    # one guilty sweat drop
    c.poly([(cx + 258, cy - 150), (cx + 226, cy - 84), (cx + 290, cy - 84)],
           fill=(110, 200, 255), outline=(60, 140, 220))
    c.ellipse([cx + 224, cy - 104, cx + 292, cy - 40], fill=(110, 200, 255),
              outline=(60, 140, 220), width=4)
    c.ellipse([cx + 240, cy - 92, cx + 258, cy - 62], fill=(220, 245, 255))


def halo(c):
    """Crooked halo slipping off one ear -- innocence, poorly worn."""
    ring = Image.new("RGBA", (380 * SS, 150 * SS), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([16 * SS, 34 * SS, 364 * SS, 116 * SS], outline=GOLD + (255,),
               width=20 * SS)
    rd.ellipse([16 * SS, 34 * SS, 364 * SS, 116 * SS],
               outline=(255, 240, 170, 255), width=7 * SS)
    ring = ring.rotate(14, resample=Image.BICUBIC, expand=True)
    glow = ring.filter(ImageFilter.GaussianBlur(10 * SS))
    c.img.paste(glow, (int(316 * SS), int(246 * SS)), glow)
    c.img.paste(ring, (int(316 * SS), int(246 * SS)), ring)
    c.d = ImageDraw.Draw(c.img, "RGBA")
    # sparkles
    for x, y, r in [(724, 330, 12)]:
        c.poly([(x, y - r), (x + r // 3, y - r // 3), (x + r, y),
                (x + r // 3, y + r // 3), (x, y + r), (x - r // 3, y + r // 3),
                (x - r, y), (x - r // 3, y - r // 3)], fill=(255, 240, 170))


def main():
    c = Canvas()
    gradient_bg(c)
    monitor(c)
    sent_stamp(c)
    desk_and_keyboard(c)
    tail(c)
    cat_body(c)
    enter_paw(c)
    cat_head(c)
    raised_paw(c)
    halo(c)
    img = c.img.resize((W, H), Image.LANCZOS)
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out, "PNG", optimize=True)
    print(out, img.size, os.path.getsize(out))


if __name__ == "__main__":
    main()
