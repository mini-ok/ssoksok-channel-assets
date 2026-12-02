"""〈군무〉 화풍 시험 — 점묘(點描) 세계.

하늘·물·갈대·오리가 모두 같은 '점'으로 그려진다. 멀리서는 점이 무늬가 되고, 가까이서는 낱낱의 점이 보인다.
모든 프레임은 t의 순수 함수(씨앗 고정).

  python3 pointil.py still 0.0 2.5 4.6        # 1080p 정지
  python3 pointil.py clip out.mp4 [--h 540]    # 5초 무음 움직임
"""
import sys, os, subprocess
import numpy as np, cv2

W, H = 1920, 1080
FPS = 24
DUR = 5.0
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
os.makedirs(CACHE, exist_ok=True)

# ---------------------------------------------------------------- 공통
def sstep(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)

def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0

def fbm(shape, seed, octaves=5, base=6):
    """값 잡음(부드러운) 0..1"""
    rng = np.random.default_rng(seed)
    h, w = shape
    out = np.zeros(shape, np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.random((n + 1, int(n * w / h) + 2)).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp; amp *= 0.5
    return out / tot

# ---------------------------------------------------------------- 1. 밑그림(색의 장)
HZ = 0.715          # 수평선 높이(화면 비)
SUN = (0.24, 0.705) # 해 위치

def base_painting(w, h):
    y = (np.arange(h, dtype=np.float32) / h)[:, None]
    x = (np.arange(w, dtype=np.float32) / w)[None, :]
    stops = [(0.00, '#34407e'), (0.20, '#5a5c9e'), (0.40, '#9c7aa6'),
             (0.55, '#d98d95'), (0.65, '#f2a36e'), (0.715, '#ffd28a')]
    sky = np.zeros((h, w, 3), np.float32)
    yy = np.broadcast_to(y, (h, w))
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        m = (yy >= a) & (yy < b)
        k = ((yy - a) / (b - a))[..., None]
        c = hexc(ca) * (1 - k) + hexc(cb) * k
        sky[m] = c[m]
    sky[yy >= stops[-1][0]] = hexc(stops[-1][1])
    # 해 둘레 빛
    d = np.sqrt(((x - SUN[0]) * w / h) ** 2 + (y - SUN[1]) ** 2)
    glow = np.exp(-(d / 0.20) ** 2)[..., None]
    sky = sky * (1 - 0.55 * glow) + hexc('#ffe7a8') * 0.55 * glow
    disc = sstep(0.034, 0.028, d)[..., None]
    sky = sky * (1 - disc) + hexc('#fff4cf') * disc
    # 구름 띠: 아래가 노을에 데워진 가로 띠
    n = fbm((h, w), 11, base=3)
    for cy, th, col in [(0.50, 0.035, '#e48a86'), (0.60, 0.022, '#f6b07a'), (0.36, 0.05, '#6c5690')]:
        band = np.exp(-((y - cy - 0.03 * (n - 0.5)) / th) ** 2) * sstep(0.48, 0.62, n + 0.15 * np.sin(x * 9))
        sky = sky * (1 - 0.55 * band[..., None]) + hexc(col) * 0.55 * band[..., None]
    # 물: 하늘 뒤집어 비춤 + 어둡게 + 해 윤슬 기둥
    img = sky.copy()
    wy = (yy > HZ)
    ry = np.clip(2 * HZ - yy, 0, 0.999)
    ridx = (ry * h).astype(int)
    refl = sky[ridx, np.arange(w)[None, :]]
    refl = refl * 0.62 + hexc('#3a3266') * 0.38
    col = np.exp(-((x - SUN[0]) / (0.03 + 0.25 * (yy - HZ))) ** 2) * sstep(HZ, HZ + 0.01, yy)
    refl = refl * (1 - 0.6 * col[..., None]) + hexc('#ffd690') * 0.6 * col[..., None]
    img[wy] = refl[wy]
    # 먼 둑(하굿둑): 수평선 위의 얇은 어두운 띠, 오른쪽
    bank = (yy > HZ - 0.012) & (yy < HZ + 0.002) & (x > 0.42)
    img[bank] = img[bank] * 0.35 + hexc('#2a2448') * 0.65
    return img.clip(0, 1)

# ---------------------------------------------------------------- 2. 점 찍기(분할 묘법)
def rgb2hsv(c):
    c8 = (np.clip(c, 0, 1) * 255).astype(np.uint8).reshape(-1, 1, 3)
    return cv2.cvtColor(c8, cv2.COLOR_RGB2HSV_FULL).reshape(-1, 3).astype(np.float32)

def hsv2rgb(hsv):
    hsv = np.clip(hsv, 0, 255).astype(np.uint8).reshape(-1, 1, 3)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB_FULL).reshape(-1, 3).astype(np.float32) / 255

