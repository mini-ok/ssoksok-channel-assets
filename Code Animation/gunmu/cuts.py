"""〈군무〉 컷 13개 + 제목. 각 함수는 컷 안 시간 lt(초)를 받아 1080p uint8 RGB 프레임을 돌려준다.
모든 프레임은 시간의 순수 함수다(씨앗 고정).
"""
import os, sys
import numpy as np, cv2
from paint import W, H, HERE, sstep, lerp, dab, hexc, add_glow, view_bg, BGS, finish
import bgs
from bgs import draw_lamppost, ARM_END
from puppet import Duck, Hawk
from flock import Cam, Ribbon, Raft, draw_birds, pitch_for_horizon, F, ADULTS
import props

FPS = 24
SHOTS = [  # (이름, 길이 초)
    ('C01', 9), ('C02', 8), ('C03', 9), ('C04', 6), ('C05', 12), ('C06', 8), ('C07', 8),
    ('C08', 7), ('C09', 10), ('C10', 6), ('C11', 14), ('C12', 12), ('C13', 15), ('T', 10)]
START = {}
_t = 0.0
for _n, _d in SHOTS:
    START[_n] = _t; _t += _d
TOTAL = _t
BPM = 90.0                    # 음악 박자 = 무리의 날갯짓 박자(소리)

MAK = Duck('maknae', 1)
HAWK = Hawk(3)
RIB = Ribbon(9000, 7)
RIB_S = Ribbon(1800, 8)       # 가장자리 근경용
RIB_G = Ribbon(1500, 9)       # 작은 떼(C9·C10)
RAFT = Raft(5200, 5)

L_SUN = np.array([1.0, 1.0, 1.0])
L_DUSK = np.array([0.80, 0.80, 0.95])
L_NIGHT = np.array([0.55, 0.60, 0.82])

def ease(x):
    return sstep(0, 1, x)

def bg_horizon(bgname, hz_frac, zoom=1.0, cy=0.5):
    bh = int(H * BGS)
    return H / 2 + (hz_frac - cy) * bh * zoom

def bgview(name, zoom=1.0, cx=0.5, cy=0.5):
    return view_bg(bgs.get(name), zoom, cx, cy)

def cam_for(hz_frac, zoom=1.0, cx=0.5, cy=0.5, pos=(0, 3, 0)):
    """배경 그림의 수평선과 맞는 3D 카메라."""
    bh, bw = int(H * BGS), int(W * BGS)
    pitch = np.arctan(((hz_frac - 0.5) * bh) / F)
    sh = (-(cx - 0.5) * bw * zoom, -(cy - 0.5) * bh * zoom)
    return Cam(pos=pos, pitch=pitch, zoom=zoom, shift=sh)

# ================================================================ C1 하구 원경 — 검은 섬이 실은 오리 떼
def C01(lt):
    z = 1.0 + 0.20 * ease(lt / 9.0)
    cx, cy = 0.5 + 0.06 * ease(lt / 9), 0.5 + 0.05 * ease(lt / 9)
    img = bgview('estuary_c1', z, cx, cy)
    cam = cam_for(0.715, z, cx, cy, pos=(0, 14.0, 0))
    props.glints(img, lt, 0.26 - (cx - 0.5) * 1.1, bg_horizon('', 0.715, z, cy), H * 0.85, n=260)
    X = RAFT.x * 0.9 + 40; Z = RAFT.z * 1.6 + 230; Y = 0.15 * np.sin(1.3 * lt + RAFT.ph)
    sx, sy, zc = cam.project(X, Y, Z)
    s = F * z * 0.55 / zc
    for i in np.argsort(-zc):
        c = RAFT.col[i] * 255
        dab(img, sx[i], sy[i] + s[i] * 0.5, s[i] * 0.9, s[i] * 0.25, 0, c * 0.6 + np.array([90, 60, 80]) * 0.4)  # 비침
        dab(img, sx[i], sy[i], s[i] * 0.85, s[i] * 0.38, 0, c)
    props.reeds(img, lt, light=1.0, cam=(z, -(cx - 0.5) * W * 0.4, 0))
    return img

# ================================================================ C2 수면 높이 — 모두 잘 때 막내만 하늘을 봄
C2_ADULTS = [  # (x, 수면선 y, 크기, 방향, 씨앗)
    (0.08, 0.60, 62, 1, 1), (0.27, 0.53, 44, 1, 2), (0.40, 0.49, 33, -1, 3), (0.63, 0.50, 36, 1, 4),
    (0.78, 0.55, 48, -1, 5), (0.94, 0.62, 70, -1, 6), (0.18, 0.47, 26, 1, 7), (0.70, 0.46, 24, 1, 8),
    (0.86, 0.47, 27, -1, 9), (0.33, 0.45, 20, -1, 10), (0.55, 0.45, 20, 1, 11), (0.03, 0.86, 120, 1, 12),
    (0.98, 0.90, 130, -1, 13)]
