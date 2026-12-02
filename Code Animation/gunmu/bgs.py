"""〈군무〉 장면 배경(밑색 장 → 점묘). 모두 cached_bg로 한 번만 칠한다.

빛의 흐름(조명 아크): 해 지기 전(C1) → 해가 수평선(C5) → 잔광(C7) → 푸른 어스름(C8~C12) → 달밤(C13).
"""
import numpy as np, cv2
from paint import (W, H, hexc, sstep, fbm, gradient, pointillize, dab, cached_bg)

SUNSET = [(0.00, '#34407e'), (0.20, '#5a5c9e'), (0.40, '#9c7aa6'), (0.55, '#d98d95'),
          (0.65, '#f2a36e'), (0.715, '#ffd28a')]
DUSK = [(0.00, '#1f2858'), (0.30, '#34407e'), (0.55, '#5c5594'), (0.75, '#93678f'),
        (0.90, '#c9787a'), (1.00, '#e58f6e')]

def _xy(w, h):
    y = (np.arange(h, dtype=np.float32) / h)[:, None]
    x = (np.arange(w, dtype=np.float32) / w)[None, :]
    return np.broadcast_to(x, (h, w)), np.broadcast_to(y, (h, w))

def _sun(img, w, h, sx, sy, glow_r=0.20, disc=0.032, gk=0.55):
    x, y = _xy(w, h)
    d = np.sqrt(((x - sx) * w / h) ** 2 + (y - sy) ** 2)
    g = np.exp(-(d / glow_r) ** 2)[..., None]
    img = img * (1 - gk * g) + hexc('#ffe7a8') * gk * g
    dk = sstep(disc, disc * 0.8, d)[..., None]
    return img * (1 - dk) + hexc('#fff4cf') * dk

def _clouds(img, w, h, seed, bands):
    x, y = _xy(w, h)
    n = fbm((h, w), seed, base=3)
    for cy, th, col, k in bands:
        b = np.exp(-((y - cy - 0.03 * (n - 0.5)) / th) ** 2) * sstep(0.48, 0.62, n + 0.15 * np.sin(x * 9))
        img = img * (1 - k * b[..., None]) + hexc(col) * k * b[..., None]
    return img

def _reflect(sky, hz, h, w, tint='#3a3266', k=0.38):
    out = sky.copy()
    yy = np.arange(h)[:, None] / h
    ry = np.clip(2 * hz - yy, 0, 0.999)
    ridx = np.broadcast_to((ry * h).astype(int), (h, w))
    refl = sky[ridx, np.arange(w)[None, :]] * (1 - k) + hexc(tint) * k
    m = np.broadcast_to(yy > hz, (h, w))
    out[m] = refl[m]
    return out

# ---------------------------------------------------------------- C1·C5 하구 노을 (낮은 원경)
def estuary(w, h, seed, sun=(0.24, 0.705), hz=0.715):
    x, y = _xy(w, h)
    sky = gradient(h, w, SUNSET)
    sky = _sun(sky, w, h, *sun)
    sky = _clouds(sky, w, h, 11, [(0.50, 0.035, '#e48a86', 0.55), (0.60, 0.022, '#f6b07a', 0.55),
                                  (0.36, 0.05, '#6c5690', 0.5)])
    img = _reflect(sky, hz, h, w)
    col = np.exp(-((x - sun[0]) / (0.03 + 0.25 * (y - hz))) ** 2) * sstep(hz, hz + 0.01, y)
    img = img * (1 - 0.6 * col[..., None]) + hexc('#ffd690') * 0.6 * col[..., None]
    bank = (y > hz - 0.012) & (y < hz + 0.002) & (x > 0.42)
    img[bank] = img[bank] * 0.35 + hexc('#2a2448') * 0.65
    out = pointillize(img, seed, water_y=hz * h)
    # 둑 위 가로등(먼 점 몇 개) — 매가 앉을 자리의 복선
    for lx in (0.62, 0.71, 0.80, 0.89, 0.98):
        px = lx * w; py = (hz - 0.012) * h
        for k in range(7):
            dab(out, px, py - k * 2.2, 1.2, 1.4, 0, (50, 40, 70))
    return out