def divide(cols, rng, hue_j=9, sat_k=1.2, val_j=0.08, comp=0.025):
    """밑색 하나를 순색 점 여러 개로 나눈다: 색상 흔들기 + 채도 올리기 + 가끔 보색 점."""
    hsv = rgb2hsv(cols)
    n = len(cols)
    hsv[:, 0] = (hsv[:, 0] + rng.normal(0, hue_j, n)) % 256
    hsv[:, 1] = np.clip(hsv[:, 1] * sat_k + rng.normal(0, 18, n), 0, 255)
    hsv[:, 2] = np.clip(hsv[:, 2] * (1 + rng.normal(0, val_j, n)), 0, 255)
    m = rng.random(n) < comp
    hsv[m, 0] = (hsv[m, 0] + 128) % 256
    hsv[m, 1] *= 0.8
    hsv[m, 2] *= 0.9
    return hsv2rgb(hsv)

def jitter_grid(w, h, step, rng, x0=0, y0=0):
    gx, gy = np.meshgrid(np.arange(x0, w, step), np.arange(y0, h, step))
    p = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
    p += rng.uniform(-0.5, 0.5, p.shape) * step
    return p

def dab(img, x, y, rx, ry, ang, col):
    cv2.ellipse(img, (int(x * 16), int(y * 16)), (max(1, int(rx * 16)), max(1, int(ry * 16))),
                ang, 0, 360, tuple(float(c) for c in col), -1, cv2.LINE_AA, 4)

CANVAS = hexc('#efe6d2')
BG_VER = 2   # 배경 그림 로직을 고치면 올린다(캐시 키)

def paint_background(scale=1.0, seed=3):
    """정지 배경을 점으로 다시 칠한다(캐시)."""
    w, h = int(W * scale), int(H * scale)
    fn = os.path.join(CACHE, f"bg_v{BG_VER}_{w}x{h}_{seed}.png")
    if os.path.exists(fn):
        return cv2.cvtColor(cv2.imread(fn), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    rng = np.random.default_rng(seed)
    base = base_painting(w, h)
    canvas = (np.ones((h, w, 3), np.float32) * CANVAS * 255).astype(np.uint8)
    # 바탕 칠(성긴 큰 점 → 촘촘한 작은 점, 두 겹)
    flow = fbm((h, w), 5, base=2) * 60 - 30  # 붓 방향(도)
    for step, r, sat in [(8 * scale, 6.4 * scale, 1.0), (5.5 * scale, 3.7 * scale, 1.25)]:
        p = jitter_grid(w, h, step, rng)
        xi = np.clip(p[:, 0].astype(int), 0, w - 1); yi = np.clip(p[:, 1].astype(int), 0, h - 1)
        cols = divide(base[yi, xi], rng, sat_k=sat)
        water = p[:, 1] > HZ * h
        for (x, y), c, wt in zip(p, cols, water):
            if wt:   # 물은 가로로 누운 짧은 획
                dab(canvas, x, y, r * 1.9, r * 0.55, rng.normal(0, 4), c * 255)
            else:
                dab(canvas, x, y, r * rng.uniform(0.85, 1.25), r * rng.uniform(0.7, 1.0),
                    flow[min(int(y), h - 1), min(int(x), w - 1)] + rng.normal(0, 25), c * 255)
    cv2.imwrite(fn, cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR))
    return canvas.astype(np.float32) / 255

