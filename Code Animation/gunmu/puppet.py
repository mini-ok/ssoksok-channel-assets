"""〈군무〉 점 인형 — 오리(막내·어른 수컷)와 매.

점은 몸의 국소 좌표에 고정된다(프레임마다 새로 흩뿌리지 않음 → 끓지 않는다).
화면에서 점 간격이 늘 붓 크기(TARGET px) 근처가 되도록 상세도(LOD) 단계를 고른다.

국소 좌표: 몸길이 약 2.6(꼬리 −1.25 ~ 부리 1.9), 오른쪽(+x)이 앞, y는 아래가 +.
"""
import numpy as np, cv2
from paint import hexc, divide, dab, sstep

TARGET = 6.0                       # 화면에서 점 간격(px, 1080p 기준)
LODS = [0.42 * 0.72 ** k for k in range(10)]

def _inside(poly, pts):
    poly = np.asarray(poly, np.float32)
    return np.array([cv2.pointPolygonTest(poly, (float(x), float(y)), False) >= 0 for x, y in pts])

def _grid_in(poly, d, rng):
    poly = np.asarray(poly, np.float32)
    x0, y0 = poly.min(0); x1, y1 = poly.max(0)
    gx, gy = np.meshgrid(np.arange(x0, x1 + d, d), np.arange(y0, y1 + d, d))
    p = np.stack([gx.ravel(), gy.ravel()], 1)
    p = p + rng.uniform(-0.45, 0.45, p.shape) * d
    return p[_inside(poly, p)]

# ---------------------------------------------------------------- 색
PAL = {
    'adult': dict(back='#5f4a44', flank='#7d8196', breast='#c49a86', belly='#b8a898', wing='#6a625e',
                  spec='#2f7a5a', edge='#e8dcc0', face='#e7d49a', nape='#2c6e52', stripe='#1a1820', bill='#2a2a30'),
    'maknae': dict(back='#7a5236', flank='#8e6040', breast='#b58a62', belly='#c8a478', wing='#7a5a44',
                   spec='#4a6a4e', edge='#d8c0a0', face='#8a5c3c', nape='#6e4a32', stripe='#5a3a28', bill='#3a3030'),
}