_AD = {s: Duck('adult', 20 + s) for *_, s in C2_ADULTS}

def _waterlevel_scene(lt, z=1.0, cx=0.5, cy=0.5):
    img = bgview('waterlevel', z, cx, cy)
    hz = bg_horizon('', 0.40, z, cy)
    props.glints(img, lt, 0.16, hz, H, n=320)
    # 먼 떼: 수평선 바로 아래 작은 점들(잠든 무리가 멀리까지 이어짐)
    rng = np.random.default_rng(31)
    for k in range(700):
        x = rng.uniform(-0.05, 1.05) * W; d = rng.random() ** 2
        y = hz + 6 + d * 40
        s = 1.2 + 3 * d
        dab(img, x + 2 * np.sin(lt + k), y, s * 1.2, s * 0.45, 0, np.array([45, 32, 55]) * rng.uniform(0.8, 1.2))
    return img, hz

def C02(lt):
    z = 1.0 + 0.04 * lt / 8
    img, hz = _waterlevel_scene(lt, z)
    def P(x, y):
        return W / 2 + (x * W - W / 2) * z, H / 2 + (y * H - H / 2) * z
    items = [(y, ('a', x, y, s, f, sd)) for x, y, s, f, sd in C2_ADULTS]
    items.append((0.58, ('m',)))
    for _, it in sorted(items):
        if it[0] == 'a':
            _, x, y, s, f, sd = it
            X, Y = P(x, y)
            _AD[sd].sit(img, X, Y, s * z, pose=0.0, flip=f, reflect=(Y, 0.5), bob=0.04 * np.sin(1.1 * lt + sd))
        else:
            # 막내: 처음엔 고개 들고 두리번(1) → 2.5초부터 하늘을 올려다봄(2)
            pose = 1.0 + ease((lt - 2.5) / 1.2) + 0.12 * np.sin(2.3 * lt) * (1 - ease((lt - 2.5) / 1.0))
            X, Y = P(0.52, 0.58)
            props.warm_halo(img, X + 20, Y - 40, 70, 0.35, lt)
            MAK.sit(img, X, Y, 80 * z, pose=pose, flip=1, reflect=(Y, 0.5), bob=0.03 * np.sin(1.3 * lt))
    return img

# ================================================================ C3 부감 — 고개 드는 물결 → 섬 전체가 날아오름
C3_MAK = None
def C03(lt):
    global C3_MAK
    img = bgview('highangle', 1.0)
    hz = bg_horizon('', 0.10)
    props.glints(img, lt, 0.20, hz, H * 0.5, n=200)
    cam = cam_for(0.10, 1.0, pos=(0, 38.0, 0))
    X = RAFT.x * 0.9; Z = RAFT.z * 2.2 + 120
    if C3_MAK is None:
        C3_MAK = int(np.argmin((X - 8) ** 2 + (Z - 118) ** 2))
    # 고개 드는 물결: 왼쪽 끝 → 오른쪽 끝 (0.6~3.2초)
    front = lerp(-70, 70, ease((lt - 0.6) / 2.6))
    up = (X < front + RAFT.jit * 20)
    # 날아오름: 물결이 지나간 순서대로(3.4초 시작), 개체마다 지연
    tk = 3.4 + (X + 70) / 140 * 1.6 + RAFT.lag
    a = np.clip(lt - tk, 0, None)
    alt = 9.0 * a ** 1.4
    Yw = alt; Zw = Z + 6 * a; Xw = X + 2.5 * a * np.sin(RAFT.ph)
    Yw[C3_MAK] = 0; Zw[C3_MAK] = Z[C3_MAK]; Xw[C3_MAK] = X[C3_MAK]
    sx, sy, zc = cam.project(Xw, Yw, Zw)
    # 물에 남은 그림자/비침
    sx0, sy0, zc0 = cam.project(X, np.zeros_like(X), Z)
    s0 = F * 0.55 / zc0
    flying = a > 0
    for i in np.argsort(-zc):
        s = F * 0.55 / zc[i]
        c = RAFT.col[i] * 255
        if not flying[i] or i == C3_MAK:
            dab(img, sx0[i], sy0[i], s0[i] * 0.9, s0[i] * 0.5, 0, c)
            if up[i] or i == C3_MAK:
                dab(img, sx0[i] + s0[i] * 0.55, sy0[i] - s0[i] * 0.35, s0[i] * 0.42, s0[i] * 0.38, 0, (236, 214, 160))  # 든 고개(크림빛 얼굴)
        else:
            fade = np.clip(1 - a[i] / 0.6, 0, 1)
            if fade > 0:
                props.ripple(img, sx0[i], sy0[i], s0[i] * (1 + 3 * (1 - fade)), 0.5 * fade)
            beat = 0.5 + 0.5 * np.sin(2 * np.pi * 9 * lt + RAFT.wph[i])
            dab(img, sx[i], sy[i], s * (0.8 + 1.1 * beat), s * 0.45, rng_ang(i), c * 0.8)
    if lt > 7.4:  # 혼자 남은 막내: 살짝 따뜻한 테
        props.warm_halo(img, sx0[C3_MAK], sy0[C3_MAK], 10, ease((lt - 7.4) / 1.0) * 0.8, lt)
    return img

