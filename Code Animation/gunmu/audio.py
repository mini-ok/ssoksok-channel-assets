"""〈군무〉 임시 소리(애니매틱용). python3 audio.py out.wav

소리 설계(스토리 연출 메모): 무리의 날갯짓 = 음악의 박자(90 BPM). 막내의 날갯짓은 그 박자와 어긋나게 깔고,
C11에서 처음 박자가 맞는 순간이 음악의 클라이맥스. C10은 완전한 정적.
현악은 〈점〉의 줄 합성(jeom/audio/instruments.py)을 빌려 쓴다.
"""
import os, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'jeom', 'audio'))
from instruments import geomungo, _string, buk
sys.path.insert(0, HERE)
from cuts import START, TOTAL, BPM

SR = 48000
B = 60.0 / BPM
rng = np.random.default_rng(11)
N = int((TOTAL + 1.0) * SR)
bus = {k: np.zeros((N, 2)) for k in ('amb', 'fx', 'mus')}

def band(x, lo, hi, slope=2.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (lo / np.maximum(f, 1)) ** (2 * slope)) / (1 + (f / hi) ** (2 * slope)), len(x))

def norm(x): return x / (np.abs(x).max() + 1e-9)

def put(name, x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or len(x) == 0: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:N - i]
    bus[name][i:i + len(x), 0] += x * g * (1 - max(0, pan))
    bus[name][i:i + len(x), 1] += x * g * (1 + min(0, pan))

def env_noise(dur, lo, hi, att, rel, seed=None):
    m = int(dur * SR); t = np.arange(m) / SR
    x = norm(band(np.random.default_rng(seed).standard_normal(m), lo, hi))
    e = np.clip(t / max(att, 1e-3), 0, 1) * np.clip((dur - t) / max(rel, 1e-3), 0, 1)
    return x * e

def flutter(dur, rate, seed=None, lo=300, hi=3500, jitter=0.0):
    """날갯짓 소리: 잡음에 rate(Hz) 펄럭임 외곽."""
    m = int(dur * SR); t = np.arange(m) / SR
    r = np.random.default_rng(seed)
    ph = 2 * np.pi * np.cumsum(rate * (1 + jitter * np.sin(2 * np.pi * 1.7 * t + r.uniform(0, 6)))) / SR
    e = (0.5 + 0.5 * np.sin(ph)) ** 3
    return norm(band(r.standard_normal(m), lo, hi)) * e

def whoosh(dur, lo=200, hi=5000, seed=None, peak=0.6):
    m = int(dur * SR); t = np.arange(m) / SR
    e = np.exp(-((t / dur - peak) / 0.22) ** 2)
    return norm(band(np.random.default_rng(seed).standard_normal(m), lo, hi)) * e

def cluck(f=520, seed=None):
    """가창오리의 낮은 '꾹꾹' 비슷한 짧은 소리(임시)."""
    r = np.random.default_rng(seed)
    m = int(0.09 * SR); t = np.arange(m) / SR
    f0 = f * r.uniform(0.85, 1.15)
    x = np.sin(2 * np.pi * f0 * t + 3 * np.sin(2 * np.pi * f0 * 2.01 * t)) * np.exp(-t / 0.025)
    return x * (1 - np.exp(-t / 0.004))

def pluck(f, dur=2.2, vel=0.8, seed=0):
    x = _string(f, dur, pos=0.22, dark=0.08, decay=3.2, seed=seed, force=vel)
    return x[:int(dur * SR)]