# ---------------------------------------------------------------- 3. 갈대(매 프레임, 흔들림)
def reeds(img, t, rng_seed=21):
    """갈대 덤불: 몇 무더기로 모이고, 휜 줄기 + 잎 + 깃털 이삭. 왼쪽(해 쪽)은 낮고 성기다."""
    rng = np.random.default_rng(rng_seed)
    h, w = img.shape[:2]
    clumps = [(0.03, 0.10, 34), (0.17, 0.05, 10), (0.55, 0.07, 18), (0.80, 0.09, 40), (0.97, 0.06, 30)]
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
                r = 2.4 * (1 - 0.55 * sk) + 0.7
                c = dark * (1 + 0.2 * rng.normal())
                if sk > 0.55:     # 등 쪽 노을빛
                    c = c * 0.6 + np.array([0.62, 0.38, 0.30]) * 0.4
                dab(img, x + rng.normal(0, 0.6), y, r * 1.15, r * 0.75, 80 + rng.normal(0, 15), c * 255)
            if rng.random() < 0.7:   # 잎 하나: 줄기 중간에서 비스듬히 휘어 나옴
                k0 = int(nseg * rng.uniform(0.15, 0.45)); x0, y0 = pts[k0]
                side = rng.choice([-1, 1]); L = hgt * rng.uniform(0.25, 0.45)
                m = max(2, int(L / 4))
                for j in range(m):
                    sj = j / m
                    xx = x0 + side * L * 0.6 * sj + sway * 40 * sj
                    yy = y0 - L * (sj - 0.9 * sj * sj)
                    dab(img, xx, yy, 2.2 * (1 - sj) + 0.6, 1.2, 30 * side, dark * 255 * rng.uniform(0.8, 1.2))
            # 깃털 이삭: 끝에서 한쪽으로 늘어진 따뜻한 점 무더기
            x1, y1 = pts[-1]
            for j in range(16):
                a_ = rng.uniform(0, 1)
                xx = x1 + (lean + sway) * 25 * a_ + rng.normal(0, 3.5) + 10 * a_
                yy = y1 + 20 * a_ * a_ + rng.normal(0, 3)
                c = np.array([0.90, 0.62, 0.40]) * rng.uniform(0.6, 1.05)
                dab(img, xx, yy, rng.uniform(1.6, 2.8), 1.4, rng.uniform(0, 180), c * 255)

# ---------------------------------------------------------------- 4. 군무 — 접히는 리본 모형
N_BIRD = 9000
F = 1150.0          # 초점거리(px)
def flock_params(t):
    """이 컷에서 무리가 그리는 모양의 흐름: 고래(뭉친 덩어리) → 물결 → 뒤집히는 리본."""
    whale = 1 - sstep(0.6, 2.4, t)
    flip_front = -0.35 + 1.75 * sstep(1.6, 4.9, t)
    return whale, flip_front