def rng_ang(i):
    return ((i * 37) % 40) - 20

# ================================================================ C4 혼자 남음 → 깃털 → 허둥지둥 이륙
def C04(lt):
    img, hz = _waterlevel_scene(lt * 0 + 8.0 + lt)
    X0, Y0 = 0.50 * W, 0.62 * H
    # 깃털: 0.6~3.0초 하늘에서 흔들리며 내려와 옆에 앉음
    fy = lerp(-0.05, 0.615, ease((lt - 0.6) / 2.4)) * H
    fx = 0.60 * W + 40 * np.sin(2.6 * lt) * (1 - ease((lt - 2.6) / 0.4))
    landed = lt > 3.0
    if lt > 3.0:
        props.ripple(img, 0.60 * W, 0.618 * H, 8 + 70 * ease((lt - 3.0) / 1.5), 0.6 * (1 - ease((lt - 3.0) / 1.5)))
    if lt > 0.6:
        props.feather(img, fx, fy, 34, 15 * np.sin(3 * lt) if not landed else 4)
    if lt < 3.8:
        # 하늘을 보다가(2) → 고개 돌려 빈 물 위를 봄(1) → 깃털을 봄(0.6) — 빈 홀드
        pose = 2.0 - ease((lt - 0.2) / 0.5) * 1.0 - 0.4 * ease((lt - 2.4) / 0.6)
        MAK.sit(img, X0, Y0, 90, pose=pose, flip=1, reflect=(Y0, 0.5), bob=0.03 * np.sin(1.3 * lt))
        props.warm_halo(img, X0 + 30, Y0 - 50, 80, 0.3, lt)
    else:
        a = lt - 3.8
        # 서툰 이륙: 물을 차고 튀어 오름(빠르고 들쭉날쭉한 날갯짓), 오른쪽 위로 화면을 빠져나감
        x = X0 + 260 * a ** 1.6; y = Y0 - 40 - 300 * a ** 1.5 + 18 * np.sin(17 * a)
        flap = 0.5 + 0.5 * np.sin(2 * np.pi * 7.0 * a + 1.4 * np.sin(11 * a))
        rng = np.random.default_rng(int(a * FPS))
        for k in range(int(40 * np.clip(1 - a / 1.2, 0, 1))):    # 물보라
            dab(img, X0 + rng.normal(0, 40), Y0 - abs(rng.normal(0, 30)) * (1 + 3 * a), 2.4, 2.0, 0, (235, 228, 220))
        props.ripple(img, X0, Y0 + 4, 20 + 120 * a, 0.7 * np.clip(1 - a / 1.6, 0, 1))
        MAK.fly(img, x, y, 80, flap, ang=-18 + 6 * np.sin(9 * a), flip=1)
    return img

# ================================================================ C5 노을 앞 군무 — 고래 → 파도 → 뒤집히는 리본
def maknae_far(img, t, x, y, scale=4.0, halo=1.0, hz=5.1):
    beat = 0.5 + 0.5 * np.sin(2 * np.pi * hz * t + 1.3 * np.sin(2.3 * t))
    props.warm_halo(img, x, y, 9, halo, t)
    MAK.fly(img, x, y, scale, beat, ang=4, flip=-1)

def C05(lt):
    z = 1.0 + 0.05 * ease(lt / 12)
    img = bgview('estuary_c5', z)
    cam = cam_for(0.715, z, pos=(0, 3.0, 0))
    props.glints(img, lt, 0.24, bg_horizon('', 0.715, z), H * 0.85)
    T = lt * 5.0 / 12.0 * 1.6       # 테스트의 5초 흐름을 12초에 펼침
    X, Y, Z, bank, edge = RIB.state(T, whale=1 - sstep(0.6, 3.2, T), flip_front=-0.35 + 1.75 * sstep(2.6, 7.6, T),
                                    wave_u=1.25 - 1.0 * sstep(0.4, 4.0, T), center=(-60, 120 - 2, 820), drift=(12, 0, 0))
    # 3D 카메라 기준(테스트와 같은 투영)
    draw_birds(img, Cam(pos=(0, 0, 0), zoom=z), X, Y, Z, lt, RIB.col, RIB.wph, bank, edge, heading=1)
    mx = (0.80 - 0.010 * lt / 2.4) * W + 10 * np.sin(1.7 * lt)
    my = (0.575 + 0.010 * np.sin(1.1 * lt + 0.4)) * H
    maknae_far(img, lt, W / 2 + (mx - W / 2) * z, H / 2 + (my - H / 2) * z)
    props.reeds(img, lt, light=1.0, cam=(z, 0, 0))
    return img

