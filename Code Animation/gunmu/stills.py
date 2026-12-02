"""컷별 정지 확인: python3 stills.py [C05:3.0 ...] — 인자 없으면 컷마다 2장(1/3, 2/3) → test/stills/ + 시트."""
import os, sys, numpy as np, cv2
from multiprocessing import Pool
from cuts import SHOTS, START, frame
from paint import HERE
OUT = os.path.join(HERE, 'test', 'stills'); os.makedirs(OUT, exist_ok=True)
def one(a):
    n, lt = a
    f = frame(START[n] + lt)
    fn = os.path.join(OUT, f'{n}_{lt:05.2f}.png')
    cv2.imwrite(fn, cv2.cvtColor(f, cv2.COLOR_RGB2BGR)); return fn
if __name__ == '__main__':
    if len(sys.argv) > 1:
        jobs = [(a.split(':')[0], float(a.split(':')[1])) for a in sys.argv[1:]]
    else:
        jobs = [(n, round(d * k, 2)) for n, d in SHOTS for k in (0.35, 0.8)]
    with Pool(4) as p:
        fns = p.map(one, jobs)
    tiles = [cv2.resize(cv2.imread(f), (480, 270)) for f in fns]
    for f, t in zip(fns, tiles):
        cv2.putText(t, os.path.basename(f)[:-4], (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])
    cv2.imwrite(os.path.join(HERE, 'test', 'stills_sheet.jpg'), sheet)
    print('\n'.join(fns))