# ---------------------------------------------------------------- C2·C4 수면 높이
def waterlevel(w, h, seed, hz=0.40):
    x, y = _xy(w, h)
    stops = [(0.0, '#5a5c9e'), (0.45, '#b07f9e'), (0.75, '#e99a7c'), (1.0, '#ffc98a')]
    sky = gradient(h, w, stops, 0, hz)
    sky = _sun(sky, w, h, 0.16, hz - 0.03, glow_r=0.22, disc=0.035)
    sky = _clouds(sky, w, h, 12, [(hz - 0.12, 0.02, '#e48a86', 0.5)])
    img = _reflect(sky, hz, h, w, k=0.42)
    col = np.exp(-((x - 0.16) / (0.02 + 0.35 * (y - hz))) ** 2) * sstep(hz, hz + 0.01, y)
    img = img * (1 - 0.5 * col[..., None]) + hexc('#ffd690') * 0.5 * col[..., None]
    # 먼 갈대 띠(수평선)
    reedline = (y > hz - 0.035 - 0.02 * fbm((h, w), 3, base=8)) & (y < hz + 0.003)
    img[reedline] = img[reedline] * 0.3 + hexc('#2e2540') * 0.7
    water = pointillize(img, seed, water_y=hz * h)
    rng = np.random.default_rng(seed + 9)
    # 가까운 물: 원근으로 커지는 가로 획을 위에 한 겹 더
    for yy in np.arange((hz + 0.12) * h, h + 10, 3.0):
        k = (yy / h - hz) / (1 - hz)
        step = 6 + 22 * k ** 1.3
        xs = np.arange(rng.uniform(0, step), w, step * 1.3) + rng.uniform(-0.4, 0.4) * step
        if rng.random() > 3.0 / (step * 0.45):
            continue
        yi = min(h - 1, int(yy))
        cols = _div(img[yi, np.clip(xs.astype(int), 0, w - 1)], rng)
        for xx, c in zip(xs, cols):
            dab(water, xx + rng.normal(0, step * 0.2), yy, step * 0.8, step * 0.2 + 0.8, rng.normal(0, 3), c)
    return water

def _div(c, rng):
    from paint import divide
    return divide(c, rng, sat_k=1.2) * 255

# ---------------------------------------------------------------- C3 부감
def highangle(w, h, seed, hz=0.10):
    x, y = _xy(w, h)
    sky = gradient(h, w, [(0, '#d98d95'), (0.6, '#f2a36e'), (1, '#ffd28a')], 0, hz)
    # 물: 수평선 가까이는 노을, 아래(발밑)로 갈수록 높은 하늘(보라·남색)을 비춤
    wat = gradient(h, w, [(0, '#f3b07a'), (0.25, '#c98a90'), (0.6, '#7f6a9e'), (1, '#4a4c86')], hz, 1.0)
    img = np.where((y < hz)[..., None], sky, wat)
    col = np.exp(-((x - 0.20) / (0.03 + 0.5 * (y - hz))) ** 2) * sstep(hz, hz + 0.01, y) * (1 - sstep(hz, 0.7, y))
    img = img * (1 - 0.45 * col[..., None]) + hexc('#ffd690') * 0.45 * col[..., None]
    bank = (y > hz - 0.008) & (y < hz + 0.002)
    img[bank] = img[bank] * 0.4 + hexc('#2a2448') * 0.6
    return pointillize(img, seed, water_y=hz * h, layers=((9, 6.8, 1.0), (6, 4.0, 1.2)))

# ---------------------------------------------------------------- C6 노을 하늘 가운데
def skymid(w, h, seed):
    sky = gradient(h, w, [(0, '#5a5c9e'), (0.45, '#a07ca6'), (0.8, '#de8f92'), (1, '#f2a36e')])
    sky = _clouds(sky, w, h, 13, [(0.62, 0.04, '#e9958a', 0.5), (0.30, 0.05, '#7a63a0', 0.45)])
    return pointillize(sky, seed)

# ---------------------------------------------------------------- C7 잔광, 논 위 원경
def duskwide(w, h, seed, hz=0.76):
    x, y = _xy(w, h)
    sky = gradient(h, w, [(0, '#2a3368'), (0.5, '#5a5494'), (0.8, '#a9708c'), (0.95, '#df7f6a'), (1, '#f09a62')], 0, hz)
    land = gradient(h, w, [(0, '#3a2c4a'), (1, '#1d1a2e')], hz, 1.0)
    img = np.where((y < hz)[..., None], sky, land)
    # 논물 줄: 원근으로 모이는 가는 밝은 선(하늘빛을 비춤)
    for k in range(14):
        yy = hz + (1 - hz) * (k / 14) ** 1.8 + 0.004
        band = np.exp(-((y - yy) / (0.0015 + 0.004 * (yy - hz))) ** 2)
        img = img * (1 - 0.5 * band[..., None]) + hexc('#b0708a') * 0.5 * band[..., None]
    out = pointillize(img, seed)
    for lx in (0.12, 0.31, 0.55, 0.83):          # 멀리 마을 불빛
        dab(out, lx * w, (hz + 0.01) * h, 2.2, 2.0, 0, (255, 214, 150))
    return out

