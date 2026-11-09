"""Generate dark automotive gauge assets (PNG, transparent) for a LabVIEW front panel.

Angles are measured clockwise from 12 o'clock.
Round gauges: 0 at -135 deg, max at +135 deg (270 deg sweep).
Half gauges (fuel/temp): min at -50 deg, max at +50 deg.
"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"
os.makedirs(OUT, exist_ok=True)
S = 3  # supersampling
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, px):
    return ImageFont.truetype(path, int(px * S))


def pt(cx, cy, r, a):
    a = math.radians(a)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def radial(size, c_in, c_out, center=None, radius=None):
    w, h = size
    cx, cy = center or (w / 2, h / 2)
    radius = radius or min(w, h) / 2
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = min(1.0, math.hypot(x - cx, y - cy) / radius)
            px[x, y] = tuple(int(c_in[i] + (c_out[i] - c_in[i]) * t) for i in range(3))
    return img


def vgrad(size, top, bottom):
    w, h = size
    g = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / (h - 1)
        g.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return g.resize(size)


def circle_mask(size, r_out, r_in=0, center=None):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    cx, cy = center or (size[0] / 2, size[1] / 2)
    d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=255)
    if r_in:
        d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=0)
    return m


def chrome_ring(img, r_out, r_in, center=None):
    size = img.size
    # outer bevel: light top -> dark bottom; inner bevel reversed for depth
    mid = (r_out + r_in) / 2
    img.paste(vgrad(size, (245, 245, 248), (70, 72, 76)), (0, 0), circle_mask(size, r_out, mid, center))
    img.paste(vgrad(size, (60, 62, 66), (230, 232, 236)), (0, 0), circle_mask(size, mid, r_in, center))
    d = ImageDraw.Draw(img)
    cx, cy = center or (size[0] / 2, size[1] / 2)
    for r, c in ((r_out, (25, 25, 28)), (r_in, (15, 15, 18))):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=2 * S)


def ticks(d, cx, cy, r, a0, a1, vmin, vmax, major, minor, red_from=None,
          label_fmt=str, label_r=None, fsize=26, major_len=34, minor_len=16):
    f = font(BOLD, fsize)
    n_minor = round((vmax - vmin) / minor)
    for i in range(n_minor + 1):
        v = vmin + i * minor
        a = a0 + (a1 - a0) * (v - vmin) / (vmax - vmin)
        is_major = abs((v - vmin) / major - round((v - vmin) / major)) < 1e-6
        ln = (major_len if is_major else minor_len) * S
        w = (6 if is_major else 3) * S
        col = (255, 255, 255)
        if red_from is not None and v >= red_from:
            col = (235, 40, 30)
        d.line([pt(cx, cy, r, a), pt(cx, cy, r - ln, a)], fill=col, width=w)
        if is_major:
            lx, ly = pt(cx, cy, label_r * S, a)
            d.text((lx, ly), label_fmt(v), font=f, fill=col, anchor="mm")


def red_band(d, cx, cy, r, width, a0, a1):
    # PIL arcs: 0 deg = 3 o'clock, clockwise. convert from 12-o'clock-clockwise
    d.arc([cx - r, cy - r, cx + r, cy + r], a0 - 90, a1 - 90, fill=(200, 25, 20), width=width)


def round_gauge(name, vmin, vmax, major, minor, unit_text, red_from=None, label_fmt=str, size=520):
    W = size * S
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    c = W / 2
    R = W / 2 - 4 * S
    chrome_ring(img, R, R * 0.88)
    face = radial((W, W), (38, 38, 42), (6, 6, 8), radius=R * 0.88).convert("RGBA")
    img.paste(face, (0, 0), circle_mask((W, W), R * 0.88))
    d = ImageDraw.Draw(img)
    rt = R * 0.84
    if red_from is not None:
        a_red = -135 + 270 * (red_from - vmin) / (vmax - vmin)
        red_band(d, c, c, rt + 2 * S, 12 * S, a_red, 135)
    ticks(d, c, c, rt, -135, 135, vmin, vmax, major, minor, red_from, label_fmt,
          label_r=(rt / S) - 60, fsize=size * 0.040)
    d.text((c, c + R * 0.30), unit_text, font=font(REG, size * 0.03), fill=(220, 220, 220), anchor="mm")
    img = img.resize((size, size), Image.LANCZOS)
    img.save(f"{OUT}/{name}.png")
    return img


def half_gauge(name, left, right, icon, cold_hot=False, w=300, h=200):
    W, H = w * S, h * S
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cx, cy = W / 2, H * 0.80
    R = H * 0.74
    # D-shaped chrome housing: wide pie, clipped flat at the bottom
    m_out = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m_out).pieslice([cx - R, cy - R, cx + R, cy + R], -90 - 62, -90 + 62, fill=255)
    m_out = m_out.filter(ImageFilter.GaussianBlur(S))
    img.paste(vgrad((W, H), (240, 240, 244), (70, 72, 76)), (0, 0), m_out)
    Ri = R - 12 * S
    m_in = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m_in).pieslice([cx - Ri, cy - Ri, cx + Ri, cy + Ri], -90 - 58, -90 + 58, fill=255)
    img.paste(radial((W, H), (36, 36, 40), (8, 8, 10), center=(cx, cy), radius=Ri), (0, 0), m_in)
    d = ImageDraw.Draw(img)
    rt = Ri - 10 * S
    for i in range(9):
        a = -50 + 100 * i / 8
        major = i % 4 == 0
        ln = (30 if major else 16) * S
        col = (255, 255, 255)
        if cold_hot and i == 0:
            col = (40, 140, 255)
        if cold_hot and i == 8:
            col = (235, 40, 30)
        d.line([pt(cx, cy, rt, a), pt(cx, cy, rt - ln, a)], fill=col, width=(7 if major else 4) * S)
    f = font(BOLD, 24)
    for txt, a in ((left, -50), (right, 50)):
        d.text(pt(cx, cy, rt - 52 * S, a), txt, font=f, fill=(255, 255, 255), anchor="mm")
    icon(d, cx, cy - Ri * 0.42, S)
    img = img.resize((w, h), Image.LANCZOS)
    img.save(f"{OUT}/{name}.png")
    return img, (w / 2, h * 0.80)


def fuel_icon(d, x, y, s):
    k = 1.6 * s
    d.rounded_rectangle([x - 11 * k, y - 14 * k, x + 5 * k, y + 14 * k], 2 * k, fill=(255, 255, 255))
    d.rectangle([x - 8 * k, y - 11 * k, x + 2 * k, y - 3 * k], fill=(20, 20, 22))
    d.line([x + 5 * k, y - 6 * k, x + 11 * k, y - 2 * k, x + 11 * k, y + 9 * k, x + 8 * k, y + 9 * k],
           fill=(255, 255, 255), width=int(2.5 * k))


def temp_icon(d, x, y, s):
    k = 1.6 * s
    d.rounded_rectangle([x - 3 * k, y - 16 * k, x + 3 * k, y + 6 * k], 3 * k, fill=(255, 255, 255))
    d.ellipse([x - 6 * k, y + 2 * k, x + 6 * k, y + 13 * k], fill=(255, 255, 255))
    for i in range(3):
        d.line([x + 5 * k, y - 12 * k + i * 6 * k, x + 10 * k, y - 12 * k + i * 6 * k], fill=(255, 255, 255), width=int(2 * k))
    for dy in (17, 22):
        pts = [(x - 14 * k + j * 2 * k, y + dy * k + (2 * k if j % 2 else 0)) for j in range(15)]
        d.line(pts, fill=(255, 255, 255), width=int(2 * k), joint="curve")


def needle(name, length, tail, width, size):
    """Needle pointing straight up, pivot at image centre. Rotate around centre to use."""
    W = size * S
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = W / 2
    L, T, w = length * S, tail * S, width * S
    d.polygon([(c - w, c + T), (c - w * 0.35, c - L), (c + w * 0.35, c - L), (c + w, c + T)], fill=(255, 70, 20))
    glow = img.filter(ImageFilter.GaussianBlur(6 * S))
    img = Image.alpha_composite(glow, img)
    d = ImageDraw.Draw(img)
    hub = 22 * S * size / 520
    d.ellipse([c - hub, c - hub, c + hub, c + hub], fill=(18, 18, 20), outline=(70, 70, 75), width=3 * S)
    img = img.resize((size, size), Image.LANCZOS)
    img.save(f"{OUT}/{name}.png")
    return img


def arrow(name, on, direction):
    w, h = 110 * S, 80 * S
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = (40, 255, 90) if on else (22, 50, 30)
    pts = [(5 * S, h / 2), (50 * S, 5 * S), (50 * S, 24 * S), (105 * S, 24 * S),
           (105 * S, h - 24 * S), (50 * S, h - 24 * S), (50 * S, h - 5 * S)]
    if direction == "right":
        pts = [(w - x, y) for x, y in pts]
    d.polygon(pts, fill=col)
    if on:
        img = Image.alpha_composite(img.filter(ImageFilter.GaussianBlur(5 * S)), img)
    img.resize((110, 80), Image.LANCZOS).save(f"{OUT}/{name}.png")


def background(w=1600, h=760):
    bg = radial((w, h), (34, 34, 37), (10, 10, 12), radius=w * 0.62).convert("RGBA")
    d = ImageDraw.Draw(bg)
    # centre info display recess
    box = [w / 2 - 150, 330, w / 2 + 150, 610]
    d.rounded_rectangle([box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3], 14, fill=(55, 55, 60))
    d.rounded_rectangle(box, 12, fill=(16, 16, 18))
    bg.save(f"{OUT}/panel_background.png")
    return bg


if __name__ == "__main__":
    bg = background()
    speedo = round_gauge("speedo_face", 0, 260, 20, 5, "km/h", label_fmt=lambda v: f"{v:g}")
    tach = round_gauge("tach_face", 0, 8, 1, 0.25, "x1000 r/min", red_from=6, label_fmt=lambda v: f"{v:g}")
    fuel, piv = half_gauge("fuel_face", "E", "F", fuel_icon)
    temp, _ = half_gauge("temp_face", "C", "H", temp_icon, cold_hot=True)
    big = needle("needle_big", 200, 18, 9, 520)
    small = needle("needle_small", 95, 8, 6, 300)
    for on in (True, False):
        for dr in ("left", "right"):
            arrow(f"blinker_{dr}_{'on' if on else 'off'}", on, dr)

    # ---- preview composite (needles placed at sample values) ----
    prev = bg.copy()
    def place(img, x, y):
        prev.alpha_composite(img, (int(x), int(y)))
    def rot(n, angle):  # clockwise from 12 o'clock
        return n.rotate(-angle, resample=Image.BICUBIC)
    sp_xy, ta_xy = (40, 200), (1040, 200)
    place(speedo, *sp_xy); place(rot(big, -135 + 270 * 130 / 260), *sp_xy)
    place(tach, *ta_xy); place(rot(big, -135 + 270 * 3.4 / 8), *ta_xy)
    fu_xy, te_xy = (470, 60), (830, 60)
    for face, xy, frac in ((fuel, fu_xy, 0.7), (temp, te_xy, 0.5)):
        place(face, *xy)
        n = rot(small, -50 + 100 * frac)
        place(n, xy[0] + piv[0] - 150, xy[1] + piv[1] - 150)
    for name, xy in (("blinker_left_on", (600, 250)), ("blinker_right_off", (890, 250))):
        place(Image.open(f"{OUT}/{name}.png"), *xy)
    d = ImageDraw.Draw(prev)
    d.text((800, 420), "130", font=ImageFont.truetype(BOLD, 90), fill=(255, 255, 255), anchor="mm")
    d.text((800, 480), "km/h", font=ImageFont.truetype(REG, 26), fill=(170, 170, 170), anchor="mm")
    d.rounded_rectangle([735, 515, 865, 590], 8, fill=(30, 200, 230))
    d.text((800, 540), "D4", font=ImageFont.truetype(BOLD, 30), fill=(10, 30, 40), anchor="mm")
    d.text((800, 572), "012345.6 km", font=ImageFont.truetype(BOLD, 16), fill=(10, 30, 40), anchor="mm")
    prev.save(f"{OUT}/_preview.png")
    print("done")
