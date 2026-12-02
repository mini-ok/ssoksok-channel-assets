"""〈군무〉 점묘 엔진 — 밑색의 장(場)을 순색 점으로 나눠 찍는다.

- 배경은 장면마다 한 번 칠해 캐시(cache/bg_v{BG_VER}_*.png). 그림 로직을 고치면 BG_VER을 올린다.
- 화면 좌표는 늘 1920×1080 기준. 낮은 해상도는 마지막에 줄인다.
"""
import os
import numpy as np, cv2

W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
os.makedirs(CACHE, exist_ok=True)
BG_VER = 1
CANVAS = None  # 아래에서 정의

# ---------------------------------------------------------------- 공통 수학
def sstep(a, b, x):
    x = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)

def lerp(a, b, k):
    return a + (b - a) * k

def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0

CANVAS = hexc('#efe6d2')

def fbm(shape, seed, octaves=5, base=6):
    rng = np.random.default_rng(seed)
    h, w = shape
    out = np.zeros(shape, np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.random((n + 1, int(n * w / h) + 2)).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp; amp *= 0.5
    return out / tot

def gradient(h, w, stops, y0=0.0, y1=1.0):
    """세로 색 띠. stops=[(pos, '#hex')...] — pos는 y0..y1 사이 비율."""
    yy = np.linspace(0, 1, h, dtype=np.float32)
    yy = (yy - y0) / max(1e-6, (y1 - y0))
    out = np.zeros((h, 3), np.float32)
    ps = [p for p, _ in stops]; cs = [hexc(c) for _, c in stops]
    for ch in range(3):
        out[:, ch] = np.interp(yy, ps, [c[ch] for c in cs])
    return np.repeat(out[:, None, :], w, 1)

# ---------------------------------------------------------------- 점 찍기
def rgb2hsv(c):
    c8 = (np.clip(c, 0, 1) * 255).astype(np.uint8).reshape(-1, 1, 3)
    return cv2.cvtColor(c8, cv2.COLOR_RGB2HSV_FULL).reshape(-1, 3).astype(np.float32)

def hsv2rgb(hsv):
    hsv = np.clip(hsv, 0, 255).astype(np.uint8).reshape(-1, 1, 3)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB_FULL).reshape(-1, 3).astype(np.float32) / 255

def divide(cols, rng, hue_j=9, sat_k=1.2, val_j=0.08, comp=0.025):
    """밑색 하나를 순색 점 여러 개로: 색상 흔들기 + 채도 올리기 + 가끔 보색 점."""
    cols = np.asarray(cols, np.float32).reshape(-1, 3)
    hsv = rgb2hsv(cols)
    n = len(cols)
    hsv[:, 0] = (hsv[:, 0] + rng.normal(0, hue_j, n)) % 256
    hsv[:, 1] = np.clip(hsv[:, 1] * sat_k + rng.normal(0, 16, n), 0, 255)
    hsv[:, 2] = np.clip(hsv[:, 2] * (1 + rng.normal(0, val_j, n)), 0, 255)
    m = rng.random(n) < comp
    hsv[m, 0] = (hsv[m, 0] + 128) % 256
    hsv[m, 1] *= 0.8; hsv[m, 2] *= 0.9
    return hsv2rgb(hsv)

def jitter_grid(w, h, step, rng, x0=0, y0=0):
    gx, gy = np.meshgrid(np.arange(x0, x0 + w, step), np.arange(y0, y0 + h, step))
    p = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
    p += rng.uniform(-0.5, 0.5, p.shape) * step
    return p

def dab(img, x, y, rx, ry, ang, col):
    """점 하나(타원 붓자국). col은 0..255."""
    if rx < 0.35 and ry < 0.35:
        return
    cv2.ellipse(img, (int(x * 16), int(y * 16)), (max(1, int(rx * 16)), max(1, int(ry * 16))),
                float(ang), 0, 360, (float(col[0]), float(col[1]), float(col[2])), -1, cv2.LINE_AA, 4)