# ---------------------------------------------------------------- C8 하굿둑 가로등
def dam(w, h, seed):
    x, y = _xy(w, h)
    img = gradient(h, w, [(0, '#1f2858'), (0.5, '#3c4482'), (0.8, '#7a5e94'), (1, '#b56f80')])
    out = pointillize(img, seed)
    rng = np.random.default_rng(seed)
    # 난간(아래)과 기둥(오른쪽 1/3): 점으로 쌓은 짙은 선
    for xx in np.arange(0, w, 5):
        dab(out, xx + rng.normal(0, 1), 0.90 * h + rng.normal(0, 1.5), 3.5, 2.5, 0, (35, 28, 52))
        dab(out, xx + rng.normal(0, 1), 0.96 * h + rng.normal(0, 1.5), 3.5, 2.5, 0, (35, 28, 52))
    for k in range(0, 12):
        dab(out, (k / 11) * w, 0.93 * h, 2.2, 0.03 * h, 0, (35, 28, 52))
    return out

POST_X, POST_TOP = 0.66, 0.44     # 가로등 기둥(화면 비) — 매가 앉는 팔 끝: ARM_END
ARM_END = (0.52, 0.40)

def draw_lamppost(img, light=1.0, cam=None):
    """기둥은 매 그림과 함께 매 프레임 그린다(카메라가 살짝 움직여도 같이 감)."""
    rng = np.random.default_rng(77)
    def P(px, py):
        if cam is None: return px * W, py * H
        z, cx, cy = cam
        return W / 2 + (px * W - cx * W) * z, H / 2 + (py * H - cy * H) * z
    for k in range(int((1.0 - POST_TOP) * H / 4)):
        yy = POST_TOP + k * 4 / H
        X, Y = P(POST_X + rng.normal(0, 0.0004), yy)
        dab(img, X, Y, 6.5, 3.2, 90, (30 + rng.integers(0, 12), 24, 46))
    # 휜 팔
    for k in range(60):
        a = k / 59
        px = POST_X + (ARM_END[0] - POST_X) * a
        py = POST_TOP - 0.05 * np.sin(np.pi * a * 0.9) + (ARM_END[1] - POST_TOP + 0.05) * a * a * 0
        py = POST_TOP - 0.045 * np.sin(np.pi * 0.5 * a) - (POST_TOP - ARM_END[1] - 0.045) * a
        X, Y = P(px, py)
        dab(img, X, Y, 4.0, 3.0, 0, (32, 26, 48))
    X, Y = P(ARM_END[0], ARM_END[1] + 0.012)
    from paint import add_glow
    add_glow(img, X, Y + 6, 55, (1.0, 0.86, 0.6), 0.55 * light)
    for k in range(18):
        a = rng.uniform(0, 6.28); r = rng.uniform(0, 12)
        dab(img, X + r * np.cos(a), Y + 4 + 0.5 * r * np.sin(a), 3, 2.4, 0, (255, 236, 190))

# ---------------------------------------------------------------- C9·C11·C12 푸른 어스름 하늘
def skydusk(w, h, seed, wide=1.0, stars=60):
    ww = int(w * wide)
    img = gradient(h, ww, DUSK)
    img = _clouds(img, ww, h, 17, [(0.78, 0.03, '#b27390', 0.4), (0.45, 0.05, '#4c4a88', 0.4)])
    out = pointillize(img, seed)
    rng = np.random.default_rng(seed)
    for _ in range(int(stars * wide)):
        dab(out, rng.uniform(0, ww), rng.uniform(0, 0.45) * h, 1.6, 1.6, 0, (240, 232, 210))
    return out

def lastglow(w, h, seed, hz=0.88):
    x, y = _xy(w, h)
    sky = gradient(h, w, [(0, '#1c2350'), (0.45, '#3a4080'), (0.75, '#7a5a8e'), (0.93, '#c76f70'), (1, '#e98a5e')], 0, hz)
    land = gradient(h, w, [(0, '#2a2236'), (1, '#16141f')], hz, 1)
    img = np.where((y < hz)[..., None], sky, land)
    return pointillize(img, seed)

# ---------------------------------------------------------------- C10 올려다본 하늘
def lowup(w, h, seed):
    img = gradient(h, w, [(0, '#151c44'), (0.5, '#2c3570'), (0.85, '#6a5490'), (1, '#a86a86')])
    out = pointillize(img, seed)
    rng = np.random.default_rng(seed)
    for _ in range(90):
        dab(out, rng.uniform(0, w), rng.uniform(0, 0.6) * h, 1.5, 1.5, 0, (240, 232, 210))
    return out