# ================================================================ C6 무리 가장자리 — 들어가려다 두 번 튕겨 나옴
def C06(lt):
    img = bgview('skymid', 1.0 + 0.03 * lt / 8)
    X, Y, Z, bank, edge = RIB_S.state(lt * 0.8 + 2, L=1300, width=220, whale=0, flip_front=0.2 + 0.08 * lt,
                                      wave_u=9, center=(60, 30, 400), drift=(-30, 0, 0), wobble=1.4, tw=0.9)
    cam = Cam(pos=(0, 0, 0))
    sx, sy, zc = cam.project(X, Y, Z)
    # 막내 경로(화면): 두 번 시도. 각 시도 = 들어감 → 엉뚱하게 돎 → 부딪침 → 튕겨 나옴
    def path(a):
        if a < 4.0:
            k = a / 4.0
        else:
            k = (a - 4.0) / 4.0
        inx = lerp(0.86, 0.60, ease(k / 0.45)) ; iny = lerp(0.84, 0.52, ease(k / 0.45))
        out = ease((k - 0.55) / 0.45)
        x = inx + 0.10 * out + 0.03 * np.sin(14 * k) * sstep(0.45, 0.55, k)
        y = iny + 0.30 * out
        ang = -25 + 50 * sstep(0.35, 0.55, k) - 40 * out
        return x * W, y * H, ang
    mx, my, mang = path(lt)
    k = (lt % 4.0) / 4.0
    bump = np.exp(-((k - 0.5) / 0.04) ** 2)
    # 막내 근처의 오리들이 비켜남(구멍) + 부딪칠 때 깃털 점
    d = np.hypot(sx - mx, sy - my)
    skip = d < 70 * (0.3 + 0.7 * sstep(0.4, 0.6, k))
    draw_birds(img, cam, X, Y, Z, lt, RIB_S.col, RIB_S.wph, bank, edge, heading=-1, max_puppets=90, skip=skip)
    if bump > 0.05:
        rng = np.random.default_rng(int(lt * 10))
        for j in range(int(14 * bump)):
            props.feather(img, mx + rng.normal(0, 40), my + rng.normal(0, 30), 12, rng.uniform(0, 180))
    flap = 0.5 + 0.5 * np.sin(2 * np.pi * 5.1 * lt + 1.3 * np.sin(2.3 * lt))   # 무리와 어긋난 박자
    props.warm_halo(img, mx, my, 50, 0.6, lt)
    MAK.fly(img, mx, my, 34, flap, ang=mang, flip=-1)
    return img

# ================================================================ C7 떼가 흩어짐 — 막내 혼자 하늘 가운데
SPLIT_DIRS = [(-260, -20, 140), (-140, -150, -80), (-50, -60, 220), (70, -190, -120), (190, -30, 60), (300, -120, -60)]
def C07(lt):
    img = bgview('duskwide', 1.0)
    k = ease((lt - 0.8) / 6.5)
    X, Y, Z, bank, edge = RIB.state(8 + lt * 0.5, whale=0, flip_front=1.2, center=(0, 160, 900), drift=(0, 0, 0),
                                    split=k, split_dirs=SPLIT_DIRS, contract=k)
    draw_birds(img, Cam(), X, Y, Z, lt, RIB.col, RIB.wph, bank, edge, light=0.85)
    maknae_far(img, lt, 0.47 * W + 6 * np.sin(1.3 * lt), 0.36 * H + 4 * np.sin(2.1 * lt), scale=4.2, halo=1.0)
    return img

# ================================================================ C8 가로등 위의 매 — 고개가 돌아 한 점에 멈춤 → 날아오름
def C08(lt):
    z = 1.0 + 0.06 * ease(lt / 7)
    img = bgview('dam', z)
    cam = (z, 0.5, 0.5)
    draw_lamppost(img, 1.0, cam)
    fx = W / 2 + (ARM_END[0] * W - W / 2) * z
    fy = H / 2 + ((ARM_END[1] - 0.004) * H - H / 2) * z
    look = 1.0 - 2.0 * ease((lt - 1.2) / 2.8)            # 오른쪽 → 천천히 왼쪽 하늘
    if lt < 5.4:
        crouch = ease((lt - 4.6) / 0.8)
        HAWK.perch(img, fx, fy, 200 * z, look=look, light=L_DUSK * 1.15, crouch=crouch)
    else:
        a = lt - 5.4
        x = fx - 600 * a ** 1.3; y = fy - 220 - 200 * a ** 1.2
        HAWK.fly(img, x, y, 150 * z, 0.5 + 0.5 * np.sin(2 * np.pi * 4 * a), ang=200 - 20 * a, light=L_DUSK)
    # 멀리 하늘의 한 점(막내)
    props.warm_halo(img, 0.17 * W, 0.22 * H, 8, 0.8 * ease((lt - 3.0) / 1.0), lt)
    MAK.fly(img, 0.17 * W + 3 * np.sin(2 * lt), 0.22 * H, 3.2, 0.5 + 0.5 * np.sin(2 * np.pi * 5.1 * lt), flip=-1)
    return img

