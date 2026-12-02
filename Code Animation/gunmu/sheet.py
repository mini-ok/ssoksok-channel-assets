"""캐릭터 시트: 막내·어른 수컷·매의 자세. → test/char_sheet.png (1080p)"""
import os, numpy as np, cv2
from paint import W, H, HERE, finish, gradient, pointillize, add_glow
from puppet import Duck, Hawk
from bgs import paddy  # noqa (배경 함수 확인용)

def main():
    base = gradient(H, W, [(0, '#5a5c9e'), (0.5, '#b07f9e'), (1, '#e99a7c')])
    img = pointillize(base * 0.55 + 0.42, 8)
    mk, ad, hk = Duck('maknae', 1), Duck('adult', 2), Hawk(3)
    # 1행: 앉은 자세 0 잠 / 1 고개 / 2 하늘 / −1 쪼기 — 막내, 어른
    for i, pose in enumerate([0, 1, 2, -1]):
        ad.sit(img, 150 + i * 240, 230, 62, pose)
        mk.sit(img, 1080 + i * 220, 230, 62, pose)
    add_glow(img, 1080 + 2 * 220 + 40, 200, 60, (1, 0.85, 0.55), 0.35)
    # 2행: 비행 날갯짓 0 / 0.5 / 1
    for i, fl in enumerate([0.0, 0.5, 1.0]):
        ad.fly(img, 200 + i * 300, 560, 70, fl)
        mk.fly(img, 1120 + i * 290, 560, 70, fl)
    # 3행: 매 — 앉아서 고개 돌림 −1 / 0 / +1, 비행, 내리꽂기
    for i, lk in enumerate([-1.0, 0.0, 1.0]):
        hk.perch(img, 200 + i * 230, 1000, 150, look=lk)
    hk.fly(img, 1050, 860, 120, 0.2)
    hk.fly(img, 1450, 880, 120, 0.9)
    hk.fly(img, 1760, 860, 120, 0.5, ang=35, fold=1.0)
    # 작은 크기(원경) 확인
    for i, s in enumerate([2, 4, 8, 14]):
        mk.fly(img, 1000 + i * 60, 330 + 60, s, 0.3)
    out = finish(img)
    cv2.imwrite(os.path.join(HERE, 'test', 'char_sheet.png'), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    print('ok')

if __name__ == '__main__':
    main()