# ---------------------------------------------------------------- C13 달밤의 논
MOON = (0.78, 0.16)
def paddy(w, h, seed, hz=0.40):
    x, y = _xy(w, h)
    sky = gradient(h, w, [(0, '#0f1638'), (0.7, '#1f2a5c'), (1, '#3a3f74')], 0, hz)
    d = np.sqrt(((x - MOON[0]) * w / h) ** 2 + (y - MOON[1]) ** 2)
    sky = sky + hexc('#8090c0') * (np.exp(-(d / 0.18) ** 2) * 0.45)[..., None]
    land = gradient(h, w, [(0, '#2a2c48'), (0.5, '#3a3a52'), (1, '#4a4558')], hz, 1)
    img = np.where((y < hz)[..., None], sky, land)
    hills = (y > hz - 0.03 - 0.025 * fbm((h, w), 5, base=4)) & (y < hz + 0.002)
    img[hills] = hexc('#141530')
    out = pointillize(img, seed)
    rng = np.random.default_rng(seed + 5)
    # 그루터기 줄: 소실점으로 모이는 짧은 세로 점, 달빛 받은 윗면
    vp = (0.5 * w, hz * h)
    for r in range(-46, 47):
        off = rng.uniform(-0.4, 0.4)
        for k in range(70):
            if rng.random() < 0.45:
                continue
            s_ = (k / 70 + rng.uniform(0, 1 / 70)) ** 1.6
            yy = hz * h + (h - hz * h) * s_ + 2
            xx = vp[0] + (r + off) * 46 * s_ * w / 1920
            if 0 <= xx < w:
                sz = 0.5 + 2.6 * s_
                dab(out, xx + rng.normal(0, 2.5 * sz), yy + rng.normal(0, sz), sz * 0.6, sz * 1.2, rng.normal(0, 15),
                    np.array([150, 150, 150]) * rng.uniform(0.55, 0.95))
    for _ in range(14):     # 논물 웅덩이: 달빛 반사
        yy = rng.uniform(hz + 0.08, 0.95) * h; xx = rng.uniform(0, w)
        sz = 6 + 40 * (yy / h - hz)
        for j in range(int(sz)):
            dab(out, xx + rng.normal(0, sz), yy + rng.normal(0, sz * 0.12), 3, 1, 0, (170, 180, 215))
    dab(out, MOON[0] * w, MOON[1] * h, 26, 26, 0, (246, 240, 214))
    for _ in range(40):
        a = rng.uniform(0, 6.28); r = rng.uniform(0, 24)
        dab(out, MOON[0] * w + r * np.cos(a), MOON[1] * h + r * np.sin(a), 3, 3, 0,
            np.array([250, 244, 220]) * rng.uniform(0.85, 1))
    return out

def night_plain(w, h, seed):
    img = gradient(h, w, [(0, '#0f1638'), (1, '#1f2650')])
    return pointillize(img, seed)

BG = {
    'estuary_c1': (estuary, dict(sun=(0.26, 0.64))),
    'estuary_c5': (estuary, dict(sun=(0.24, 0.705))),
    'waterlevel': (waterlevel, {}),
    'highangle': (highangle, {}),
    'skymid': (skymid, {}),
    'duskwide': (duskwide, {}),
    'dam': (dam, {}),
    'skydusk': (skydusk, {}),
    'skydusk_wide': (skydusk, dict(wide=2.4)),
    'lastglow': (lastglow, {}),
    'lowup': (lowup, {}),
    'paddy': (paddy, {}),
    'night': (night_plain, {}),
}

def get(name):
    fn, kw = BG[name]
    return cached_bg(name, fn, **kw)

if __name__ == '__main__':
    import sys, os
    names = sys.argv[1:] or list(BG)
    from paint import HERE
    tiles = []
    for n in names:
        im = get(n); print(n, im.shape)
        tiles.append(cv2.resize(im, (480, int(480 * im.shape[0] / im.shape[1]))))
    hh = max(t.shape[0] for t in tiles)
    tiles = [cv2.copyMakeBorder(t, 0, hh - t.shape[0], 0, 0, cv2.BORDER_CONSTANT) for t in tiles]
    rows = [np.hstack(tiles[i:i + 4] + [np.zeros_like(tiles[0])] * (4 - len(tiles[i:i + 4]))) for i in range(0, len(tiles), 4)]
    cv2.imwrite(os.path.join(HERE, 'test', 'bgs_sheet.jpg'), cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