# ================================================================ C9 추적 — 떼로 날아가지만 매 그림자가 스칠 때마다 밀려남
PASSES = [2.0, 5.0, 7.6]
def C09(lt):
    img = view_bg(bgs.get('skydusk_wide'), 1.0, cx=lerp(0.25, 0.70, lt / 10), cy=0.5)
    push = sum(ease((lt - p) / 0.9) for p in PASSES)
    gx = 0.66 * W + 40 * push; gy = 0.50 * H - 30 * push
    wave = max((np.exp(-((lt - p - 0.4) / 0.5) ** 2) for p in PASSES))
    wu = 1.3 - 1.6 * max((ease((lt - p) / 0.9) * (lt < p + 1.2) for p in PASSES))
    X, Y, Z, bank, edge = RIB_G.state(lt, L=380, width=150, whale=0.3, flip_front=0.4 + 0.3 * np.sin(0.5 * lt),
                                      wave_u=wu, center=(0, 0, 520), drift=(0, 0, 0), wobble=1.2 + 0.8 * wave)
    cam = Cam(pos=(0, 0, 0), shift=(gx - W / 2, gy - H / 2))
    draw_birds(img, cam, X, Y, Z, lt, RIB_G.col * 0.7, RIB_G.wph, bank, edge, light=L_DUSK, heading=1, size=1.8)
    # 매: 떼 위를 가로질러 지나감(작은 실루엣)
    for p in PASSES:
        a = lt - p
        if -0.3 < a < 1.3:
            HAWK.fly(img, gx - 500 + 900 * (a + 0.3) / 1.6, gy - 160 + 120 * np.sin(a * 2), 26, 0.3 + 0.3 * np.sin(20 * a),
                     ang=10, light=L_DUSK)
    # 막내: 필사적으로 따라가지만, 지날 때마다 거리가 벌어짐
    mx = 0.28 * W + 60 * np.sin(0.6 * lt) - 40 * push
    my = 0.66 * H + 30 * push + 10 * np.sin(3.1 * lt)
    flap = 0.5 + 0.5 * np.sin(2 * np.pi * 6.5 * lt + 1.5 * np.sin(2.7 * lt))
    props.warm_halo(img, mx, my, 60, 0.6, lt)
    MAK.fly(img, mx, my, 44, flap, ang=-10 + 8 * np.sin(2 * lt), flip=1, light=L_DUSK)
    return img

# ================================================================ C10 최저점 — 솟구친 매가 멈춤, 막내는 무늬를 올려다보며 얼어붙음
def C10(lt):
    z = 1.0 + 0.05 * ease(lt / 6)
    img = bgview('lowup', z)
    X, Y, Z, bank, edge = RIB_G.state(12 + lt * 0.4, L=420, width=160, whale=0.2, flip_front=0.6, center=(0, 0, 900))
    draw_birds(img, Cam(shift=(80, -190)), X, Y, Z, lt, RIB_G.col * 0.6, RIB_G.wph, bank, edge, light=L_DUSK * 0.9, size=1.8)
    hy = 0.16 * H + 6 * np.sin(1.5 * lt)
    HAWK.fly(img, 0.55 * W, hy, 62, 0.35 + 0.05 * np.sin(6 * lt), ang=-90, light=L_DUSK * 0.8)
    tremble = 1.5 * np.sin(31 * lt)
    MAK.fly(img, 0.46 * W + tremble, 0.80 * H, 120 * z, 0.32, ang=-14, flip=1, light=L_DUSK, head_ang=-38)
    props.warm_halo(img, 0.50 * W, 0.78 * H, 140, 0.5, lt)
    return img

# ================================================================ C11 일곱 마리 — 빛줄기, 박자가 맞음, 매가 빈 곳을 가름
NEIGH = [(0.30, 0.30, 0.62), (0.62, 0.24, 0.55), (0.80, 0.42, 0.68), (0.76, 0.75, 0.74),
         (0.47, 0.84, 0.70), (0.20, 0.70, 0.64), (0.13, 0.44, 0.56)]