# 음계: D 평조풍 오음(D F G A C)
SC = [0, 3, 5, 7, 10]
def hz(k, root=146.83):
    return root * 2 ** ((SC[k % 5] + 12 * (k // 5)) / 12)

def T(name, lt): return START[name] + lt

# ---------------------------------------------------------------- 바람·갈대·물(바탕)
def ambience():
    total = int(TOTAL * SR); t = np.arange(total) / SR
    wind = norm(band(rng.standard_normal(total), 60, 700)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t))
    reed = norm(band(rng.standard_normal(total), 2500, 9000)) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t) ** 2)
    # 컷별 크기(시간 곡선)
    def curve(pts):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        return np.interp(t, xs, ys)
    c10a, c10b = START['C10'], START['C11']
    wg = curve([(0, 0.20), (T('C02', 0), 0.10), (T('C03', 0), 0.14), (T('C05', 0), 0.16), (T('C08', 0), 0.22),
                (T('C09', 0), 0.18), (c10a - 0.05, 0.18), (c10a, 0.0), (c10b, 0.0), (c10b + 0.5, 0.06), (T('C12', 0), 0.08),
                (T('C13', 0), 0.06), (T('T', 0), 0.03), (TOTAL, 0.0)])
    rg = curve([(0, 0.10), (T('C02', 0), 0.0), (T('C05', 0), 0.08), (T('C06', 0), 0.0), (TOTAL, 0.0)])
    put('amb', wind * wg, 0, 1.0, -0.1); put('amb', np.roll(wind, 4000) * wg, 0, 1.0, 0.1)
    put('amb', reed * rg, 0, 1.0, 0.2)
    # 물결(C2·C4): 낮은 물 핥는 소리
    for c in ('C02', 'C04'):
        for k in range(12):
            put('amb', env_noise(0.5, 120, 900, 0.1, 0.3, seed=k) * 0.12, T(c, k * 0.55 + rng.uniform(0, 0.3)), pan=rng.uniform(-0.6, 0.6))
    # 금속성 바람(C8): 가로등 기둥의 휘파람
    m = int(7 * SR); tt = np.arange(m) / SR
    whistle = np.sin(2 * np.pi * (880 + 30 * np.sin(2 * np.pi * 0.4 * tt)) * tt) * band(rng.standard_normal(m), 0.5, 3) * 0
    whistle = norm(band(rng.standard_normal(m), 1700, 2100)) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * tt))
    put('amb', whistle * 0.05, T('C08', 0), pan=0.3)