class Duck:
    """kind: 'adult'(어른 수컷) | 'maknae'(첫 겨울 어린 새)"""
    def __init__(self, kind, seed=1):
        self.kind = kind; self.p = PAL[kind]; self.seed = seed
        self._c = {}

    # ---- 부위 모양
    BODY_FLY = [(-1.25, -0.02), (-0.9, -0.16), (-0.2, -0.22), (0.55, -0.20), (0.95, -0.14),
                (1.12, -0.10), (1.05, 0.04), (0.4, 0.20), (-0.4, 0.17), (-1.0, 0.07)]
    BODY_SIT = [(-1.05, -0.30), (-0.75, -0.48), (-0.1, -0.56), (0.5, -0.50), (0.88, -0.30),
                (0.98, -0.05), (0.85, 0.14), (0.3, 0.20), (-0.75, 0.18), (-1.0, 0.02)]
    HEAD = [(np.cos(a) * 0.23, np.sin(a) * 0.20) for a in np.linspace(0, 2 * np.pi, 20, endpoint=False)]
    BILL = [(0.16, -0.06), (0.50, 0.02), (0.50, 0.07), (0.16, 0.08)]

    def _col(self, part, lx, ly, rng):
        p = self.p
        if part in ('body_fly', 'body_sit'):
            top = ly < -0.05
            if self.kind == 'adult':
                if lx > 0.55: c = p['breast'] if not top else p['back']
                elif top: c = p['back']
                else: c = p['flank']
                if lx > 0.55 and not top and rng.random() < 0.25: c = '#5a4038'   # 가슴 반점
                if top and rng.random() < 0.15: c = p['edge']                       # 어깨깃 줄
            else:
                c = p['back'] if top else (p['belly'] if ly > 0.08 else p['flank'])
                if rng.random() < 0.2: c = '#5e3e2a'                                 # 얼룩
            return hexc(c)
        if part == 'head':
            if self.kind == 'adult':
                # 앞·아래 크림 얼굴 / 뒤·위 초록 반달 / 눈에서 턱으로 검은 줄
                c = p['face']
                if lx < -0.07 and ly > -0.14: c = p['nape']                     # 뒤쪽 초록 반달
                if ly < -0.12: c = '#3a2e2a'                                     # 짙은 정수리
                if abs(lx - 0.04 - 0.35 * ly) < 0.035 and ly > -0.06: c = p['stripe']   # 눈 밑 검은 줄
                if abs(lx + 0.07) < 0.02 and ly > -0.1: c = p['edge']           # 초록 테 흰 선
            else:
                c = p['face'] if ly > -0.08 else p['nape']
                if lx > 0.13 and abs(ly - 0.05) < 0.06: c = '#efe0c4'   # 부리 밑 흰 점(어린 새·암컷 표지)
            if abs(lx - 0.06) < 0.045 and abs(ly + 0.05) < 0.04: c = '#101014'  # 눈
            return hexc(c)
        if part == 'bill':
            return hexc(p['bill'])
        if part == 'neck':
            return hexc(p['nape'] if self.kind == 'adult' else p['face'])
        return hexc('#ff00ff')

    def _dots(self, part, k):
        key = (part, k)
        if key in self._c:
            return self._c[key]
        rng = np.random.default_rng(hash((self.seed, self.kind, part, k)) & 0xffffffff)
        d = LODS[k]
        if part == 'body_fly': pts = _grid_in(self.BODY_FLY, d, rng)
        elif part == 'body_sit': pts = _grid_in(self.BODY_SIT, d, rng)
        elif part == 'head': pts = _grid_in(self.HEAD, d * 0.8, rng)
        elif part == 'bill': pts = _grid_in(self.BILL, d * 0.6, rng)
        elif part == 'neck':   # 0..1 길이 방향, -1..1 폭
            n = max(2, int(0.6 / d)); m = max(1, int(0.34 / d))
            uu, vv = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m))
            pts = np.stack([uu.ravel(), vv.ravel()], 1) + rng.uniform(-0.3, 0.3, (n * m, 2)) * [1 / n, 1 / max(m, 1)]
        elif part in ('wing', 'wing_far'):
            n = max(3, int(1.5 / d)); m = max(2, int(0.45 / d))
            uu, vv = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m))
            pts = np.stack([uu.ravel(), vv.ravel()], 1) + rng.uniform(-0.4, 0.4, (n * m, 2)) * [1 / n, 1 / m]
            pts = np.clip(pts, 0, 1)
        if part in ('wing', 'wing_far'):
            cols = []
            for u, v in pts:
                if v > 0.72 and 0.05 < u < 0.45: c = self.p['spec']
                elif v > 0.9 and u < 0.5: c = self.p['edge']
                else: c = self.p['wing']
                cols.append(hexc(c))
            cols = np.array(cols)
        elif part == 'neck':
            cols = np.repeat(self._col('neck', 0, 0, rng)[None], len(pts), 0)
        else:
            cols = np.array([self._col(part, x, y, rng) for x, y in pts]) if len(pts) else np.zeros((0, 3))
        if len(pts):
            cols = divide(cols, rng, hue_j=10, sat_k=1.15, comp=0.02)
        rot = rng.uniform(0, 180, len(pts)); asp = rng.uniform(0.7, 1.0, len(pts)); sz = rng.uniform(0.85, 1.25, len(pts))
        self._c[key] = (pts.astype(np.float32), cols.astype(np.float32), rot, asp, sz)
        return self._c[key]

    @staticmethod
    def lod(scale):
        sp = np.array(LODS) * scale
        return int(np.argmin(np.abs(sp - TARGET)))

    # ---- 날개 자세: (u,v) → 국소 좌표. flap 0=위 1=아래
    @staticmethod
    def wing_xy(uv, flap, amp=1.0):
        u = uv[:, 0]; v = uv[:, 1]
        ty = (-1.35 + 2.2 * flap) * amp
        lead = np.array([[0.30, -0.16], [-0.05, ty * 0.45 - 0.08], [-0.75, ty * 0.92], [-1.35, ty * 1.05]])
        trail = np.array([[-0.30, -0.08], [-0.35, ty * 0.35], [-0.85, ty * 0.80], [-1.35, ty * 1.05]])
        def along(P, s):
            s = np.clip(s, 0, 0.9999) * 3; i = s.astype(int); f = (s - i)[:, None]
            return P[i] * (1 - f) + P[i + 1] * f
        return along(lead, u) * (1 - v[:, None]) + along(trail, u) * v[:, None]

    def _draw(self, img, pts, cols, rot, asp, sz, M, sp, light, alpha=1.0, under=None):
        if len(pts) == 0: return
        P = pts @ M[:, :2].T + M[:, 2]
        r = sp * 0.78
        cc = np.clip(cols * light, 0, 1) * 255
        if under is not None:
            cc = cc * alpha + np.asarray(under, np.float32) * (1 - alpha)
        h, w = img.shape[:2]
        for (x, y), c, a, s, e in zip(P, cc, rot, sz, asp):
            if -10 < x < w + 10 and -10 < y < h + 10:
                dab(img, x, y, r * s, r * s * e, a, c)

    @staticmethod
    def _M(x, y, scale, ang, flip):
        c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        return np.array([[scale * flip * c, -scale * s, x], [scale * flip * s, scale * c, y]], np.float32)

    def tiny(self, img, x, y, scale, flap, light, flip=1, ang=0):
        """아주 작을 때: 몸 점 하나 + 날개 획."""
        c = np.clip(hexc(self.p['back']) * light * 0.6, 0, 1) * 255
        dab(img, x, y, max(0.9, scale * 1.0), max(0.6, scale * 0.35), ang, c)
        wy = (-0.6 + 1.0 * flap) * scale
        dab(img, x - 0.2 * scale * flip, y + wy * 0.5, max(0.6, scale * 0.25), max(0.5, abs(wy) * 0.5 + 0.4), 90 + ang, c)

    def fly(self, img, x, y, scale, flap, ang=0.0, flip=1, light=1.0, head_ang=0.0):
        """옆에서 본 비행. scale = 국소 1단위의 px."""
        if scale * 2.6 < 9:
            return self.tiny(img, x, y, scale, flap, light, flip, ang)
        k = self.lod(scale); sp = LODS[k] * scale
        M = self._M(x, y, scale, ang, flip)
        light = np.asarray(light, np.float32)
        pts, cols, rot, asp, sz = self._dots('wing', k)            # 먼 쪽 날개(어둡게)
        self._draw(img, self.wing_xy(pts, np.clip(flap * 0.9 + 0.05, 0, 1), 0.7), cols, rot, asp, sz, M, sp, light * 0.62)
        self._draw(img, *self._dots('body_fly', k), M, sp, light)
        # 머리·부리: 목 끝에서 head_ang만큼 숙이거나 듦
        Mh = M @ np.array([[np.cos(np.radians(head_ang)), -np.sin(np.radians(head_ang)), 1.32],
                           [np.sin(np.radians(head_ang)), np.cos(np.radians(head_ang)), -0.20], [0, 0, 1]], np.float32)
        self._draw(img, *self._dots('bill', k), Mh, sp * 0.7, light)
        self._draw(img, *self._dots('head', k), Mh, sp * 0.85, light)
        pts, cols, rot, asp, sz = self._dots('wing', k)
        self._draw(img, self.wing_xy(pts, flap, 1.0), cols, rot, asp, sz, M, sp, light)

    def sit(self, img, x, y, scale, pose=1.0, flip=1, light=1.0, reflect=None, bob=0.0):
        """물 위에 앉은 자세. pose: 0 머리 묻고 잠 / 1 고개 듦 / 2 하늘을 올려다봄 / -1 땅을 쪼음.
        reflect: (waterline_y, 비침 세기) — 물에 비친 모습을 먼저 그린다."""
        if scale * 2.2 < 7:
            c = np.clip(hexc(self.p['back']) * np.asarray(light) * 0.6, 0, 1) * 255
            dab(img, x, y, max(0.8, scale * 1.0), max(0.6, scale * 0.4), 0, c)
            if pose > 0.5: dab(img, x + 0.8 * scale * flip, y - 0.5 * scale, max(0.5, scale * 0.25), max(0.6, scale * 0.35), 0, c)
            return
        k = self.lod(scale); sp = LODS[k] * scale
        light = np.asarray(light, np.float32)
        # 자세 보간: 머리 중심(국소), 머리 기울기(도)
        keys = {-1: ((1.15, 0.0), 60), 0: ((0.62, -0.52), 25), 1: ((1.0, -0.86), 0), 2: ((0.92, -0.92), -62)}
        lo = int(np.floor(np.clip(pose, -1, 1.999))); hi = lo + 1; f = np.clip(pose, -1, 2) - lo
        (ax, ay), aa = keys[lo]; (bx, by), ba = keys[min(hi, 2)]
        hx, hy, ha = ax + (bx - ax) * f, ay + (by - ay) * f, aa + (ba - aa) * f
        def draw_all(M, lt, alpha=1.0, under=None):
            self._draw(img, *self._dots('body_sit', k), M, sp, lt, alpha, under)
            # 목: (0.80,-0.16) → 머리 중심
            pts, cols, rot, asp, sz = self._dots('neck', k)
            base = np.array([0.78, -0.30]); tip = np.array([hx, hy])
            dirv = tip - base; L = np.linalg.norm(dirv) + 1e-6; nrm = np.array([-dirv[1], dirv[0]]) / L
            q = base[None] + pts[:, :1] * dirv[None] + pts[:, 1:2] * nrm[None] * 0.15
            self._draw(img, q.astype(np.float32), cols, rot, asp, sz, M, sp, lt, alpha, under)
            Mh = M @ np.array([[np.cos(np.radians(ha)), -np.sin(np.radians(ha)), hx],
                               [np.sin(np.radians(ha)), np.cos(np.radians(ha)), hy], [0, 0, 1]], np.float32)
            self._draw(img, *self._dots('bill', k), Mh, sp * 0.7, lt, alpha, under)
            self._draw(img, *self._dots('head', k), Mh, sp * 0.85, lt, alpha, under)
        if reflect is not None:
            wl, amt = reflect
            # 물에 비친 상: 수면선(국소 y=0.16) 기준으로 뒤집고, 물빛과 섞는다
            Mr = self._M(x, y, scale, 0, flip).copy()
            Mr[1, 1] *= -0.8; Mr[1, 2] = y + 0.16 * scale + 0.16 * scale * 0.8
            draw_all(Mr, light * 0.55, amt, under=None)
        M = self._M(x, y + bob * scale, scale, 0, flip)
        draw_all(M, light)


