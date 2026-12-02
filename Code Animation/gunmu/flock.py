"""〈군무〉 무리 — 카메라, 접히는 리본(군무), 물 위의 떼(뗏목), 떼 나눔·합침.

큰 무늬는 '휘고 비틀리는 띠' 위에 오리를 흩뿌려 만든다. 띠가 시선과 나란히 설 때 짙은 접힘 선이 생긴다.
뱅킹 물결(검은 물결)은 이웃에서 이웃으로 번지는 앞전선으로 둔다.
"""
import numpy as np
from paint import W, H, sstep, dab, hexc
from puppet import Duck

F = 1150.0

class Cam:
    """핀홀 카메라. pos(x,y,z), pitch(+면 위를 봄, 라디안), zoom(초점거리 배율), shift(px, 화면 이동)."""
    def __init__(self, pos=(0, 0, 0), pitch=0.0, zoom=1.0, shift=(0, 0), roll=0.0):
        self.pos = np.asarray(pos, np.float64); self.pitch = pitch; self.zoom = zoom
        self.shift = shift; self.roll = roll

    def project(self, X, Y, Z):
        d = np.stack([X - self.pos[0], Y - self.pos[1], Z - self.pos[2]], -1)
        p = self.pitch
        up = np.array([0, np.cos(p), -np.sin(p)]); fw = np.array([0, np.sin(p), np.cos(p)])
        xc = d[..., 0]; yc = d @ up; zc = d @ fw
        zc = np.where(zc < 1e-3, 1e-3, zc)
        f = F * self.zoom
        sx = f * xc / zc; sy = -f * yc / zc
        if self.roll:
            c, s = np.cos(self.roll), np.sin(self.roll)
            sx, sy = c * sx - s * sy, s * sx + c * sy
        return W / 2 + sx + self.shift[0], H / 2 + sy + self.shift[1], zc

def pitch_for_horizon(screen_y, zoom=1.0):
    return np.arctan((H / 2 - screen_y) / (F * zoom))

# ---------------------------------------------------------------- 리본(군무)
class Ribbon:
    def __init__(self, n=9000, seed=7):
        rng = np.random.default_rng(seed)
        self.n = n
        self.u = rng.random(n)
        self.v = rng.normal(0, 0.36, n).clip(-1.3, 1.3)
        self.nrm = rng.normal(0, 1, n)
        self.strag = (rng.random(n) < 0.06).astype(np.float64)
        self.ph = rng.uniform(0, 6.28, (n, 3)); self.fr = rng.uniform(0.6, 1.4, (n, 3))
        self.wph = rng.uniform(0, 6.28, n)
        cols = np.array([[0.13, 0.11, 0.27], [0.20, 0.13, 0.30], [0.10, 0.14, 0.24], [0.22, 0.14, 0.18], [0.16, 0.16, 0.34]])
        self.col = cols[rng.integers(0, 5, n)] * rng.uniform(0.8, 1.25, (n, 1))
        self.group = np.minimum((np.clip(self.u + rng.normal(0, 0.05, n), 0, 0.999) * 6).astype(int), 5)
        self.jit = rng.normal(0, 1, (n, 3))

    def state(self, t, center=(-60, 120, 820), L=560, width=150, whale=0.0, flip_front=-1.0, wave_u=9.0,
              drift=(18, 0, 0), wobble=1.0, split=0.0, split_dirs=None, contract=0.0, tw=0.35):
        u, v = self.u, self.v
        prof_whale = (np.clip(np.sin(np.pi * np.clip(u * 1.15, 0, 1)), 0, 1) ** 0.7) * (1.25 - 0.9 * u)
        prof_rib = 0.40 + 0.20 * np.sin(np.pi * u)
        wid = width * (whale * prof_whale + (1 - whale) * prof_rib)
        xs = L * (u - 0.5)
        yc = (whale * (55 * np.sin(np.pi * u) - 70 * sstep(0.75, 1.0, u))
              + (1 - whale) * (48 * wobble * np.sin(2 * np.pi * (0.85 * u - 0.22 * t)) + 10))
        zc = 70 * np.sin(np.pi * u + 0.6 * t) * (1 - 0.5 * whale)
        th = np.pi * sstep(flip_front - 0.22, flip_front + 0.22, u) + tw + 0.25 * np.sin(2 * u + 0.7 * t)
        wv = wid * v
        thick = 9 * self.nrm * (0.5 + whale)
        px = xs.copy()
        py = yc + wv * np.cos(th) - thick * np.sin(th)
        pz = zc + wv * np.sin(th) + thick * np.cos(th)
        for k, arr in enumerate((px, py, pz)):
            arr += (4.0 + 14.0 * self.strag) * np.sin(self.fr[:, k] * 2.1 * t + self.ph[:, k])
        if split > 0 or contract > 0:
            # 떼 나누기: 구간(group)마다 제 중심으로 모이고, 제 방향으로 흩어진다
            for g in range(6):
                m = self.group == g
                c = np.array([px[m].mean(), py[m].mean(), pz[m].mean()])
                px[m] = c[0] + (px[m] - c[0]) * (1 - 0.30 * contract) + self.jit[m, 0] * 45 * contract
                py[m] = c[1] + (py[m] - c[1]) * (1 - 0.30 * contract) + self.jit[m, 1] * 45 * contract
                pz[m] = c[2] + (pz[m] - c[2]) * (1 - 0.30 * contract) + self.jit[m, 2] * 45 * contract
                if split_dirs is not None:
                    dx, dy, dz = split_dirs[g]
                    px[m] += dx * split; py[m] += dy * split; pz[m] += dz * split
        X = px + center[0] + drift[0] * t; Y = py + center[1] + drift[1] * t; Z = pz + center[2] + drift[2] * t
        bank = np.exp(-((u - wave_u) / 0.05) ** 2)
        edge = np.abs(np.cos(th))
        return X, Y, Z, bank, edge

