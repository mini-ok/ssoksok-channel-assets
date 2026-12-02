"""갈대·물 반짝임·깃털·빛줄기 같은 소품."""
import numpy as np, cv2
from paint import W, H, sstep, dab, hexc, add_glow

def reeds(img, t, seed=21, light=1.0, cam=None, clumps=None):
    """갈대 덤불(화면 아래 테). cam=(zoom, ox, oy): 화면 아래 가운데를 기준으로 키우고 민다."""
    rng = np.random.default_rng(seed)
    h, w = img.shape[:2]
    z, ox, oy = (1.0, 0.0, 0.0) if cam is None else cam
    clumps = clumps or [(0.03, 0.10, 34), (0.17, 0.05, 10), (0.55, 0.07, 18), (0.80, 0.09, 40), (0.97, 0.06, 30)]
    lt = np.asarray(light, np.float64)
    def P(x, y):
        return W / 2 + (x - W / 2) * z + ox, H + (y - H) * z + oy
    for cxr, spread, n in clumps:
        for i in range(n):
            bx = (cxr + rng.normal(0, spread * 0.5)) * w
            tall = 0.06 + 0.10 * sstep(0.35, 1.0, cxr)
            hgt = (tall + 0.11 * rng.random() ** 1.5) * h
            lean = rng.normal(0.10, 0.12)
            ph = rng.uniform(0, 6.28)
            sway = 0.04 * np.sin(1.2 * t + ph + bx / w * 3) + 0.012 * np.sin(3.3 * t + ph * 2)
            nseg = max(6, int(hgt / 4.5))
            dark = np.array([0.20, 0.14, 0.26]) * rng.uniform(0.7, 1.2)
            pts = []
            for k in range(nseg):
                sk = k / nseg
                bend = (lean + sway) * sk * sk
                pts.append((bx + bend * hgt, h + 4 - hgt * sk * (1 - 0.15 * abs(bend))))
            for k, (x, y) in enumerate(pts):
                sk = k / nseg
                r = (2.4 * (1 - 0.55 * sk) + 0.7) * z
                c = dark * (1 + 0.2 * rng.normal())
                if sk > 0.55:
                    c = c * 0.6 + np.array([0.62, 0.38, 0.30]) * 0.4
                X, Y = P(x + rng.normal(0, 0.6), y)
                dab(img, X, Y, r * 1.15, r * 0.75, 80 + rng.normal(0, 15), np.clip(c * lt, 0, 1) * 255)
            if rng.random() < 0.7:
                k0 = int(nseg * rng.uniform(0.15, 0.45)); x0, y0 = pts[k0]
                side = rng.choice([-1, 1]); L = hgt * rng.uniform(0.25, 0.45)
                m = max(2, int(L / 4))
                for j in range(m):
                    sj = j / m
                    X, Y = P(x0 + side * L * 0.6 * sj + sway * 40 * sj, y0 - L * (sj - 0.9 * sj * sj))
                    dab(img, X, Y, (2.2 * (1 - sj) + 0.6) * z, 1.2 * z, 30 * side,
                        np.clip(dark * lt * rng.uniform(0.8, 1.2), 0, 1) * 255)
            x1, y1 = pts[-1]
            for j in range(16):
                a_ = rng.uniform(0, 1)
                X, Y = P(x1 + (lean + sway) * 25 * a_ + rng.normal(0, 3.5) + 10 * a_, y1 + 20 * a_ * a_ + rng.normal(0, 3))
                c = np.array([0.90, 0.62, 0.40]) * rng.uniform(0.6, 1.05)
                dab(img, X, Y, rng.uniform(1.6, 2.8) * z, 1.4 * z, rng.uniform(0, 180), np.clip(c * lt, 0, 1) * 255)

def glints(img, t, sun_x, y0, y1, n=380, seed=1000, fps=24, col=(1.0, 0.90, 0.62)):
    """해 아래 윤슬. 투스(2프레임마다)로 다시 찍는다."""
    rng = np.random.default_rng(seed + int(t * fps) // 2)
    y = rng.uniform(y0 + 2, y1, n)
    spread = 0.03 + 0.25 * (y - y0) / H
    x = (sun_x + rng.normal(0, 1, n) * spread) * W
    for xi, yi in zip(x, y):
        dab(img, xi, yi, rng.uniform(2, 4.5), 0.9, 0, np.array(col) * 255 * rng.uniform(0.85, 1))

def ripple(img, x, y, r, amt, col=(1.0, 0.92, 0.75)):
    """물 위 동그란 물결(점 고리)."""
    if amt <= 0.01: return
    n = int(10 + r * 0.6)
    for k in range(n):
        a = 2 * np.pi * k / n
        dab(img, x + r * np.cos(a), y + 0.22 * r * np.sin(a), 2.6, 1.1, 0, np.array(col) * 255 * (0.5 + 0.5 * amt))

def feather(img, x, y, s, ang, light=1.0):
    """깃털 하나: 깃대 + 양쪽 깃가지 점."""
    c, sn = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    for k in range(12):
        u = k / 11 - 0.5
        px, py = x + c * u * s, y + sn * u * s
        wv = (0.5 - abs(u)) * 0.5 * s
        col = np.clip(np.array([0.78, 0.66, 0.52]) * light, 0, 1) * 255
        dab(img, px - sn * wv * 0.5, py + c * wv * 0.5, s * 0.07, s * 0.05, ang, col)
        dab(img, px + sn * wv * 0.5, py - c * wv * 0.5, s * 0.07, s * 0.05, ang, col * 0.9)

def thread(img, glow, a, b, prog, step=7):
    """막내와 이웃을 잇는 가는 빛줄기(금빛 점선). prog 0..1 = a에서 b로 자라는 정도."""
    if prog <= 0: return
    L = np.hypot(b[0] - a[0], b[1] - a[1])
    n = int(L / step * prog)
    for k in range(n):
        u = k * step / L
        x = a[0] + (b[0] - a[0]) * u; y = a[1] + (b[1] - a[1]) * u
        cv2.circle(glow, (int(x), int(y)), 3, 1.0, -1, cv2.LINE_AA)

def apply_glow(img, glow, col=(1.0, 0.90, 0.63), k=1.0):
    if glow.max() <= 0: return img
    g = cv2.GaussianBlur(glow, (0, 0), 6) * 1.6 + glow * 0.9
    f = img.astype(np.float32)
    f = f + (np.array(col, np.float32)[None, None] * 255 - f) * np.clip(g * k, 0, 0.9)[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)

def warm_halo(img, x, y, r, amt, t, fps=24):
    """막내의 엷은 따뜻한 테: 부드러운 빛 + 금빛 점 몇 개(투스로 다시 찍음)."""
    if amt <= 0.01: return
    add_glow(img, x, y, r * 1.6, (1.0, 0.86, 0.58), 0.30 * amt)
    rng = np.random.default_rng(int(t * fps) // 2 + 77)
    for k in range(int(14 * amt) + 1):
        a = rng.uniform(0, 6.28); rr = rng.uniform(0.9, 1.6) * r
        dab(img, x + rr * np.cos(a), y + 0.7 * rr * np.sin(a), 2.0, 1.6, 0, (255, 236, 180))