# ---------------------------------------------------------------- 오리들
def ducks():
    # C1 멀리서 웅성임 / C2 잠든 소리(드묾) / C13 낟알 쪼는 소리
    for k in range(70):
        put('fx', cluck(380, seed=k) * 0.05, T('C01', rng.uniform(0, 9)), pan=rng.uniform(-0.5, 0.5))
    for k in range(10):
        put('fx', cluck(460, seed=100 + k) * 0.10, T('C02', rng.uniform(0, 8)), pan=rng.uniform(-0.7, 0.7))
    # C3 고개 드는 물결: 왼쪽에서 오른쪽으로 웅성임이 커짐 → 날아오름의 우레
    for k in range(260):
        a = rng.uniform(0, 1)
        put('fx', cluck(500, seed=200 + k) * 0.09 * (0.3 + a), T('C03', 0.6 + 2.6 * a + rng.uniform(0, 0.3)), pan=-0.8 + 1.6 * a)
    roar = env_noise(6.0, 90, 2600, 1.2, 2.8, seed=5) * (0.7 + 0.3 * flutter(6.0, 18, seed=6, lo=200, hi=2000))
    put('fx', roar * 0.55, T('C03', 3.3))
    # C4 정적 → 깃털 내려앉음(톡, 물방울) → 허둥지둥 이륙
    m = int(0.25 * SR); tt = np.arange(m) / SR
    plip = np.sin(2 * np.pi * (900 + 600 * np.exp(-tt / 0.03)) * tt) * np.exp(-tt / 0.05)
    put('fx', plip * 0.18, T('C04', 3.0))
    put('fx', flutter(2.2, 7.0, seed=7, jitter=0.5) * 0.30, T('C04', 3.8))
    put('fx', env_noise(0.9, 400, 6000, 0.02, 0.7, seed=8) * 0.22, T('C04', 3.8))   # 물 차는 소리
    # C6 막내의 어긋난 날갯짓, 부딪침
    put('fx', flutter(8.0, 5.1, seed=9, jitter=0.35) * 0.16, T('C06', 0), pan=0.2)
    for k in (2.0, 6.0):
        put('fx', env_noise(0.25, 800, 6000, 0.005, 0.2, seed=int(k)) * 0.25, T('C06', k))
    # C8 매: 짧은 울음 세 번, 이륙
    for j, d in enumerate((0.0, 0.22, 0.44)):
        m = int(0.16 * SR); tt = np.arange(m) / SR
        cry = np.sin(2 * np.pi * (2600 - 900 * tt / 0.16) * tt) * np.exp(-tt / 0.06) * (1 - np.exp(-tt / 0.005))
        put('fx', cry * 0.14, T('C08', 4.4 + d), pan=0.2)
    put('fx', whoosh(1.2, 150, 2500, seed=12) * 0.35, T('C08', 5.3))
    # C9 추적: 막내의 거친 날갯짓 + 매 지나갈 때 바람 + 떼의 '쉬익' 물결
    put('fx', flutter(10.0, 6.5, seed=13, jitter=0.4) * 0.20, T('C09', 0), pan=-0.3)
    for p in (2.0, 5.0, 7.6):
        put('fx', whoosh(1.6, 300, 6000, seed=int(p * 10)) * 0.35, T('C09', p - 0.3), pan=0.3)
        put('fx', whoosh(1.0, 1500, 9000, seed=int(p * 11)) * 0.18, T('C09', p + 0.2), pan=0.4)
    # C11 일곱 마리의 날갯짓(박자) + 막내(어긋남 → 맞음) + 매가 가르는 바람
    t0 = T('C11', 0)
    k = 0
    while k * B < 14:
        put('fx', flutter(0.32, 3.0, seed=300 + k, lo=250, hi=2500) * 0.20, t0 + k * B)
        k += 1
    for j in range(40):
        lt = j * 0.48 + 0.15 * np.sin(j)
        sync = np.clip((lt - 6.3) / 2.0, 0, 1)
        on = round(lt / B) * B
        tt = lt * (1 - sync) + on * sync
        if tt < 14: put('fx', flutter(0.28, 3.4, seed=400 + j, lo=400, hi=3500) * 0.16, t0 + tt, pan=0.1)
    put('fx', whoosh(2.0, 80, 4000, seed=21, peak=0.45) * 0.75, T('C11', 8.6))
    # C12 물러나며 무리 전체의 날갯소리
    rr = env_noise(7.5, 100, 3000, 3.0, 1.5, seed=22) * (0.6 + 0.4 * flutter(7.5, 1.5, seed=23, lo=100, hi=2000))
    put('fx', rr * 0.40, T('C12', 4.6))
    # C13 낟알 쪼는 작은 소리
    for k in range(120):
        m = int(0.02 * SR); tt = np.arange(m) / SR
        put('fx', np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt / 0.004) * 0.05, T('C13', rng.uniform(0, 14.5)), pan=rng.uniform(-0.8, 0.8))

# ---------------------------------------------------------------- 음악
def pad(f, dur, att=2.0, rel=3.0):
    m = int(dur * SR); t = np.arange(m) / SR
    x = sum(np.sin(2 * np.pi * f * h * t * (1 + 0.002 * np.sin(2 * np.pi * 0.3 * t + h))) / h ** 1.6 for h in (1, 2, 3, 4))
    e = np.clip(t / att, 0, 1) * np.clip((dur - t) / rel, 0, 1)
    return x * e * 0.25