ADULTS = [Duck('adult', s) for s in (11, 12, 13)]

def draw_birds(img, cam, X, Y, Z, t, col, wph, bank=None, edge=None, light=1.0, size=1.45, flaphz=7.5,
               heading=1, max_puppets=60, skip=None, alpha_far=1.0):
    """3D 점들을 그린다. 멀면 붓점 하나, 가까우면 점 인형."""
    sx, sy, zc = cam.project(X, Y, Z)
    n = len(X)
    bank = np.zeros(n) if bank is None else bank
    edge = np.ones(n) if edge is None else edge
    f = F * cam.zoom
    sz = f * size / zc * (1.0 + 0.9 * bank)
    beat = 0.5 + 0.5 * np.sin(2 * np.pi * flaphz * t + wph)
    order = np.argsort(-zc)
    big = []
    hgt, wid = img.shape[:2]
    light = np.asarray(light, np.float64)
    for i in order:
        if zc[i] < 2 or (skip is not None and skip[i]):
            continue
        x, y, s = sx[i], sy[i], sz[i]
        if not (-60 < x < wid + 60 and -60 < y < hgt + 60):
            continue
        if s > 6.0:      # 점 인형으로(몸길이 2.6단위 ≈ size*2)
            big.append(i); continue
        rx = s * (0.75 + 0.55 * beat[i] * (0.4 + 0.6 * edge[i]))
        ry = s * (0.42 + 0.12 * bank[i])
        c = col[i] * (1 - 0.35 * bank[i]) * light
        dab(img, x, y, rx, ry, -8 * heading, np.clip(c, 0, 1) * 255)
    big = sorted(big, key=lambda i: -zc[i])
    for i in big[:-max_puppets] if len(big) > max_puppets else []:   # 넘치는 근경은 큰 붓점으로
        s = sz[i]
        dab(img, sx[i], sy[i], s * 0.9, s * 0.45, -8 * heading, np.clip(col[i] * light, 0, 1) * 255)
    big = big[-max_puppets:]
    for i in big:
        flap = 0.5 + 0.5 * np.sin(2 * np.pi * flaphz * 0.4 * t + wph[i])
        ADULTS[i % 3].fly(img, sx[i], sy[i], sz[i] / 2.0, flap, ang=-4 * heading, flip=heading,
                          light=light * (1 - 0.3 * bank[i]))
    return sx, sy, zc

# ---------------------------------------------------------------- 물 위의 떼(뗏목)
class Raft:
    """물 위에 빽빽이 쉬는 떼. 국소 좌표(미터): x 좌우, z 깊이. 경계는 잡음으로 들쭉날쭉."""
    def __init__(self, n=5200, seed=5, rx=70.0, rz=22.0):
        rng = np.random.default_rng(seed)
        pts = []
        while len(pts) < n:
            p = rng.uniform(-1, 1, (n, 2))
            r = np.hypot(p[:, 0], p[:, 1])
            ang = np.arctan2(p[:, 1], p[:, 0])
            edge = 0.85 + 0.15 * np.sin(3 * ang + 1) + 0.08 * np.sin(7 * ang)
            ok = r < edge * (1 - 0.25 * (rng.random(n) ** 3))
            pts.extend(p[ok].tolist())
        pts = np.array(pts[:n])
        self.x = pts[:, 0] * rx; self.z = pts[:, 1] * rz
        self.n = n
        self.ph = rng.uniform(0, 6.28, n)
        self.wph = rng.uniform(0, 6.28, n)
        self.jit = rng.uniform(-0.25, 0.25, n)       # 고개 드는 물결의 개체 차
        self.lag = rng.uniform(0.0, 0.5, n)          # 날아오르기 지연
        cols = np.array([[0.16, 0.12, 0.22], [0.22, 0.15, 0.20], [0.14, 0.14, 0.24], [0.25, 0.18, 0.18]])
        self.col = cols[rng.integers(0, 4, n)] * rng.uniform(0.8, 1.2, (n, 1))