NEIGH_D = [Duck('adult', 40 + i) for i in range(7)]
CLOUD = np.random.default_rng(12)
CL_X = CLOUD.uniform(-0.1, 1.1, 900); CL_Y = CLOUD.uniform(-0.1, 1.1, 900); CL_Z = CLOUD.uniform(3, 30, 900)
CL_P = CLOUD.uniform(0, 6.28, 900)

def interior(lt, img, maknae_xy, scale_m=120, bank_shift=None, hole=None, light=L_DUSK, sync=0.0, head=0.0,
             threads=None, halo=1.0, glowk=1.0, nscale=1.0, drift=(0, 0)):
    """떼 안쪽 장면 공통(C11·C12 앞부분)."""
    # 먼 떼(배경 점들): 화면 전체를 천천히 흐름
    for x, y, zz, p in zip(CL_X, CL_Y, CL_Z, CL_P):
        xx = ((x - 0.02 * lt * (30 / zz)) % 1.2 - 0.1) * W + drift[0] * (8 / zz)
        yy = (y + 0.01 * np.sin(0.7 * lt + p)) * H + drift[1] * (8 / zz)
        if hole is not None:
            hx, hy, hr = hole
            d = np.hypot(xx - hx, yy - hy)
            if d < hr * 1.4:
                k = (hr * 1.4 - d) / (hr * 1.4)
                xx += (xx - hx) / (d + 1) * hr * 0.8 * k; yy += (yy - hy) / (d + 1) * hr * 0.8 * k
        s = 34 / zz
        beat = 0.5 + 0.5 * np.sin(2 * np.pi * 1.5 * lt + p)
        dab(img, xx, yy, s * (1.0 + 0.4 * beat), s * 0.45, -6, np.clip(np.array([0.16, 0.13, 0.28]) * light * 1.2, 0, 1) * 255)
    glow = np.zeros((H, W), np.float32)
    mx, my = maknae_xy
    pos = []
    for i, (nx, ny, s) in enumerate(NEIGH):
        x = nx * W + 6 * np.sin(0.9 * lt + i) + drift[0]; y = ny * H + 5 * np.sin(1.1 * lt + 2 * i) + drift[1]
        if bank_shift is not None:
            x += bank_shift[0]; y += bank_shift[1]
        if hole is not None:
            hx, hy, hr = hole
            d = np.hypot(x - hx, y - hy)
            if d < hr * 1.6:
                k = (hr * 1.6 - d) / (hr * 1.6)
                x += (x - hx) / (d + 1) * hr * 0.6 * k; y += (y - hy) / (d + 1) * hr * 0.6 * k
        pos.append((x, y, s))
    if threads is not None:
        for i, (x, y, s) in enumerate(pos):
            props.thread(img, glow, (mx, my), (x + 40 * s, y - 10), threads[i])
        img[:] = props.apply_glow(img, glow, k=glowk)
    beat_nb = 1.5   # 이웃의 날갯짓(초당) — 음악 박자(90 BPM)
    for i, (x, y, s) in enumerate(pos):
        ph = 0.0 + 0.15 * i
        flap = 0.5 + 0.5 * np.sin(2 * np.pi * beat_nb * lt + ph)
        ang = -4 + (bank_shift[2] if bank_shift is not None else 0)
        NEIGH_D[i].fly(img, x, y, 75 * s * nscale, flap, ang=ang, light=light)
    # 막내: 어긋난 박자 → sync만큼 이웃 박자로
    own = 0.5 + 0.5 * np.sin(2 * np.pi * 2.05 * lt + 1.3 * np.sin(2.3 * lt))
    nb = 0.5 + 0.5 * np.sin(2 * np.pi * beat_nb * lt)
    flap = own * (1 - sync) + nb * sync
    props.warm_halo(img, mx, my, 130 * scale_m / 120, halo * 0.8, lt)
    ang = -4 + (bank_shift[2] if bank_shift is not None else 0)
    MAK.fly(img, mx, my, scale_m, flap, ang=ang, light=light * (1.05, 1.0, 0.95), head_ang=head)
    return img, pos