class Hawk:
    """매(송골매 실루엣). perch(앉음, 고개 돌림) / fly(날개 폄) / stoop(접고 내리꽂음)."""
    PAL = dict(back='#2c3042', hood='#15151d', chest='#7e7268', bar='#4a4450', cere='#e0b040', tail='#262a3a', cheek='#9a8c7c')
    BODY = [(-0.30, -0.58), (0.10, -0.64), (0.30, -0.46), (0.32, -0.10), (0.22, 0.30), (0.08, 0.60),
            (-0.12, 0.60), (-0.30, 0.20), (-0.36, -0.28)]
    WINGF = [(-0.34, -0.52), (-0.10, -0.50), (0.02, 0.10), (-0.02, 1.02), (-0.12, 1.04), (-0.30, 0.40), (-0.40, -0.20)]
    TAIL = [(-0.10, 0.55), (0.08, 0.55), (0.06, 0.98), (-0.08, 0.98)]
    HEAD = [(0.04 + np.cos(a) * 0.25, -0.84 + np.sin(a) * 0.22) for a in np.linspace(0, 2 * np.pi, 18, endpoint=False)]
    FLY_BODY = [(-0.9, 0.0), (-0.5, -0.12), (0.4, -0.12), (0.75, -0.06), (0.85, 0.02), (0.4, 0.12), (-0.5, 0.10)]

    def __init__(self, seed=3):
        self.seed = seed; self._c = {}

    def _dots(self, part, k):
        key = (part, k)
        if key in self._c: return self._c[key]
        rng = np.random.default_rng(hash((self.seed, part, k)) & 0xffffffff)
        d = LODS[k]
        poly = {'body': self.BODY, 'tail': self.TAIL, 'head': self.HEAD, 'fbody': self.FLY_BODY, 'wingf': self.WINGF}.get(part)
        if part == 'fwing':
            n = max(3, int(1.6 / d)); m = max(2, int(0.4 / d))
            uu, vv = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m))
            pts = np.clip(np.stack([uu.ravel(), vv.ravel()], 1) + rng.uniform(-0.4, 0.4, (n * m, 2)) * [1 / n, 1 / m], 0, 1)
        else:
            pts = _grid_in(poly, d * (0.8 if part == 'head' else 1.0), rng)
        P = self.PAL
        cols = []
        for x, y in pts:
            if part == 'body':
                c = P['back'] if x < -0.05 else P['chest']
                if c == P['chest'] and y > -0.35 and rng.random() < 0.35: c = P['bar']  # 가슴 가로 반점
            elif part == 'head':
                c = P['hood']
                if x > 0.02 and y > -0.80: c = P['cheek']                            # 뺨
                if abs(x - 0.11) < 0.04 and y > -0.86: c = P['hood']                 # 콧수염 무늬
                if abs(x - 0.14) < 0.035 and abs(y + 0.90) < 0.03: c = '#f0d060'     # 눈테
            elif part in ('tail', 'wingf'): c = P['tail'] if part == 'tail' else P['back']
            else: c = P['back']
            cols.append(hexc(c))
        cols = divide(np.array(cols) if cols else np.zeros((0, 3)), rng, hue_j=8, sat_k=1.1, comp=0.01) if len(pts) else np.zeros((0, 3))
        rot = rng.uniform(0, 180, len(pts)); asp = rng.uniform(0.7, 1.0, len(pts)); sz = rng.uniform(0.85, 1.25, len(pts))
        self._c[key] = (pts.astype(np.float32), np.asarray(cols, np.float32), rot, asp, sz)
        return self._c[key]

    def perch(self, img, x, y, scale, look=-1.0, light=1.0, crouch=0.0):
        """look: −1 왼쪽 옆모습 … 0 정면 … +1 오른쪽. (x,y)=발 위치."""
        k = Duck.lod(scale); sp = LODS[k] * scale; light = np.asarray(light, np.float32)
        M = Duck._M(x, y - 0.70 * scale + crouch * 0.1 * scale, scale, crouch * 25, -1)
        Duck._draw(None, img, *self._dots('tail', k), M, sp, light)
        Duck._draw(None, img, *self._dots('body', k), M, sp, light)
        Duck._draw(None, img, *self._dots('wingf', k), M, sp, light)
        # 머리: 가로 크기를 look으로 줄였다 뒤집어 고개 돌림을 만든다
        lx = look if abs(look) > 0.6 else 0.6 * np.sign(look if look != 0 else 1)
        Mh = M @ np.array([[-lx, 0, 0], [0, 1, 0], [0, 0, 1]], np.float32)
        Duck._draw(None, img, *self._dots('head', k), Mh, sp * 0.8, light)
        # 부리 끝(작은 노란 점 + 검은 갈고리)
        bx, by = (Mh @ np.array([0.30, -0.82, 1.0]))
        dab(img, bx, by, sp * 0.6, sp * 0.45, 0, np.clip(hexc(self.PAL['cere']) * light, 0, 1) * 255)
        # 발
        for dx in (-0.06, 0.06):
            fx, fy = M @ np.array([dx, 0.70, 1.0])
            dab(img, fx, fy, sp * 0.6, sp * 0.4, 0, np.clip(hexc(self.PAL['cere']) * light, 0, 1) * 255)

    FLY_BODY_B = [(0.95, 0.0), (0.75, -0.10), (0.2, -0.13), (-0.5, -0.09), (-0.62, -0.20), (-0.95, -0.18),
                  (-0.95, 0.18), (-0.62, 0.20), (-0.5, 0.09), (0.2, 0.13), (0.75, 0.10)]

    def fly(self, img, x, y, scale, flap, ang=0.0, flip=1, light=1.0, fold=0.0):
        """아래에서 본 비행 실루엣(머리가 +x). flap 0..1(날개 폭이 줄었다 늘었다), fold 1 = 접고 내리꽂음."""
        if scale * 2 < 8:
            c = np.clip(hexc(self.PAL['back']) * np.asarray(light) * 0.6, 0, 1) * 255
            sp_ = 1.0 - 0.7 * fold
            dab(img, x, y, max(1, scale * 0.8), max(0.6, scale * 0.18), ang, c)
            dab(img, x - 0.1 * scale, y, max(0.6, scale * 0.25), max(0.8, scale * 1.2 * sp_), ang, c)
            return
        k = Duck.lod(scale); sp = LODS[k] * scale; light = np.asarray(light, np.float32)
        M = Duck._M(x, y, scale, ang, flip)
        span = (0.55 + 0.45 * abs(np.cos(np.pi * flap))) * (1 - 0.72 * fold)
        sweep = 0.35 + 0.6 * fold
        if ('fbodyb', k) not in self._c:
            rng = np.random.default_rng(k + 5)
            pts = _grid_in(self.FLY_BODY_B, LODS[k], rng)
            cols = divide(np.repeat(hexc(self.PAL['back'])[None], len(pts), 0), rng, hue_j=8, sat_k=1.1, comp=0.01)
            self._c[('fbodyb', k)] = (pts.astype(np.float32), cols.astype(np.float32), rng.uniform(0, 180, len(pts)),
                                      rng.uniform(0.7, 1, len(pts)), rng.uniform(0.85, 1.25, len(pts)))
        pts, cols, rot, asp, sz = self._dots('fwing', k)
        for side in (-1, 1):
            u = pts[:, 0]; v = pts[:, 1]
            tip = np.array([-sweep, side * 1.35 * span])
            lead = np.stack([0.30 + (tip[0] - 0.30) * u, side * 0.10 + (tip[1] - side * 0.10) * u], 1)
            trail = np.stack([-0.30 + (tip[0] - 0.05 - (-0.30)) * u ** 0.7, side * 0.08 + (tip[1] - side * 0.08) * u ** 1.3], 1)
            q = (lead * (1 - v[:, None]) + trail * v[:, None]).astype(np.float32)
            Duck._draw(None, img, q, cols, rot, asp, sz, M, sp, light)
        Duck._draw(None, img, *self._c[('fbodyb', k)], M, sp, light)