def flock_positions(t, seed=7):
    rng = np.random.default_rng(seed)
    u = rng.random(N_BIRD).astype(np.float32)
    v = rng.normal(0, 0.36, N_BIRD).clip(-1.3, 1.3).astype(np.float32)
    nrm = rng.normal(0, 1, N_BIRD).astype(np.float32)
    strag = (rng.random(N_BIRD) < 0.06).astype(np.float32)   # 가장자리 낙오 점들
    ph = rng.uniform(0, 6.28, (N_BIRD, 3)).astype(np.float32)
    fr = rng.uniform(0.6, 1.4, (N_BIRD, 3)).astype(np.float32)
    whale, ff = flock_params(t)
    L = 560.0
    # 굵기: 고래는 앞이 두껍고 꼬리가 가늘다, 리본은 고르다
    prof_whale = (np.clip(np.sin(np.pi * np.clip(u * 1.15, 0, 1)), 0, 1) ** 0.7) * (1.25 - 0.9 * u)
    prof_rib = 0.40 + 0.20 * np.sin(np.pi * u)
    width = 150 * (whale * prof_whale + (1 - whale) * prof_rib)
    # 중심선
    xs = L * (u - 0.5) + 18 * t
    yc = (whale * (55 * np.sin(np.pi * u) - 70 * sstep(0.75, 1.0, u))
          + (1 - whale) * (48 * np.sin(2 * np.pi * (0.85 * u - 0.22 * t)) + 10))
    zc = 70 * np.sin(np.pi * u + 0.6 * t) * (1 - 0.5 * whale)
    # 비틀림: 앞전선이 지나간 부분은 띠가 180도 뒤집힘 → 옆면으로 설 때 짙은 선
    th = np.pi * sstep(ff - 0.22, ff + 0.22, u) + 0.35 + 0.25 * np.sin(2 * u + 0.7 * t)
    wv = width * v
    thick = 9 * nrm * (0.5 + whale)
    px = xs
    py = yc + wv * np.cos(th) - thick * np.sin(th)
    pz = zc + wv * np.sin(th) + thick * np.cos(th)
    # 개체마다 작은 맴돌기
    for k, arr in enumerate((px, py, pz)):
        arr += (4.0 + 14.0 * strag) * np.sin(fr[:, k] * 2.1 * t + ph[:, k])
    # 무리 전체 위치(카메라 기준)
    X = px - 60; Y = py + 120; Z = pz + 820
    # 뱅킹 물결: 오른쪽 끝에서 왼쪽으로 지나가는 짙은 물결(이웃 따라 전파)
    wave_u = 1.25 - 1.0 * sstep(0.2, 2.8, t)
    bank = np.exp(-((u - wave_u) / 0.05) ** 2)
    edge = np.abs(np.cos(th))  # 띠가 옆으로 설수록 날개 면이 덜 보임
    return X, Y, Z, bank, edge, ph[:, 0], u

DUCK_COLS = np.array([[0.13, 0.11, 0.27], [0.20, 0.13, 0.30], [0.10, 0.14, 0.24],
                      [0.22, 0.14, 0.18], [0.16, 0.16, 0.34]], np.float32)

def draw_flock(img, t, cam):
    X, Y, Z, bank, edge, ph, u = flock_positions(t)
    zoom, cx, cy = cam
    sx = cx + F * zoom * X / Z
    sy = cy - F * zoom * Y / Z
    order = np.argsort(-Z)
    rng = np.random.default_rng(99)
    cols = DUCK_COLS[rng.integers(0, len(DUCK_COLS), N_BIRD)] * rng.uniform(0.8, 1.25, (N_BIRD, 1))
    beat = 0.5 + 0.5 * np.sin(2 * np.pi * 7.5 * t + ph)       # 날갯짓
    size = (F * zoom * 1.45 / Z) * (1.0 + 0.9 * bank)              # 몸 크기(px)
    for i in order:
        x, y = sx[i], sy[i]
        if not (-8 < x < img.shape[1] + 8 and -8 < y < img.shape[0] + 8):
            continue
        s = size[i]
        rx = s * (0.75 + 0.55 * beat[i] * (0.4 + 0.6 * edge[i]))
        ry = s * (0.42 + 0.12 * bank[i])
        c = cols[i] * (1 - 0.35 * bank[i])
        dab(img, x, y, rx, ry, -8 + 30 * (u[i] - 0.5) * (1 - edge[i]), c * 255)