def C11(lt):
    img = bgview('skydusk', 1.0 + 0.02 * lt / 14)
    head = lerp(-32, 0, ease((lt - 1.6) / 1.2))                  # 하늘 → 곁의 한 마리
    thr = [ease((lt - (3.0 + 0.5 * i)) / 0.6) for i in range(7)]
    sync = ease((lt - 6.3) / 2.0)
    # 매의 내리꽂기: 8.8~10.4초, 오른쪽 위 → 왼쪽 아래(가운데 빈 곳을 지남)
    ha = (lt - 8.8) / 1.6
    hx = lerp(1.15, -0.2, ha) * W; hy = lerp(-0.25, 1.2, ha) * H
    # 모두 함께 기울어 비켜남(뱅킹) + 구멍
    bk = np.exp(-((lt - 9.5) / 0.9) ** 2)
    shift = (60 * bk, -50 * bk, -22 * bk)
    hole = (lerp(0.75, 0.25, ha) * W, lerp(0.05, 0.95, ha) * H, 260 * bk) if 8.3 < lt < 11.5 else None
    mx = 0.50 * W + shift[0]; my = 0.53 * H + shift[1]
    if hole is not None:  # 막내도 이웃과 같이 비켜남
        d = np.hypot(mx - hole[0], my - hole[1])
        if d < hole[2] * 1.6:
            k = (hole[2] * 1.6 - d) / (hole[2] * 1.6)
            mx += (mx - hole[0]) / (d + 1) * hole[2] * 0.6 * k; my += (my - hole[1]) / (d + 1) * hole[2] * 0.6 * k
    light = L_DUSK * (1 - 0.25 * bk)        # 검은 물결이 지나감
    img, pos = interior(lt, img, (mx, my), 120, bank_shift=shift, hole=hole, light=light, sync=sync, head=head,
                        threads=thr, glowk=1.0 + 0.4 * ease((lt - 11) / 2))
    if -0.1 < ha < 1.1:
        HAWK.fly(img, hx, hy, 210, 0.5, ang=118, fold=1.0, light=L_DUSK * 0.7)
        # 지나간 자리의 바람 자국(옅은 점 꼬리)
        for k in range(16):
            b = ha - k * 0.02
            dab(img, lerp(1.15, -0.2, b) * W, lerp(-0.25, 1.2, b) * H, 6, 2, 118, (70, 60, 100))
    return img

# ================================================================ C12 빛줄기가 사라지고, 카메라가 그를 놓침 → 물러나며 거대한 무늬
HERO_Z0 = 7.5
def C12(lt):
    img = bgview('lastglow', 1.0)
    thr = 1 - ease(lt / 1.5)
    halo = 1 - ease((lt - 1.0) / 1.5)
    pull = ease((lt - 4.6) / 7.0)
    if lt < 4.6:
        # 떼 안: 빛줄기·테가 사라지고, 카메라가 천천히 좌우로 그를 찾는다(그는 이웃들과 똑같이 움직임)
        search = 120 * np.sin(1.2 * (lt - 2.2)) * sstep(2.2, 3.0, lt)
        img, _ = interior(11 + lt, img, (0.50 * W - search, 0.53 * H), 120, light=L_DUSK, sync=1.0,
                          threads=[thr] * 7, halo=halo, drift=(-search, 0))
        return img
    # 물러나기: 카메라가 떼 안에서 뒤로 빠지며, 나뉜 떼들이 하나로 합쳐 큰 무늬
    camz = lerp(1000 - 60, 0, pull)
    cam = Cam(pos=(0, 150, camz))
    k = 1 - ease((lt - 5.0) / 6.5)
    X, Y, Z, bank, edge = RIB.state(14 + lt * 0.6, whale=0.2, flip_front=0.3 + 0.08 * lt, center=(0, 150, 1000),
                                    drift=(0, 0, 0), split=k * 0.6, split_dirs=SPLIT_DIRS, contract=k * 0.6)
    draw_birds(img, cam, X, Y, Z, lt, RIB.col, RIB.wph, bank, edge, light=L_DUSK, max_puppets=40)
    # 막내와 일곱 이웃: 떼 안의 한 자리(카메라가 물러나면 다른 점들과 구별되지 않는다)
    hx = np.array([0.0] + [(nx - 0.5) * 9 for nx, ny, s in NEIGH]); hy = np.array([0.0] + [-(ny - 0.53) * 5 for nx, ny, s in NEIGH])
    HX = hx; HY = 150 + hy; HZ = 1000 - 60 + HERO_Z0 + np.array([0] + [2.0 / s for *_, s in NEIGH])
    sx, sy, zc = cam.project(HX, HY, HZ)
    for i in range(7, -1, -1):
        sc = F * 1.45 / zc[i] / 2
        if zc[i] <= 1: continue
        flap = 0.5 + 0.5 * np.sin(2 * np.pi * 1.5 * lt + 0.15 * i)
        (MAK if i == 0 else NEIGH_D[i - 1]).fly(img, sx[i], sy[i], sc, flap, ang=-4, light=L_DUSK)
    return img