MEL = [0, 2, 3, 4, 3, 2, 5, 4, 3, 2, 1, 2]
def music():
    # C5: 음악이 처음 크게 — 드론 + 박마다 줄 + 박마다 무리 날갯짓(쉬익)
    a, b = T('C05', 0.6), T('C07', 4.0)
    put('mus', pad(73.42, b - a + 3, 2.5, 4.0), a, 0.9)
    put('mus', pad(110.0, b - a + 3, 3.0, 4.0), a, 0.6)
    k = 0
    while a + k * B < b:
        t = a + k * B
        deg = MEL[k % len(MEL)] + (5 if (k // 12) % 2 else 0)
        put('mus', pluck(hz(deg), 2.0, 0.7, seed=k) * 0.5, t, pan=-0.2 + 0.4 * ((k % 4) / 3))
        if k % 2 == 0 and t < T('C07', 0):
            put('mus', pluck(hz(deg + 2), 1.6, 0.5, seed=k + 99) * 0.25, t + B / 2, pan=0.3)
        if t < T('C07', 0):
            put('fx', whoosh(B * 0.9, 150, 2200, seed=500 + k, peak=0.35) * 0.20, t)
        k += 1
    # C9: 낮은 북 박동 + 낮은 거문고
    a, b = T('C09', 0), T('C10', 0)
    k = 0
    while a + k * B < b - 0.1:
        put('mus', buk(0.5, 58.0, 1.0, 0.3) * 0.45, a + k * B)
        k += 1
    put('mus', geomungo(55.0, 4.5, 0.8, nonghyeon=0.5, bend_end=-60) * 0.45, a + 0.5)
    put('mus', geomungo(51.9, 4.5, 0.7, nonghyeon=0.6, bend_end=-80) * 0.40, a + 5.2)
    # C11 11초부터 줄이 조용히 돌아옴
    for j, deg in enumerate([5, 7, 8, 7]):
        put('mus', pluck(hz(deg), 2.5, 0.5, seed=700 + j) * 0.4, T('C11', 11.0 + j * B * 2))
    # C12 절정 → C13 꼬리
    a, b = T('C12', 0.0), T('C13', 0.0)
    put('mus', pad(73.42, b - a + 2, 3.0, 2.0) * 1.3, a)
    put('mus', pad(146.83, b - a + 2, 5.0, 2.0) * 0.8, a + 2)
    put('mus', geomungo(73.42, 5.0, 1.0, nonghyeon=0.4) * 0.5, a + 4.6)
    k = 0
    while a + k * B / 2 < b - 0.6:
        t = a + k * B / 2
        grow = np.clip((t - a) / 10.0, 0.15, 1.0)
        deg = MEL[(k // 2) % len(MEL)] + (5 if k % 2 else 0)
        put('mus', pluck(hz(deg), 1.8, 0.4 + 0.5 * grow, seed=800 + k) * 0.45 * grow, t, pan=(-0.4 if k % 2 else 0.4))
        k += 1
    a = T('C13', 1.0)
    for j, deg in enumerate([7, 5, 4, 3, 2, 0]):
        put('mus', pluck(hz(deg), 3.5, 0.45, seed=900 + j) * 0.45, a + j * B * 2.2)
    put('mus', pad(73.42, 14.0, 4.0, 6.0) * 0.8, T('C13', 0.0))
    put('mus', geomungo(73.42, 6.0, 0.8, nonghyeon=0.2) * 0.8, T('T', 0.4))

def reverb(x, sec=2.4, mix=0.35):
    m = int(sec * SR); t = np.arange(m) / SR
    ir = np.random.default_rng(3).standard_normal((m, 2)) * np.exp(-t / (sec / 5))[:, None]
    ir[:, 0] = band(ir[:, 0], 200, 7000); ir[:, 1] = band(ir[:, 1], 200, 7000)
    out = np.zeros_like(x)
    L = len(x) + m
    for c in range(2):
        y = np.fft.irfft(np.fft.rfft(x[:, c], L) * np.fft.rfft(ir[:, c], L), L)[:len(x)]
        out[:, c] = x[:, c] + mix * y / (np.abs(ir[:, c]).sum() ** 0.5)
    return out

def main(out):
    ambience(); ducks(); music()
    mix = bus['amb'] * 2.6 + reverb(bus['fx'], 1.2, 0.20) * 2.0 + reverb(bus['mus'], 2.6, 0.45) * 0.55
    # C10 완전한 정적(모든 소리를 내림)
    t = np.arange(N) / SR
    a, b = START['C10'], START['C11']
    g = 1 - np.clip((t - a) / 0.08, 0, 1) * np.clip((b - t) / 0.3, 0, 1)
    mix *= g[:, None]
    mix = mix[:int(TOTAL * SR)]
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.7
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print('wrote', out, mix.shape[0] / SR, 's')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'test', 'gunmu_temp.wav'))