# ---------------------------------------------------------------- 5. 막내: 무리 바깥, 반 박 어긋난 날갯짓, 엷은 따뜻한 테
def draw_maknae(img, t, cam):
    zoom, cx, cy = cam
    x = W * (0.80 - 0.010 * t) + 10 * np.sin(1.7 * t)
    y = H * (0.575 + 0.010 * np.sin(1.1 * t + 0.4))
    # 무리 박자(7.5Hz)와 맞지 않는 날갯짓: 느리고 들쭉날쭉
    beat = 0.5 + 0.5 * np.sin(2 * np.pi * 5.1 * t + 1.3 * np.sin(2.3 * t))
    x = cx + (x - W / 2) * zoom; y = cy + (y - H / 2) * zoom
    rng = np.random.default_rng(int(t * FPS) // 2)   # 테의 점은 투스로 다시 찍음
    for k in range(14):        # 엷은 테: 따뜻한 작은 점 몇 개가 몸을 두름
        a = rng.uniform(0, 6.28); r = rng.uniform(6.0, 11.0) * zoom
        c = np.array([1.0, 0.93, 0.70]) * rng.uniform(0.9, 1.0)
        dab(img, x + r * np.cos(a), y + 0.7 * r * np.sin(a), 2.0, 1.6, 0, c * 255)
    s = 4.0 * zoom
    dab(img, x, y, s * (0.8 + 0.6 * beat), s * 0.5, 4, np.array([0.30, 0.18, 0.14]) * 255)

# ---------------------------------------------------------------- 6. 물 반짝임(투스)
def water_glints(img, t):
    rng = np.random.default_rng(1000 + int(t * FPS) // 2)
    h, w = img.shape[:2]
    n = 380
    y = rng.uniform(HZ * h + 2, 0.86 * h, n)
    spread = 0.03 + 0.25 * (y / h - HZ)
    x = (SUN[0] + rng.normal(0, 1, n) * spread) * w
    for xi, yi in zip(x, y):
        dab(img, xi, yi, rng.uniform(2, 4.5), 0.9, 0, np.array([1.0, 0.90, 0.62]) * 255 * rng.uniform(0.85, 1))

# ---------------------------------------------------------------- 7. 마감: 캔버스 결, 비네트
_GRAIN = None
def finish(img8):
    global _GRAIN
    if _GRAIN is None or _GRAIN.shape[:2] != img8.shape[:2]:
        h, w = img8.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        weave = 0.5 + 0.25 * np.sin(xx * 1.9) * np.sin(yy * 1.9) + 0.25 * fbm((h, w), 4, base=40)
        vig = 1 - 0.28 * (((xx / w - 0.5) ** 2 + (yy / h - 0.48) ** 2) * 2.2)
        _GRAIN = ((0.93 + 0.07 * weave) * vig)[..., None]
    return np.clip(img8.astype(np.float32) * _GRAIN, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- 프레임
BG_SCALE = 1.08
def camera(t):
    zoom = 1.0 + 0.03 * sstep(0, DUR, t)     # 아주 느린 밀기
    return zoom, W / 2, H / 2

def frame(t):
    bg = paint_background(BG_SCALE)
    zoom, cx, cy = camera(t)
    s = zoom / BG_SCALE
    bh, bw = bg.shape[:2]
    M = np.float32([[s, 0, cx - s * bw / 2], [0, s, cy - s * bh / 2]])
    img = cv2.warpAffine((bg * 255).astype(np.uint8), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    water_glints(img, t)
    draw_flock(img, t, (zoom, cx, cy))
    draw_maknae(img, t, (zoom, cx, cy))
    reeds(img, t)
    return finish(img)

def main():
    mode = sys.argv[1]
    if mode == 'still':
        for a in sys.argv[2:]:
            t = float(a)
            cv2.imwrite(os.path.join(HERE, f"still_{t:.1f}.png"), cv2.cvtColor(frame(t), cv2.COLOR_RGB2BGR))
            print('still', t)
    elif mode == 'clip':
        out = sys.argv[2]
        oh = int(sys.argv[sys.argv.index('--h') + 1]) if '--h' in sys.argv else 540
        ow = oh * 16 // 9
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                              '-s', f'{ow}x{oh}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '17',
                              '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        n = int(DUR * FPS)
        for i in range(n):
            f = frame(i / FPS)
            if oh != H:
                f = cv2.resize(f, (ow, oh), interpolation=cv2.INTER_AREA)
            p.stdin.write(f.tobytes())
            if i % 24 == 0: print('frame', i, '/', n, flush=True)
        p.stdin.close(); p.wait()

if __name__ == '__main__':
    main()