# ================================================================ C13 달밤의 논 — 한 마리가 고개를 들어 하늘을 봄 → 다시 숙임
FIELD = np.random.default_rng(44)
FN = 2600
FX = FIELD.uniform(-60, 60, FN); FZ = 12 + FIELD.random(FN) ** 0.7 * 240
FP = FIELD.uniform(0, 6.28, FN); FF = FIELD.integers(0, 2, FN) * 2 - 1
FIELD_D = [Duck('adult', 60 + i) for i in range(4)] + [Duck('maknae', 70 + i) for i in range(2)]
HERO13 = (-0.4, 10.5)
def C13(lt):
    z = 1.6 - 0.6 * ease((lt - 1.0) / 13.0)
    img = bgview('paddy', z)
    cam = cam_for(0.40, z, pos=(0, 2.5, 0))
    near = [(-2.2, 12.0, 0.4, 1, 1), (1.4, 11.5, 1.9, -1, 2), (0.5, 15.5, 3.1, 1, 3), (-3.0, 15.0, 4.4, -1, 4), (2.8, 10.0, 5.0, -1, 5), (-1.2, 18.0, 2.2, 1, 6)]
    pts = list(zip(FX, FZ, FP, FF, range(FN))) + near + [(HERO13[0], HERO13[1], 0.0, 1, -1)]
    X = np.array([p[0] for p in pts]); Z = np.array([p[1] for p in pts])
    sx, sy, zc = cam.project(X, np.zeros_like(X), Z)
    for j in np.argsort(-zc):
        x, zz, ph, fl, idx = pts[j]
        sc = F * z * 0.40 / zc[j]
        peck = 0.5 + 0.5 * np.sin(1.7 * lt + ph)
        pose = -1.0 + 0.6 * (peck > 0.85)          # 대부분 고개 숙여 낟알을 쪼고, 가끔 듦
        if idx == -1:
            up = ease((lt - 4.0) / 1.4) * (1 - ease((lt - 9.0) / 1.4))
            pose = -1.0 + 3.0 * up                     # −1 쪼기 → 2 하늘
            MAK.sit(img, sx[j], sy[j], sc * 1.0, pose=pose, flip=1, light=L_NIGHT * 1.25)
            props.add_glow(img, sx[j], sy[j] - sc * 0.5, sc * 1.2, (0.8, 0.85, 1.0), 0.12 * up)
        else:
            FIELD_D[idx % 6].sit(img, sx[j], sy[j], sc, pose=pose, flip=fl, light=L_NIGHT)
    return img

# ================================================================ 제목
TITLE_CACHE = {}
def _title_mask():
    if 'm' in TITLE_CACHE: return TITLE_CACHE['m']
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 170)
    f2 = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 46)
    t1 = '군무 群舞'; t2 = 'M U R M U R A T I O N'
    w1 = d.textlength(t1, font=f1); w2 = d.textlength(t2, font=f2)
    d.text(((W - w1) / 2, H * 0.36), t1, font=f1, fill=255)
    d.text(((W - w2) / 2, H * 0.58), t2, font=f2, fill=255)
    m = np.asarray(im, np.float32) / 255
    rng = np.random.default_rng(9)
    ys, xs = np.nonzero(m > 0.5)
    sel = rng.random(len(xs)) < 0.05
    TITLE_CACHE['m'] = (xs[sel], ys[sel], rng.uniform(0, 6.28, sel.sum()), rng.uniform(-1, 1, (sel.sum(), 2)))
    return TITLE_CACHE['m']

def T(lt):
    img = bgview('night', 1.0)
    xs, ys, ph, off = _title_mask()
    # 제목 글자도 점으로: 흩어진 점들이 모여 글자가 된다(무리처럼)
    k = ease((lt - 0.3) / 2.6)
    rng = np.random.default_rng(3)
    for x, y, p, o in zip(xs, ys, ph, off):
        sx = x + o[0] * 900 * (1 - k) + 30 * np.sin(p + lt) * (1 - k)
        sy = y + o[1] * 500 * (1 - k)
        c = np.array([236, 226, 200]) * (0.75 + 0.25 * np.sin(p * 3))
        dab(img, sx, sy, 3.2, 2.6, p * 30, c)
    if lt > 3.6:
        from importlib import util
        spec = util.spec_from_file_location('credit', os.path.join(HERE, '..', '_shared', 'credit_overlay.py'))
        cr = util.module_from_spec(spec); spec.loader.exec_module(cr)
        f = cr.apply(img.astype(np.float32) / 255, lt - 3.6, side='right', bottom=120)
        img = (f * 255).astype(np.uint8)
    return img

FUN = {n: globals()[n] for n, _ in SHOTS}

def frame(t):
    """전체 시간 t의 프레임(마감 포함)."""
    for n, d in SHOTS:
        if t < START[n] + d or n == 'T':
            lt = t - START[n]
            img = FUN[n](lt)
            fade = 1.0
            if n == 'C12': fade = 1 - 0.85 * ease((lt - (d - 0.4)) / 0.4)
            if n == 'C13': fade = 0.15 + 0.85 * ease(lt / 0.5)
            if n == 'T': fade = ease(lt / 0.8) * (1 - ease((lt - (d - 1.2)) / 1.2))
            out = finish(img)
            if fade < 1: out = (out.astype(np.float32) * fade).astype(np.uint8)
            return out
