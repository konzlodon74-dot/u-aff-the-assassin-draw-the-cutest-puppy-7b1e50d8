#!/usr/bin/env python3
"""Draw the Cutest Puppy - pure stdlib PNG renderer."""
import zlib, struct, math, os

W = H = 800

def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)

def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3 - 2 * t)

def mix(c1, c2, t):
    return tuple(c1[i] + (c2[i] - c1[i]) * t for i in range(3))

def over(dst, src, a):
    return mix(dst, src, clamp(a))

def ellipse_dist(x, y, cx, cy, rx, ry):
    dx = (x - cx) / rx
    dy = (y - cy) / ry
    return dx*dx + dy*dy

def heart_sdf(x, y, cx, cy, s):
    # heart via two circles + triangle-ish blend using implicit curve
    px = (x - cx) / s
    py = -(y - cy) / s
    # classic heart implicit: (x^2 + (y - 0.35)^2 - 0.5)^3 - x^2*(y-0.35)^3
    a = px*px + (py - 0.30)**2 - 0.42
    return a*a*a - px*px * ((py - 0.30)**3) * 1.8

def star4(x, y, cx, cy, r):
    dx = abs(x - cx); dy = abs(y - cy)
    # 4-point sparkle: thin cross with falloff
    d = min(dx, dy) + 0.18 * max(dx, dy)
    return 1.0 - smoothstep(r*0.55, r, d + 0.35*max(dx, dy))

# Palette
BG_TOP = (255, 236, 245)
BG_BOT = (255, 214, 232)
FUR = (255, 244, 224)
FUR_SHADOW = (244, 214, 175)
FUR_DARK = (222, 178, 128)
EAR_INNER = (255, 183, 197)
NOSE = (74, 52, 44)
EYE = (58, 40, 34)
BLUSH = (255, 150, 170)
TONGUE = (255, 130, 155)
HEART_C = (255, 110, 150)
HEART2 = (255, 160, 185)
SPARK = (255, 210, 90)
WHITE = (255, 255, 255)
COLLAR = (255, 110, 150)
COLLAR_D = (230, 80, 125)
GOLD = (255, 196, 66)

