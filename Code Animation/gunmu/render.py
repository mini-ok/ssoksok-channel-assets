"""애니매틱/본 렌더: python3 render.py out.mp4 [--h 540] [--from C05] [--to C07] [--procs 4]
프레임을 4개 프로세스로 나눠 그리고(모든 프레임은 t의 순수 함수), 구간 영상을 이어 붙인다. 소리는 따로(audio.py)."""
import os, sys, subprocess, numpy as np, cv2
from multiprocessing import Pool
from cuts import SHOTS, START, TOTAL, FPS, frame
from paint import HERE

def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d

def seg(job):
    i, f0, f1, oh, path = job
    ow = oh * 16 // 9
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{ow}x{oh}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
                          '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for k in range(f0, f1):
        f = frame(k / FPS)
        if oh != 1080: f = cv2.resize(f, (ow, oh), interpolation=cv2.INTER_AREA)
        p.stdin.write(f.tobytes())
        if (k - f0) % 120 == 0: print(f'[{i}] {k}/{f1}', flush=True)
    p.stdin.close(); p.wait()
    return path

if __name__ == '__main__':
    out = sys.argv[1]; oh = int(arg('--h', 540)); procs = int(arg('--procs', 4))
    a = arg('--from', SHOTS[0][0]); b = arg('--to', SHOTS[-1][0])
    t0 = START[a]; t1 = START[b] + dict(SHOTS)[b]
    F0, F1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    tmp = os.path.join(HERE, 'cache', 'segs'); os.makedirs(tmp, exist_ok=True)
    n = procs * 3
    edges = np.linspace(F0, F1, n + 1).astype(int)
    jobs = [(i, edges[i], edges[i + 1], oh, os.path.join(tmp, f'seg_{i:03d}.mp4')) for i in range(n)]
    with Pool(procs) as p:
        paths = p.map(seg, jobs, chunksize=1)
    lst = os.path.join(tmp, 'list.txt')
    open(lst, 'w').write(''.join(f"file '{q}'\n" for q in paths))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)
    print('done', out, F1 - F0, 'frames')