def dabs(img, xs, ys, rxs, rys, angs, cols):
    h, w = img.shape[:2]
    for x, y, rx, ry, a, c in zip(xs, ys, rxs, rys, angs, cols):
        if -20 < x < w + 20 and -20 < y < h + 20:
            dab(img, x, y, rx, ry, a, c)

def pointillize(base, seed, layers=((8, 6.4, 1.0), (5.5, 3.7, 1.25)), water_y=None, flow=None,
                hue_j=9, comp=0.025, canvas=None):
    """밑색 장(float HxWx3) → 점으로 칠한 uint8 그림. water_y(px) 아래는 가로로 누운 짧은 획."""
    rng = np.random.default_rng(seed)
    h, w = base.shape[:2]
    cv = CANVAS if canvas is None else canvas
    img = (np.ones((h, w, 3), np.float32) * cv * 255).astype(np.uint8)
    if flow is None:
        flow = fbm((h, w), seed + 1, base=2) * 60 - 30
    for step, r, sat in layers:
        p = jitter_grid(w, h, step, rng)
        xi = np.clip(p[:, 0].astype(int), 0, w - 1); yi = np.clip(p[:, 1].astype(int), 0, h - 1)
        cols = divide(base[yi, xi], rng, hue_j=hue_j, sat_k=sat, comp=comp) * 255
        for (x, y), c, xx, yy in zip(p, cols, xi, yi):
            if water_y is not None and y > water_y:
                dab(img, x, y, r * 1.9, r * 0.55, rng.normal(0, 4), c)
            else:
                dab(img, x, y, r * rng.uniform(0.85, 1.25), r * rng.uniform(0.7, 1.0),
                    flow[yy, xx] + rng.normal(0, 25), c)
    return img

# ---------------------------------------------------------------- 마감
_GR = {}
def finish(img8, vig=0.28):
    """캔버스 결 + 비네트. img8 uint8 RGB."""
    h, w = img8.shape[:2]
    key = (h, w, vig)
    if key not in _GR:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        k = w / 1920
        weave = 0.5 + 0.25 * np.sin(xx * 1.9 / k) * np.sin(yy * 1.9 / k) + 0.25 * fbm((h, w), 4, base=40)
        v = 1 - vig * (((xx / w - 0.5) ** 2 + (yy / h - 0.48) ** 2) * 2.2)
        _GR[key] = ((0.93 + 0.07 * weave) * v)[..., None].astype(np.float32)
    return np.clip(img8.astype(np.float32) * _GR[key], 0, 255).astype(np.uint8)

def add_glow(img, x, y, rad, col, amt):
    """(x,y) 둘레에 부드러운 빛(덧칠). img uint8, col 0..1."""
    if amt <= 0.002:
        return
    h, w = img.shape[:2]
    R = int(rad * 3)
    x0, x1 = max(0, int(x) - R), min(w, int(x) + R)
    y0, y1 = max(0, int(y) - R), min(h, int(y) + R)
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * rad * rad)) * amt
    sub = img[y0:y1, x0:x1].astype(np.float32)
    sub = sub + (np.asarray(col, np.float32) * 255 - sub) * g[..., None]
    img[y0:y1, x0:x1] = np.clip(sub, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- 카메라(배경 캐시를 밀고 당김)
def view_bg(bg, zoom=1.0, cx=0.5, cy=0.5):
    """bg: 화면보다 큰 uint8 배경. zoom 1 = 배경 폭이 화면 폭*BGS. (cx,cy)는 배경 안 화면 중심(비율)."""
    bh, bw = bg.shape[:2]
    s = (H / bh) * BGS * zoom      # 높이 기준(넓은 배경도 같은 배율)
    M = np.float32([[s, 0, W / 2 - s * cx * bw], [0, s, H / 2 - s * cy * bh]])
    return cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

BGS = 1.12   # 배경 캐시는 화면보다 12% 크게 칠한다(카메라 여유)

def cached_bg(name, fn, seed=3, **kw):
    w, h = int(W * BGS), int(H * BGS)
    path = os.path.join(CACHE, f'bg_v{BG_VER}_{name}_{w}x{h}_{seed}.png')
    if os.path.exists(path):
        return cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
    img = fn(w, h, seed, **kw)
    cv2.imwrite(path, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    return img