rows = bytearray()
for yy in range(H):
    rows.append(0)  # filter none
    v = yy / H
    bg = mix(BG_TOP, BG_BOT, v)
    for xx in range(W):
        x = xx; y = yy
        col = bg

        # soft vignette glow center
        dc = math.hypot(x-400, y-400)
        col = over(col, (255, 248, 240), 0.35 * (1 - smoothstep(120, 520, dc)))

        # ground shadow
        dsh = ellipse_dist(x, y, 400, 682, 205, 34)
        col = over(col, (232, 175, 195), 0.55 * (1 - smoothstep(0.75, 1.0, dsh)))

        # tail (behind body, right side wagging)
        dt = ellipse_dist(x, y, 548, 560, 78, 30)
        tail_rot = ((x-548)*0.7 + (y-560)*0.7)
        col = over(col, FUR_SHADOW, 1 - smoothstep(0.85, 1.0, dt))
        dt2 = ellipse_dist(x, y, 575, 545, 52, 22)
        col = over(col, FUR, 1 - smoothstep(0.85, 1.0, dt2))

        # body
        db = ellipse_dist(x, y, 400, 580, 150, 118)
        body_a = 1 - smoothstep(0.92, 1.0, db)
        body_col = mix(FUR, FUR_SHADOW, smoothstep(480, 690, y) * 0.55)
        col = over(col, body_col, body_a)

        # belly patch
        dbel = ellipse_dist(x, y, 400, 605, 88, 72)
        col = over(col, WHITE, 0.75 * (1 - smoothstep(0.8, 1.0, dbel)) * body_a)

        # back paws
        for (pcx, pcy) in [(292, 668), (508, 668)]:
            dp = ellipse_dist(x, y, pcx, pcy, 52, 30)
            col = over(col, FUR, 1 - smoothstep(0.85, 1.0, dp))
            # toe beans
            for tx in [-18, 0, 18]:
                dtb = ellipse_dist(x, y, pcx+tx, pcy+2, 8, 10)
                col = over(col, EAR_INNER, 0.9 * (1 - smoothstep(0.7, 1.0, dtb)))

        # ears (floppy, behind head)
        for (ecx, ecy, flip) in [(228, 300, -1), (572, 300, 1)]:
            # rotate ellipse slightly
            dx = x - ecx; dy = y - ecy
            ca = math.cos(flip*0.35); sa = math.sin(flip*0.35)
            rx_ = dx*ca - dy*sa; ry_ = dx*sa + dy*ca
            de = (rx_/62)**2 + (ry_/118)**2
            ear_a = 1 - smoothstep(0.88, 1.0, de)
            col = over(col, FUR_DARK, ear_a)
            de2 = (rx_/38)**2 + ((ry_-6)/86)**2
            col = over(col, EAR_INNER, 0.95 * (1 - smoothstep(0.8, 1.0, de2)) * ear_a)

        # head (huge round)
        dh = ellipse_dist(x, y, 400, 330, 198, 178)
        head_a = 1 - smoothstep(0.93, 1.0, dh)
        head_col = mix(FUR, FUR_SHADOW, smoothstep(180, 500, y) * 0.35)
        col = over(col, head_col, head_a)

        # forehead tuft
        for (tx, ty, tr) in [(372, 152, 30), (400, 142, 34), (428, 152, 30)]:
            dt_ = ellipse_dist(x, y, tx, ty, tr, tr*0.8)
            col = over(col, FUR, 1 - smoothstep(0.8, 1.0, dt_))

        # muzzle
        dm = ellipse_dist(x, y, 400, 415, 96, 62)
        col = over(col, WHITE, 0.92 * (1 - smoothstep(0.8, 1.0, dm)) * head_a)

        # blush cheeks
        for bcx in [288, 512]:
            dbl = ellipse_dist(x, y, bcx, 405, 44, 26)
            col = over(col, BLUSH, 0.55 * (1 - smoothstep(0.55, 1.0, dbl)) * head_a)
            # blush hatch lines
            for off in [-14, 0, 14]:
                dl = ellipse_dist(x, y, bcx+off, 405, 4, 12)
                col = over(col, (255, 120, 150), 0.35 * (1 - smoothstep(0.7, 1.0, dl)) * head_a)

        # eyes (oversized glossy)
        for ecx in [318, 482]:
            deye = ellipse_dist(x, y, ecx, 335, 34, 44)
            col = over(col, EYE, 1 - smoothstep(0.88, 1.0, deye))
            # iris depth
            diris = ellipse_dist(x, y, ecx, 345, 22, 30)
            col = over(col, (110, 72, 48), 0.55 * (1 - smoothstep(0.7, 1.0, diris)))
            # big highlight
            dhl = ellipse_dist(x, y, ecx-10, 318, 12, 16)
            col = over(col, WHITE, 1 - smoothstep(0.75, 1.0, dhl))
            # small highlight
            dhl2 = ellipse_dist(x, y, ecx+11, 352, 6, 7)
            col = over(col, WHITE, 0.95 * (1 - smoothstep(0.7, 1.0, dhl2)))
            # eyelid line (happy arc above)
            dlid = ellipse_dist(x, y, ecx, 290, 40, 14)
            col = over(col, NOSE, 0.0)  # placeholder kept for structure

        # eyebrows (tiny happy arcs)
        for ecx in [318, 482]:
            dx = x - ecx; dy = y - 272
            dist = abs(math.hypot(dx, dy*1.6) - 26)
            brow_a = (1 - smoothstep(3.5, 6.5, dist)) * (1 - smoothstep(26, 34, abs(dx))) * (1 if dy < 4 else 0)
            col = over(col, FUR_DARK, brow_a * head_a)

        # nose (tiny)
        dn = ellipse_dist(x, y, 400, 392, 26, 17)
        col = over(col, NOSE, 1 - smoothstep(0.8, 1.0, dn))
        dnh = ellipse_dist(x, y, 391, 386, 8, 5)
        col = over(col, WHITE, 0.75 * (1 - smoothstep(0.7, 1.0, dnh)))

        # mouth (w shape) + tongue
        # mouth curve: two small arcs under nose
        for mx in [382, 418]:
            dx = x - mx; dy = y - 420
            dist = abs(math.hypot(dx, dy*1.5) - 16)
            ma = (1 - smoothstep(2.5, 5.0, dist)) * (1 if dy > -2 else 0) * (1 - smoothstep(16, 22, abs(dx)))
            col = over(col, NOSE, ma * head_a)
        # tongue peeking
        dtong = ellipse_dist(x, y, 400, 448, 24, 18)
        tongue_a = (1 - smoothstep(0.8, 1.0, dtong)) * (1 if y > 436 else 0)
        col = over(col, TONGUE, tongue_a * head_a)
        dtong2 = ellipse_dist(x, y, 400, 444, 4, 12)
        col = over(col, (235, 100, 130), 0.6 * (1 - smoothstep(0.7, 1.0, dtong2)) * tongue_a)

        # collar + bell
        dcollar = ellipse_dist(x, y, 400, 502, 132, 30)
        col = over(col, COLLAR, (1 - smoothstep(0.8, 1.0, dcollar)) * (1 if y > 478 else 0))
        dcollar2 = ellipse_dist(x, y, 400, 510, 132, 22)
        col = over(col, COLLAR_D, 0.5 * (1 - smoothstep(0.8, 1.0, dcollar2)) * (1 if y > 500 else 0))
        dbell = ellipse_dist(x, y, 400, 532, 20, 20)
        col = over(col, GOLD, 1 - smoothstep(0.8, 1.0, dbell))
        dbellh = ellipse_dist(x, y, 393, 525, 6, 6)
        col = over(col, WHITE, 0.85 * (1 - smoothstep(0.7, 1.0, dbellh)))
        dbelll = ellipse_dist(x, y, 400, 540, 12, 3)
        col = over(col, (190, 140, 30), 0.8 * (1 - smoothstep(0.7, 1.0, dbelll)))

        # front paws (on ground in front of body)
        for (pcx, pcy) in [(338, 682), (462, 682)]:
            dp = ellipse_dist(x, y, pcx, pcy, 44, 26)
            col = over(col, FUR, 1 - smoothstep(0.85, 1.0, dp))
            for tx in [-14, 0, 14]:
                dtb = ellipse_dist(x, y, pcx+tx, pcy+1, 6, 8)
                col = over(col, EAR_INNER, 0.9 * (1 - smoothstep(0.7, 1.0, dtb)))

        # hearts floating
        hearts = [(118, 150, 34, HEART_C), (682, 132, 40, HEART_C), (640, 300, 26, HEART2), (150, 320, 24, HEART2), (688, 470, 20, HEART2)]
        for (hx, hy, hs, hc) in hearts:
            hv = heart_sdf(x, y, hx, hy, hs)
            ha = 1 - smoothstep(-0.02, 0.03, hv)
            col = over(col, hc, ha * 0.95)
            # heart shine
            dhs = ellipse_dist(x, y, hx-hs*0.28, hy-hs*0.18, hs*0.18, hs*0.24)
            col = over(col, WHITE, 0.55 * (1 - smoothstep(0.7, 1.0, dhs)) * ha)

        # sparkles (extra twinkles added for extra cuteness)
        sparks = [(196, 96, 20), (604, 210, 16), (120, 470, 15), (660, 580, 18), (240, 600, 12), (520, 90, 13), (90, 600, 14)]
        for (sx, sy, sr) in sparks:
            sa = star4(x, y, sx, sy, sr)
            col = over(col, SPARK, sa * 0.95)
            dsc = ellipse_dist(x, y, sx, sy, 4, 4)
            col = over(col, WHITE, 1 - smoothstep(0.7, 1.0, dsc))

        # small dots confetti
        dots = [(90, 230), (710, 390), (170, 540), (620, 90), (300, 80)]
        for (dx_, dy_) in dots:
            dd = ellipse_dist(x, y, dx_, dy_, 7, 7)
            col = over(col, (255, 190, 215), 0.9 * (1 - smoothstep(0.7, 1.0, dd)))

        rows.append(int(clamp(col[0], 0, 255)))
        rows.append(int(clamp(col[1], 0, 255)))
        rows.append(int(clamp(col[2], 0, 255)))

def chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    c += struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    return c

ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
idat = zlib.compress(bytes(rows), 9)
png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")

os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print(f"wrote /output/entry.png {len(png)} bytes {W}x{H}")
