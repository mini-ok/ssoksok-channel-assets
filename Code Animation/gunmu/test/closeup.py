"""〈군무〉 화풍 시험 — 떼 안쪽(C11 '일곱 마리') 정지 한 장.

멀리서 점 하나였던 오리가, 가까이 가면 그 자체가 점들로 칠해져 있다.
막내는 따뜻한 갈색 점, 이웃 일곱은 차가운 점(어른 수컷 얼굴 무늬 포함), 그 사이를 잇는 빛줄기 일곱 가닥.

  python3 closeup.py            # → closeup_c11.png (1080p)
"""
import os
import numpy as np, cv2
from pointil import (W, H, HERE, hexc, sstep, base_painting, divide, jitter_grid, dab, finish, CANVAS)

def duck_mask(w, h, cx, cy, scale, ang, flap, flip=1):
    """날아가는 오리 실루엣(옆모습)을 채운 마스크와, 머리·배 영역 표시를 돌려준다.
    flap: 0(날개 위) .. 1(날개 아래)"""
    m = np.zeros((h, w), np.uint8)
    head = np.zeros((h, w), np.uint8)
    belly = np.zeros((h, w), np.uint8)
    R = cv2.getRotationMatrix2D((0, 0), ang, 1.0)[:, :2]
    def P(pts):
        pts = np.array(pts, np.float32) * scale
        pts[:, 0] *= flip
        pts = pts @ R.T + np.array([cx, cy])
        return (pts * 16).astype(np.int32)
    # 몸통(꼬리→가슴), 목, 머리, 부리
    body = [(-1.25, -0.02), (-0.9, -0.16), (-0.2, -0.22), (0.55, -0.20), (0.95, -0.14), (1.25, -0.22),
            (1.40, -0.30), (1.30, -0.06), (0.95, 0.06), (0.4, 0.20), (-0.4, 0.17), (-1.0, 0.07)]
    cv2.fillPoly(m, [P(body)], 255, cv2.LINE_AA, 4)
    hc = P([(1.47, -0.25)])[0]
    cv2.ellipse(m, tuple(int(v) for v in hc), (int(0.21 * scale * 16), int(0.18 * scale * 16)), ang, 0, 360, 255, -1, cv2.LINE_AA, 4)
    cv2.ellipse(head, tuple(int(v) for v in hc), (int(0.21 * scale * 16), int(0.18 * scale * 16)), ang, 0, 360, 255, -1, cv2.LINE_AA, 4)
    cv2.fillPoly(m, [P([(1.58, -0.30), (1.92, -0.20), (1.90, -0.15), (1.58, -0.16)])], 255, cv2.LINE_AA, 4)
    cv2.fillPoly(belly, [P([(-0.7, 0.04), (0.3, 0.02), (0.95, 0.04), (0.4, 0.20), (-0.4, 0.17)])], 255, cv2.LINE_AA, 4)
    # 날개: 길고 끝이 뾰족한 오리 날개. flap 0=위, 1=아래. 먼 쪽 날개는 작게 반대 위상
    for amp, ph in [(0.65, 0.35), (1.0, 0.0)]:
        f = np.clip(flap + ph, 0, 1)
        ty = (-1.35 + 2.2 * f) * amp
        wing = [(0.30, -0.16), (-0.05, ty * 0.45 - 0.08), (-0.75, ty * 0.92), (-1.35, ty * 1.05 + 0.1 * np.sign(ty)),
                (-0.85, ty * 0.80), (-0.35, ty * 0.35), (-0.30, -0.08)]
        cv2.fillPoly(m, [P(wing)], 255, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255, head.astype(np.float32) / 255, belly.astype(np.float32) / 255

def paint_duck(img, rng, mask, head, belly, kind):
    h, w = mask.shape
    ys, xs = np.nonzero(mask > 0.3)
    if len(xs) == 0:
        return
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    area = (x1 - x0) * (y1 - y0)
    step = 7.5 if kind == "maknae" else 6.0
    p = jitter_grid(x1 - x0 + 1, y1 - y0 + 1, step, rng) + np.array([x0, y0])
    for x, y in p:
        xi, yi = int(np.clip(x, 0, w - 1)), int(np.clip(y, 0, h - 1))
        if mask[yi, xi] < 0.5 or rng.random() > mask[yi, xi]:
            continue
        if kind == 'maknae':   # 첫 겨울 어린 새: 수수한 갈색, 노을빛에 데워짐
            base = hexc('#8a5a3a') if belly[yi, xi] < 0.5 else hexc('#c79a6a')
            if head[yi, xi] > 0.5: base = hexc('#7a4e36')
        else:                  # 어른 수컷: 차가운 몸, 머리에 크림·초록 반달 무늬
            base = hexc('#3a3550') if belly[yi, xi] < 0.5 else hexc('#6a6478')
            if head[yi, xi] > 0.5:
                base = hexc('#2f6a52') if rng.random() < 0.55 else hexc('#e8dcb0')
        c = divide(base[None], rng, hue_j=12, sat_k=1.2)[0]
        r = step * 0.75
        dab(img, x, y, r * rng.uniform(0.9, 1.3), r * rng.uniform(0.7, 1.0), rng.uniform(0, 180), c * 255)
    # 윤곽: 가장자리를 따라 더 진한 점 — 배경 점들 속에서 실루엣이 읽히게
    mb = (mask > 0.5).astype(np.uint8)
    edge = mb - cv2.erode(mb, np.ones((5, 5), np.uint8))
    ys, xs = np.nonzero(edge)
    ink = hexc('#4a2a1e') if kind == 'maknae' else hexc('#1c1830')
    for k in rng.choice(len(xs), size=min(len(xs), len(xs) // 3 + 1), replace=False):
        dab(img, xs[k], ys[k], step * 0.55, step * 0.45, rng.uniform(0, 180), ink * rng.uniform(0.8, 1.3) * 255)

def main():
    rng = np.random.default_rng(5)
    # 1) 배경: 같은 노을 하늘을 크게 확대 → 점이 커진다(우리가 무늬 '안'에 있다)
    base = base_painting(W, H)
    crop = base[int(0.30 * H):int(0.62 * H), int(0.40 * W):int(0.72 * W)]
    big = cv2.resize(crop, (W, H), interpolation=cv2.INTER_CUBIC)
    canvas = (np.ones((H, W, 3), np.float32) * CANVAS * 255).astype(np.uint8)
    for step, r in [(17, 12), (11, 7.5)]:
        p = jitter_grid(W, H, step, rng)
        xi = np.clip(p[:, 0].astype(int), 0, W - 1); yi = np.clip(p[:, 1].astype(int), 0, H - 1)
        cols = divide(big[yi, xi] * 0.95 + 0.03, rng, sat_k=0.95, hue_j=7, comp=0.01)
        for (x, y), c in zip(p, cols):
            dab(canvas, x, y, r * rng.uniform(0.9, 1.3), r * rng.uniform(0.7, 1.0), rng.uniform(-30, 30), c * 255)
    img = canvas
    # 2) 먼 떼: 사방을 채운 작은 점들(멀수록 작게)
    n = 1300
    zs = rng.uniform(4, 30, n)
    xs = rng.uniform(-0.05, 1.05, n) * W; ys = (0.5 + rng.normal(0, 0.32, n)) * H
    for x, y, z in sorted(zip(xs, ys, zs), key=lambda a: -a[2]):
        s = 34 / z
        c = np.array([0.16, 0.13, 0.28]) * rng.uniform(0.8, 1.3)
        dab(img, x, y, s * 1.2, s * 0.5, rng.uniform(-15, 15), c * 255)
    # 3) 이웃 일곱 + 막내
    M = (W * 0.50, H * 0.53)
    neigh = [(0.30, 0.30, 0.55), (0.62, 0.24, 0.50), (0.80, 0.42, 0.62), (0.76, 0.75, 0.70),
             (0.47, 0.84, 0.66), (0.20, 0.70, 0.58), (0.13, 0.44, 0.48)]
    # 빛줄기 먼저(새 뒤로 지나가게)
    glow = np.zeros((H, W), np.float32)
    for nx, ny, s in neigh:
        P = (nx * W, ny * H)
        L = int(np.hypot(P[0] - M[0], P[1] - M[1]) / 7)
        for k in range(L):
            a = k / L
            x = M[0] + (P[0] - M[0]) * a; y = M[1] + (P[1] - M[1]) * a
            cv2.circle(glow, (int(x), int(y)), 3, 1.0, -1, cv2.LINE_AA)
    g = cv2.GaussianBlur(glow, (0, 0), 6) * 1.6 + glow * 0.9
    gold = hexc('#ffe6a0')[None, None, :] * 255
    imgf = img.astype(np.float32)
    imgf = imgf + (gold - imgf) * np.clip(g, 0, 0.9)[..., None]
    img = imgf.astype(np.uint8)
    for (nx, ny, s), flap, ang in zip(neigh, [0.2, 0.7, 0.4, 0.9, 0.1, 0.6, 0.3], [-6, -3, 4, 8, -2, 5, -8]):
        m, hd, bl = duck_mask(W, H, nx * W, ny * H, 150 * s, ang, flap)
        paint_duck(img, rng, m, hd, bl, 'adult')
    m, hd, bl = duck_mask(W, H, M[0], M[1], 165, -4, 0.25)
    # 막내 둘레의 엷은 따뜻한 테
    halo = cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9))), (0, 0), 14)
    imgf = img.astype(np.float32)
    imgf = imgf + (hexc('#ffd79a')[None, None, :] * 255 - imgf) * (0.45 * halo)[..., None]
    img = imgf.astype(np.uint8)
    paint_duck(img, rng, m, hd, bl, 'maknae')
    out = finish(img)
    cv2.imwrite(os.path.join(HERE, 'closeup_c11.png'), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    print('closeup_c11.png')

if __name__ == '__main__':
    main()
