---
name: "ssoksok-engine-code"
description: "쏙쏙 건강백과 / Tiny Body Co. 영상 제작용 파이썬 코드(그리기 도우미, 공통 소품, 몸속 회사 소품, 렌더 엔진, TTS). 영상 제작 환경 준비 때 파일로 써서 사용."
---

# 제작 코드 (lib / common / body / engine / tts)

아래 5개 파일을 **내용 그대로** `/home/claude/shorts-health/` 에 쓴다(코드가 이 경로와 `/home/claude/models/`를 가정). 캐릭터 9종 `chars.py`는 `ssoksok-example-episodes` 스킬에 있고 같은 폴더에 쓴다. 쓰고 나서 `python3 -c "import ast;[ast.parse(open(f).read()) for f in ['lib.py','common.py','body.py','engine.py','tts.py','chars.py']]"` 로 문법 확인. 사용법은 `ssoksok-health-factory` 참고. `FORMAT=long` 환경변수로 가로 롱폼(1920x1080) 렌더. 롱폼은 장면을 0.86배로 가운데에 두고 왼쪽에 챕터 목록, 오른쪽에 MEMO 카드를 그린다(조각의 `chapter`, `note` 키). 영어 대본은 script.py에 `LANG = "en"`. 같은 id 음성을 롱폼에서 재사용하려면 `REUSE=<롱폼폴더> python3 -I tts.py <쇼츠폴더>`.

## lib.py
```python
"""그리기 도우미: skia 기반 2D 벡터 캐릭터/도형/자막"""
import math
import skia

W, H, FPS = 1080, 1920, 30
FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
TF = skia.Typeface.MakeFromFile(FONT_PATH, 1)  # Noto Sans CJK KR Black

NAVY = 0x2B2D5B
WHITE = 0xFFFFFF
SKY = 0x5CC8FF
SKY_D = 0x2F8FE0
PINK = 0xFF7FA8
YELLOW = 0xFFD93D
RED = 0xFF5A5F
MINT = 0x4FD1A5
PEACH = 0xFFC8B8
ORANGE = 0xFF9F43
GRAY = 0x9AA3B8
PURPLE = 0x8E7CFF


def C(hexv, a=255):
    return skia.Color((hexv >> 16) & 255, (hexv >> 8) & 255, hexv & 255, int(a))


def P(color, style="fill", w=0, a=255):
    p = skia.Paint(AntiAlias=True, Color=C(color, a))
    if style == "stroke":
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def font(size):
    f = skia.Font(TF, size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out_back(x, k=1.9):
    x = clamp(x)
    return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2


def pop(t, start, dur=0.32):
    """등장 스케일 (0→오버슈트→1)"""
    if t < start:
        return 0.0
    return ease_out_back((t - start) / dur)


def text_w(s, size):
    return font(size).measureText(s)


def draw_text(cv, s, x, y, size, color=NAVY, anchor="c", outline=None, ow=10, a=255):
    f = font(size)
    w = f.measureText(s)
    if anchor == "c":
        x -= w / 2
    elif anchor == "r":
        x -= w
    if outline is not None:
        cv.drawString(s, x, y, f, P(outline, "stroke", ow))
    cv.drawString(s, x, y, f, P(color, a=a))
    return w


def pill(cv, cx, cy, w, h, fill=WHITE, stroke=NAVY, sw=6, a=255):
    r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - w / 2, cy - h / 2, w, h), h / 2, h / 2)
    cv.drawRRect(r, P(fill, a=a))
    if stroke is not None:
        cv.drawRRect(r, P(stroke, "stroke", sw))


def rrect(cv, x, y, w, h, rad, fill=None, stroke=None, sw=6, a=255):
    r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), rad, rad)
    if fill is not None:
        cv.drawRRect(r, P(fill, a=a))
    if stroke is not None:
        cv.drawRRect(r, P(stroke, "stroke", sw))


def lin_grad(x0, y0, x1, y1, c0, c1):
    return skia.GradientShader.MakeLinear([(x0, y0), (x1, y1)], [C(c0), C(c1)])


def rad_grad(cx, cy, r, c0, c1, a0=255, a1=255):
    return skia.GradientShader.MakeRadial((cx, cy), r, [C(c0, a0), C(c1, a1)], [0, 1])


def sparkle(cv, x, y, r, color=YELLOW, rot=0, a=255):
    p = skia.Path()
    for i in range(8):
        ang = math.pi / 4 * i + rot
        rr = r if i % 2 == 0 else r * 0.28
        px, py = x + math.cos(ang) * rr, y + math.sin(ang) * rr
        if i == 0:
            p.moveTo(px, py)
        else:
            p.lineTo(px, py)
    p.close()
    cv.drawPath(p, P(color, a=a))
    cv.drawPath(p, P(NAVY, "stroke", 3, a=a))


def heart(cv, x, y, s, color=PINK, a=255):
    p = skia.Path()
    p.moveTo(x, y + s * 0.9)
    p.cubicTo(x - s * 1.4, y - s * 0.1, x - s * 0.6, y - s * 1.1, x, y - s * 0.35)
    p.cubicTo(x + s * 0.6, y - s * 1.1, x + s * 1.4, y - s * 0.1, x, y + s * 0.9)
    cv.drawPath(p, P(color, a=a))
    cv.drawPath(p, P(NAVY, "stroke", 4, a=a))


def draw_subtitle(cv, disp, lt, cy=1385, size=84, cx=None, maxw=940):
    """자막: 흰 글자 + 남색 외곽선, [[강조]]는 노랑. 아래쪽 쇼츠 UI 안전영역 위에 배치"""
    lines = disp.split("\n")
    # 한 줄 대사("이름: 대사")가 너무 길면 이름과 대사를 두 줄로 나눠 글자가 작아지지 않게
    _plain = lambda t: t.replace("[[", "").replace("]]", "")
    out = []
    for ln in lines:
        if ": " in ln and text_w(_plain(ln), size) > maxw:
            a, b = ln.split(": ", 1)
            out += [a, b]
        else:
            out.append(ln)
    lines = out
    if sum(ch.isascii() for ch in disp) > 0.8 * len(disp):   # 영문 자막: 두꺼운 외곽선에 묻히지 않게 띄어쓰기 넓히기
        lines = [ln.replace(" ", "  ") for ln in lines]
    parsed = []
    for ln in lines:
        segs, i = [], 0
        while i < len(ln):
            j = ln.find("[[", i)
            if j < 0:
                segs.append((ln[i:], False))
                break
            if j > i:
                segs.append((ln[i:j], False))
            k = ln.find("]]", j)
            segs.append((ln[j + 2:k], True))
            i = k + 2
        parsed.append(segs)
    # 폭에 맞춰 글자 크기 자동 조절
    widest = max(sum(text_w(t, size) for t, _ in segs) for segs in parsed)
    cx = W / 2 if cx is None else cx
    if widest > maxw:
        size = size * maxw / widest
    lh = size * 1.28
    total_h = lh * len(parsed)
    top = cy - total_h / 2 + size * 0.95
    k = ease_out_back(clamp(lt / 0.2), 1.4)
    a = 255 * clamp(lt / 0.12)
    cv.save()
    cv.translate(cx, cy)
    cv.scale(0.88 + 0.12 * k, 0.88 + 0.12 * k)
    cv.translate(-cx, -cy)
    for li, segs in enumerate(parsed):
        wtot = sum(text_w(t, size) for t, _ in segs)
        x = cx - wtot / 2
        y = top + li * lh
        for t, hi in segs:
            f = font(size)
            cv.drawString(t, x, y, f, P(NAVY, "stroke", size * 0.26, a=a))
            cv.drawString(t, x, y, f, P(YELLOW if hi else WHITE, a=a))
            x += f.measureText(t)
    cv.restore()
```

## common.py
```python
"""에피소드 공통 도우미: 배경/말풍선/(옛)커피컵·달·사람/시계/출처카드"""
import math
import skia
from lib import *

COFFEE, COFFEE_L, CREAM = 0x8B5A3C, 0xB07A52, 0xFFF4E0


def mixc(c0, c1, t):
    r = lambda c, sh: (c >> sh) & 255
    return (int(lerp(r(c0, 16), r(c1, 16), t)) << 16) | (int(lerp(r(c0, 8), r(c1, 8), t)) << 8) | int(lerp(r(c0, 0), r(c1, 0), t))


def make_background(PAL):
    def background(cv, t, scene, prev, trans):
        top0, bot0 = PAL[scene]
        if prev and trans < 1:
            top1, bot1 = PAL[prev]
            top0, bot0 = mixc(top1, top0, trans), mixc(bot1, bot0, trans)
        p = P(WHITE)
        p.setShader(lin_grad(0, 0, 0, H, top0, bot0))
        cv.drawRect(skia.Rect.MakeWH(W, H), p)
        for i in range(16):
            seed = i * 97.13
            x = (math.sin(seed) * 0.5 + 0.5) * W
            base = (math.cos(seed * 1.7) * 0.5 + 0.5) * H
            y = (base - t * (18 + (i % 4) * 9)) % (H + 200) - 100
            r = 18 + (i % 5) * 9
            xx = x + math.sin(t * 0.8 + i) * 18
            if i % 3 == 0:
                cv.drawCircle(xx, y, r, P(WHITE, "stroke", 6, a=70))
            elif i % 3 == 1:
                cv.drawCircle(xx, y, r * 0.55, P(WHITE, a=70))
            else:
                cv.drawLine(xx - r * 0.6, y, xx + r * 0.6, y, P(WHITE, "stroke", 7, a=70))
                cv.drawLine(xx, y - r * 0.6, xx, y + r * 0.6, P(WHITE, "stroke", 7, a=70))
    return background


def top_tag(cv, t, label="쏙쏙 건강백과", num=None):
    """채널 태그(에피소드 번호는 넣지 않음). 영어판은 label="Tiny Body Co."""
    w = text_w(label, 42) + 130
    pill(cv, 70 + w / 2, 150, w, 88, fill=WHITE, stroke=NAVY, sw=6)
    heart(cv, 112, 150, 22, PINK)
    draw_text(cv, label, 150, 164, 42, NAVY, anchor="l")


def title_pill(cv, text, color, cy, lt, w=640, tc=None):
    k = pop(lt, 0.0, 0.3)
    cv.save()
    cv.translate(W / 2, cy)
    cv.scale(k, k)
    pill(cv, 0, 0, w, 96, fill=color, stroke=NAVY, sw=6)
    draw_text(cv, text, 0, 18, 50, tc if tc is not None else (NAVY if color == YELLOW else WHITE), outline=None if color == YELLOW else NAVY, ow=9)
    cv.restore()


def bubble(cv, x, y, text, lt, start, size=62, fill=WHITE, tc=NAVY):
    k = pop(lt, start, 0.3)
    if k <= 0:
        return
    w = text_w(text, size) + 80
    cv.save()
    cv.translate(x, y)
    cv.scale(k, k)
    tp = skia.Path()
    tp.moveTo(-18, 56); tp.lineTo(18, 56); tp.lineTo(0, 100); tp.close()
    rrect(cv, -w / 2, -62, w, 124, 50, fill=fill, stroke=NAVY, sw=7)
    cv.drawPath(tp, P(fill))
    cv.drawLine(-18, 60, 0, 100, P(NAVY, "stroke", 7))
    cv.drawLine(18, 60, 0, 100, P(NAVY, "stroke", 7))
    draw_text(cv, text, 0, 22, size, tc)
    cv.restore()


def steam(cv, x, y, lt, n=3, h=120, a=200):
    for i in range(n):
        ph = (lt * 0.8 + i * 0.33) % 1.0
        sx = x + (i - (n - 1) / 2) * 52
        sy = y - ph * h
        p = skia.Path()
        p.moveTo(sx, sy); p.quadTo(sx + 14, sy - 18, sx, sy - 36); p.quadTo(sx - 14, sy - 54, sx, sy - 72)
        cv.drawPath(p, P(WHITE, "stroke", 9, a=a * (1 - ph)))


def _body_path():
    p = skia.Path()
    p.moveTo(-115, -100); p.lineTo(115, -100); p.lineTo(86, 88)
    p.quadTo(82, 112, 56, 112); p.lineTo(-56, 112); p.quadTo(-82, 112, -86, 88); p.close()
    return p


def draw_mug(cv, cx, cy, s=1.0, level=1.0, rot=0.0, handle=True, outline=NAVY, alpha=255):
    """얼굴 없는 머그잔(소품). level: 커피 양(0~1)"""
    cv.save()
    cv.translate(cx, cy); cv.rotate(rot); cv.scale(s, s)
    if handle:
        cv.drawOval(skia.Rect.MakeXYWH(88, -66, 92, 104), P(outline, "stroke", 28, a=alpha))
        cv.drawOval(skia.Rect.MakeXYWH(88, -66, 92, 104), P(WHITE, "stroke", 13, a=alpha))
    body = _body_path()
    cv.drawPath(body, P(WHITE, a=alpha))
    cv.save(); cv.clipPath(body, doAntiAlias=True)
    if level > 0.01:
        ytop = lerp(116, -86, clamp(level))
        cv.drawRect(skia.Rect.MakeLTRB(-130, ytop, 130, 130), P(COFFEE, a=alpha))
        cv.drawRect(skia.Rect.MakeLTRB(-130, ytop, 130, ytop + 12), P(COFFEE_L, a=alpha))
    cv.drawRect(skia.Rect.MakeLTRB(-130, -92, -88, 130), P(WHITE, a=60))
    cv.restore()
    cv.drawPath(body, P(outline, "stroke", 9, a=alpha))
    cv.drawLine(-120, -100, 120, -100, P(outline, "stroke", 11, a=alpha))
    cv.restore()


def draw_cup_char(cv, cx, cy, s=1.0, mood="happy", lt=0.0, rot=0.0, squash=0.0, wave=None, blink=0.0,
                  steam_on=True, shadow=True, shades=False):
    """(옛 마스코트, 새 에피소드에는 쓰지 않음)"""
    cv.save()
    cv.translate(cx, cy); cv.rotate(rot); cv.scale(s * (1 + squash), s * (1 - squash))
    if shadow:
        cv.drawOval(skia.Rect.MakeXYWH(-150, 118, 300, 36), P(NAVY, a=35))
    cv.drawOval(skia.Rect.MakeXYWH(92, -62, 96, 108), P(NAVY, "stroke", 28))
    cv.drawOval(skia.Rect.MakeXYWH(92, -62, 96, 108), P(WHITE, "stroke", 13))
    ang = wave if wave is not None else 0.9
    bx, by = -108, 10
    hx, hy = bx - math.cos(ang) * 70, by + math.sin(ang) * 70
    if wave is not None:
        hx, hy = bx - 62, by - 60 - math.sin(lt * 10) * 14
    cv.drawLine(bx, by, hx, hy, P(NAVY, "stroke", 26)); cv.drawLine(bx, by, hx, hy, P(WHITE, "stroke", 14))
    cv.drawCircle(hx, hy, 18, P(WHITE)); cv.drawCircle(hx, hy, 18, P(NAVY, "stroke", 6))
    body = _body_path()
    cv.drawPath(body, P(WHITE))
    cv.drawPath(body, P(NAVY, "stroke", 9))
    cv.drawOval(skia.Rect.MakeXYWH(-115, -126, 230, 52), P(COFFEE))
    cv.drawOval(skia.Rect.MakeXYWH(-95, -118, 190, 34), P(COFFEE_L, a=140))
    cv.drawOval(skia.Rect.MakeXYWH(-115, -126, 230, 52), P(NAVY, "stroke", 9))
    ey = -22
    if shades:
        rrect(cv, -88, ey - 26, 76, 46, 14, fill=NAVY); rrect(cv, 12, ey - 26, 76, 46, 14, fill=NAVY)
        cv.drawLine(-12, ey - 12, 12, ey - 12, P(NAVY, "stroke", 8))
    elif mood in ("sleepy",) or blink > 0.5:
        for sx in (-1, 1):
            p = skia.Path(); p.moveTo(sx * 46 - 20, ey); p.quadTo(sx * 46, ey + 16, sx * 46 + 20, ey)
            cv.drawPath(p, P(NAVY, "stroke", 8))
    else:
        for sx in (-1, 1):
            cv.drawCircle(sx * 46, ey, 13, P(NAVY)); cv.drawCircle(sx * 46 - 4, ey - 5, 4.5, P(WHITE))
    cv.drawOval(skia.Rect.MakeXYWH(-98, 8, 48, 26), P(PINK, a=150))
    cv.drawOval(skia.Rect.MakeXYWH(50, 8, 48, 26), P(PINK, a=150))
    my = 30
    mp = skia.Path()
    mp.moveTo(-18, my - 4); mp.quadTo(0, my + 20, 18, my - 4); cv.drawPath(mp, P(NAVY, "stroke", 7))
    if steam_on:
        steam(cv, 0, -128, lt)
    cv.restore()


def draw_moon(cv, cx, cy, s=1.0, mood="sleep", lt=0.0, cap=True, rot=0.0):
    cv.save()
    cv.translate(cx, cy); cv.rotate(rot); cv.scale(s, s)
    g = P(YELLOW); g.setShader(rad_grad(-30, -40, 170, 0xFFF0A0, 0xFFD54F))
    cv.drawCircle(0, 0, 130, g)
    cv.drawCircle(0, 0, 130, P(NAVY, "stroke", 9))
    for (dx, dy, r) in ((60, -50, 18), (80, 30, 12), (-70, 60, 14)):
        cv.drawCircle(dx, dy, r, P(0xF5C842, a=170))
    if mood == "sleep":
        for sx in (-1, 1):
            p = skia.Path(); p.moveTo(sx * 46 - 22, -6); p.quadTo(sx * 46, 14, sx * 46 + 22, -6)
            cv.drawPath(p, P(NAVY, "stroke", 8))
        mp = skia.Path(); mp.moveTo(-18, 42); mp.quadTo(0, 62, 18, 42); cv.drawPath(mp, P(NAVY, "stroke", 8))
    elif mood == "awake":
        for sx in (-1, 1):
            cv.drawCircle(sx * 46, -4, 14, P(NAVY)); cv.drawCircle(sx * 46 - 4, -9, 5, P(WHITE))
        cv.drawLine(-14, 48, 14, 48, P(NAVY, "stroke", 8))
    cv.drawOval(skia.Rect.MakeXYWH(-100, 24, 52, 28), P(PINK, a=160))
    cv.drawOval(skia.Rect.MakeXYWH(48, 24, 52, 28), P(PINK, a=160))
    cv.restore()


def zzz(cv, x, y, lt, size=70, n=3):
    for i in range(n):
        ph = (lt * 0.7 + i * 0.33) % 1.0
        draw_text(cv, "Z", x + ph * 70 + i * 22, y - ph * 150 - i * 34, size * (0.6 + 0.4 * ph) * (1 + 0.1 * i), PURPLE,
                  outline=WHITE, ow=10, a=int(255 * (1 - ph * 0.6)))


def draw_person(cv, cx, cy, s=1.0, mood="ok", color=PEACH, lt=0.0):
    cv.save()
    cv.translate(cx, cy); cv.scale(s, s)
    body = skia.Path(); body.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-34, 30, 68, 58), 28, 28))
    cv.drawPath(body, P(color)); cv.drawPath(body, P(NAVY, "stroke", 6))
    cv.drawCircle(0, 0, 40, P(0xFFE6D2)); cv.drawCircle(0, 0, 40, P(NAVY, "stroke", 6))
    if mood == "wired":
        for sx in (-1, 1):
            cv.drawCircle(sx * 15, -4, 9, P(WHITE)); cv.drawCircle(sx * 15, -4, 9, P(NAVY, "stroke", 4)); cv.drawCircle(sx * 15, -4, 4, P(NAVY))
        cv.drawOval(skia.Rect.MakeXYWH(-9, 14, 18, 20), P(NAVY))
        for k in range(3):
            a = -2.4 + k * 0.7 + math.sin(lt * 25 + k) * 0.08
            cv.drawLine(math.cos(a) * 48, math.sin(a) * 48, math.cos(a) * 66, math.sin(a) * 66, P(ORANGE, "stroke", 6))
    elif mood == "sleepy":
        for sx in (-1, 1):
            p = skia.Path(); p.moveTo(sx * 15 - 9, -2); p.quadTo(sx * 15, 7, sx * 15 + 9, -2)
            cv.drawPath(p, P(NAVY, "stroke", 5))
        cv.drawLine(-7, 22, 7, 22, P(NAVY, "stroke", 5))
        draw_text(cv, "z", 46, -30 - 8 * math.sin(lt * 3), 34, PURPLE, outline=WHITE, ow=6)
    else:
        for sx in (-1, 1):
            cv.drawCircle(sx * 15, -3, 5.5, P(NAVY))
        p = skia.Path(); p.moveTo(-10, 17); p.quadTo(0, 30, 10, 17); cv.drawPath(p, P(NAVY, "stroke", 5))
    cv.drawOval(skia.Rect.MakeXYWH(-34, 8, 20, 11), P(PINK, a=150)); cv.drawOval(skia.Rect.MakeXYWH(14, 8, 20, 11), P(PINK, a=150))
    cv.restore()


def clock_face(cv, cx, cy, r, hour, minute=0, zone=None, zone_color=MINT, zone_prog=1.0):
    """12시간 시계. zone=(h0,h1): 해당 시각 구간을 색칠"""
    cv.drawCircle(cx, cy, r, P(WHITE))
    if zone:
        a0 = -90 + zone[0] / 12 * 360
        sweep = (zone[1] - zone[0]) / 12 * 360 * zone_prog
        pie = skia.Path(); pie.moveTo(cx, cy)
        pie.arcTo(skia.Rect.MakeXYWH(cx - r + 14, cy - r + 14, 2 * r - 28, 2 * r - 28), a0, sweep, False); pie.close()
        cv.drawPath(pie, P(zone_color, a=170))
    cv.drawCircle(cx, cy, r, P(NAVY, "stroke", 12))
    for i in range(12):
        a = i / 12 * 2 * math.pi
        r0, r1 = r - (44 if i % 3 == 0 else 34), r - 16
        cv.drawLine(cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * r1, cy - math.cos(a) * r1, P(NAVY, "stroke", 9 if i % 3 == 0 else 6))
    for n, ang in ((12, 0), (3, 90), (6, 180), (9, 270)):
        a = math.radians(ang)
        draw_text(cv, str(n), cx + math.sin(a) * (r - 78), cy - math.cos(a) * (r - 78) + 18, r * 0.24, NAVY)
    ha = (hour % 12 + minute / 60) / 12 * 2 * math.pi
    ma = minute / 60 * 2 * math.pi
    cv.drawLine(cx, cy, cx + math.sin(ma) * (r - 62), cy - math.cos(ma) * (r - 62), P(NAVY, "stroke", 9))
    cv.drawLine(cx, cy, cx + math.sin(ha) * (r - 110), cy - math.cos(ha) * (r - 110), P(NAVY, "stroke", 16))
    cv.drawCircle(cx, cy, 15, P(NAVY))


def source_card(cv, lt, cy, title, sub, badge="plus", color=RED, w=800, start=0.0, sub_color=SKY_D):
    k = pop(lt, start, 0.4)
    if k <= 0:
        return
    cv.save(); cv.translate(W / 2, cy); cv.scale(k, k)
    rrect(cv, -w / 2, -110, w, 220, 46, fill=WHITE, stroke=NAVY, sw=7)
    bx = -w / 2 + 120
    cv.drawCircle(bx, 0, 74, P(color)); cv.drawCircle(bx, 0, 74, P(NAVY, "stroke", 7))
    if badge == "plus":
        rrect(cv, bx - 34, -12, 68, 24, 8, fill=WHITE); rrect(cv, bx - 12, -34, 24, 68, 8, fill=WHITE)
    elif badge == "moon":
        cv.drawCircle(bx - 6, 0, 36, P(WHITE)); cv.drawCircle(bx + 14, -10, 32, P(color))
    else:
        draw_text(cv, badge, bx, 14, 36, WHITE)
    draw_text(cv, title, bx + 100, -6, 56 if text_w(title, 56) < w - 330 else 46, NAVY, anchor="l")
    draw_text(cv, sub, bx + 100, 62, 38, sub_color, anchor="l")
    cv.restore()


def stamp(cv, lt, x, y, text, start, color=MINT, rot=-14, w=250):
    ks = pop(lt, start, 0.35)
    if ks <= 0:
        return
    cv.save(); cv.translate(x, y); cv.rotate(rot); cv.scale(ks, ks)
    pill(cv, 0, 0, w, 90, fill=color, stroke=NAVY, sw=6)
    draw_text(cv, text, 0, 16, 46, WHITE, outline=NAVY, ow=9)
    cv.restore()
```

## body.py
```python
"""몸속 회사 소품: 수용체 의자, 책상, 졸음 게이지, 벽시계 (캐릭터 본체는 chars.py)"""
import math
import skia
from lib import *

BRAIN, BRAIN_D, SUIT, ADEN, ADEN_D, BEAN, BEAN_L, TEAL, WOOD = (
    0xFFB8CB, 0xE88AA3, 0x55627F, 0xB79CFF, 0x7E62E0, 0x8B5A3C, 0xB57E57, 0x4FD1C5, 0xD9A066)


def draw_receptor(cv, x, y, s=1.0, glow=0.0, a=255):
    """수용체 의자: 받침이 있는 U자 자리. 원점 = 앉는 자리 중심"""
    cv.save(); cv.translate(x, y); cv.scale(s, s)
    if glow > 0:
        cv.drawCircle(0, 0, 70, P(YELLOW, a=90 * glow))
    cv.drawLine(0, 40, 0, 96, P(NAVY, "stroke", 16)); rrect(cv, -46, 92, 92, 18, 9, fill=NAVY, a=a)
    p = skia.Path(); p.moveTo(-58, -10); p.quadTo(-58, 44, 0, 44); p.quadTo(58, 44, 58, -10); p.lineTo(40, -10)
    p.quadTo(40, 24, 0, 24); p.quadTo(-40, 24, -40, -10); p.close()
    cv.drawPath(p, P(TEAL, a=a)); cv.drawPath(p, P(NAVY, "stroke", 6, a=a))
    cv.restore()


def desk(cv, y, x0=60, x1=1020):
    rrect(cv, x0, y, x1 - x0, 40, 14, fill=WOOD, stroke=NAVY, sw=7)
    rrect(cv, x0 + 30, y + 40, 30, 120, 8, fill=0xB98048, stroke=NAVY, sw=6)
    rrect(cv, x1 - 60, y + 40, 30, 120, 8, fill=0xB98048, stroke=NAVY, sw=6)


def meter(cv, x, y, w, val, label, color=ADEN, ghost=None, h=56):
    """가로 게이지. ghost: 점선으로 보이는 실제값"""
    rrect(cv, x, y, w, h, h / 2, fill=WHITE, stroke=NAVY, sw=6)
    pth = skia.Path(); pth.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), h / 2, h / 2))
    cv.save(); cv.clipPath(pth, doAntiAlias=True)
    if ghost is not None:
        g = P(color, a=90); cv.drawRect(skia.Rect.MakeXYWH(x, y, w * clamp(ghost), h), g)
    cv.drawRect(skia.Rect.MakeXYWH(x, y, w * clamp(val), h), P(color))
    cv.restore()
    if ghost is not None:
        d = P(NAVY, "stroke", 5); d.setPathEffect(skia.DashPathEffect.Make([10, 8], 0))
        cv.drawLine(x + w * clamp(ghost), y - 10, x + w * clamp(ghost), y + h + 10, d)
    rrect(cv, x, y, w, h, h / 2, stroke=NAVY, sw=6)
    draw_text(cv, label, x + 24, y + h / 2 + 14, 38, NAVY if val < 0.35 else WHITE, anchor="l",
              outline=None if val < 0.35 else NAVY, ow=7)


def wall_clock(cv, x, y, r, hour, minute=0):
    from common import clock_face
    clock_face(cv, x, y, r, hour, minute)
```

## engine.py
```python
import sys, json, math, wave, subprocess, random, importlib.util, os
import numpy as np
import skia
from scipy.signal import resample_poly, butter, lfilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import *

EP = os.path.abspath(sys.argv[1])
MODE = sys.argv[2]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SCR = _load("script", f"{EP}/script.py")
SCN = _load("ep_scenes", f"{EP}/scenes.py")
LONG = os.environ.get('FORMAT') == 'long'   # FORMAT=long → 1920x1080 가로 롱폼
CHUNKS, SCENES, top_tag = SCR.CHUNKS, SCN.SCENES, SCN.top_tag
background = getattr(SCN, 'background', None)
PAL = getattr(SCN, 'PAL', None)
from common import mixc
LW, LH = 1920, 1080
SC = 0.86
OX = (LW - 1080 * SC) / 2
OY = 20 - 230 * SC
OUT = f"{EP}/out"
os.makedirs(OUT, exist_ok=True)
MAN = json.load(open(f"{EP}/audio/manifest.json"))
DUR = {m["id"]: m["dur"] for m in MAN}

# ───────── 타임라인 ─────────
GAP, LEAD, TAIL = 0.15, 0.35, 1.5
audio_start, t = [], LEAD
for c in CHUNKS:
    audio_start.append(t)
    t += DUR[c["id"]] + GAP
END = audio_start[-1] + DUR[CHUNKS[-1]["id"]] + TAIL
scene_start = [0.0] + [a - 0.10 for a in audio_start[1:]]
scene_end_t = scene_start[1:] + [END]


def frame_index(tm):
    i = 0
    for k, s in enumerate(scene_start):
        if tm >= s:
            i = k
    return i


def draw_frame_short(cv, tm):
    i = frame_index(tm)
    ch = CHUNKS[i]
    name = ch["scene"]
    lt = tm - scene_start[i]
    dur = scene_end_t[i] - scene_start[i]
    prev = CHUNKS[i - 1]["scene"] if i > 0 else None
    background(cv, tm, name, prev, clamp(lt / 0.35))
    top_tag(cv, tm)
    SCENES[name](cv, lt, dur)
    st = tm - (audio_start[i] - 0.02)
    if st >= 0:
        draw_subtitle(cv, ch["disp"], st)
    # 마지막 페이드 아웃
    if tm > END - 0.5:
        a = clamp((tm - (END - 0.5)) / 0.5)
        cv.drawRect(skia.Rect.MakeWH(W, H), P(WHITE, a=255 * a))


def draw_frame_long(cv, tm):
    i = frame_index(tm)
    ch = CHUNKS[i]
    name = ch["scene"]
    lt = tm - scene_start[i]
    dur = scene_end_t[i] - scene_start[i]
    top0, bot0 = PAL[name]
    tr = clamp(lt / 0.35)
    if i > 0 and tr < 1:
        t1, b1 = PAL[CHUNKS[i - 1]["scene"]]
        top0, bot0 = mixc(t1, top0, tr), mixc(b1, bot0, tr)
    p = P(WHITE)
    p.setShader(lin_grad(0, 0, 0, LH, top0, bot0))
    cv.drawRect(skia.Rect.MakeWH(LW, LH), p)
    for k in range(22):   # 떠다니는 장식
        seed = k * 97.13
        x = (math.sin(seed) * 0.5 + 0.5) * LW
        y = ((math.cos(seed * 1.7) * 0.5 + 0.5) * LH - tm * (18 + (k % 4) * 9)) % (LH + 160) - 80
        r = 16 + (k % 5) * 8
        cv.drawCircle(x + math.sin(tm * 0.8 + k) * 18, y, r, P(WHITE, "stroke", 5, a=80) if k % 2 else P(WHITE, a=70))
    rrect(cv, OX - 14, 6, 1080 * SC + 28, 884, 44, fill=WHITE, a=70)
    cv.save()
    cv.translate(OX, OY); cv.scale(SC, SC)
    cv.clipRect(skia.Rect.MakeLTRB(0, 230, 1080, 1240))
    SCENES[name](cv, lt, dur)
    cv.restore()
    cv.save(); cv.translate(-9, -56); cv.scale(0.7, 0.7); top_tag(cv, tm); cv.restore()
    side_panels(cv, i, tm)
    st = tm - (audio_start[i] - 0.02)
    if st >= 0:
        nl = ch["disp"].count("\n") + 1
        draw_subtitle(cv, ch["disp"], st, cy=965 if nl < 3 else 948, size=68 if nl < 3 else 50, cx=LW / 2, maxw=1700)
    if tm > END - 0.5:
        cv.drawRect(skia.Rect.MakeWH(LW, LH), P(WHITE, a=255 * clamp((tm - (END - 0.5)) / 0.5)))


CHAPTERS = []
for _c in CHUNKS:
    if _c.get("chapter") and _c["chapter"] not in CHAPTERS:
        CHAPTERS.append(_c["chapter"])


def side_panels(cv, i, tm):
    """롱폼 좌측: 챕터 목록(현재 강조), 우측: 최근 메모 카드"""
    cur = None
    note = None
    for k in range(i + 1):
        cur = CHUNKS[k].get("chapter") or cur
        note = CHUNKS[k].get("note") or note
    if CHAPTERS:
        x, y0 = 60, 210
        for j, chp in enumerate(CHAPTERS):
            on = chp == cur
            y = y0 + j * 92
            w = min(400, text_w(chp, 34) + 60)
            pill(cv, x + w / 2, y, w, 70, fill=YELLOW if on else WHITE, stroke=NAVY, sw=5 if on else 3, a=255 if on else 170)
            draw_text(cv, chp, x + w / 2, y + 12, 34, NAVY, a=255 if on else 150)
    if note:
        k = 0
        for kk in range(i, -1, -1):
            if CHUNKS[kk].get("note"):
                k = kk
                break
        age = tm - scene_start[k]
        a = clamp(age / 0.4)
        x, y, w = 1452, 210, 420
        f = font(32)
        words, lines, line = note.split(" "), [], ""
        for wd in words:
            t = (line + " " + wd).strip()
            if f.measureText(t) > w - 50 and line:
                lines.append(line); line = wd
            else:
                line = t
        lines.append(line)
        h = 90 + 46 * len(lines)
        rrect(cv, x, y - 40, w, h, 30, fill=0xFFF8E1, stroke=NAVY, sw=5, a=255 * a)
        draw_text(cv, "MEMO" if getattr(SCR, "LANG", "ko") == "en" else "메모", x + 30, y + 6, 30, RED, anchor="l", a=255 * a)
        for j, ln in enumerate(lines):
            draw_text(cv, ln, x + 30, y + 56 + j * 46, 32, NAVY, anchor="l", a=255 * a)


draw_frame = draw_frame_long if LONG else draw_frame_short


def new_surface():
    return skia.Surface(LW, LH) if LONG else skia.Surface(W, H)


def grab(surface):
    img = surface.makeImageSnapshot()
    return img.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)


# ───────── 오디오 ─────────
SR = 44100


def env_pluck(n, decay):
    x = np.arange(n) / SR
    return np.exp(-x * decay)


def tone(freq, dur, decay=8, kind="sine", vol=1.0):
    n = int(SR * dur)
    x = np.arange(n) / SR
    if kind == "sine":
        w = np.sin(2 * np.pi * freq * x) + 0.25 * np.sin(2 * np.pi * freq * 2 * x)
    elif kind == "tri":
        w = 2 * np.abs(2 * ((freq * x) % 1) - 1) - 1
    else:
        w = np.sin(2 * np.pi * freq * x)
    a = np.minimum(1, x / 0.004)
    return vol * w * env_pluck(n, decay) * a


def sfx_pop(f0=520, f1=980, dur=0.13):
    n = int(SR * dur)
    x = np.arange(n) / SR
    f = np.linspace(f0, f1, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return 0.5 * np.sin(ph) * np.exp(-x * 22) * np.minimum(1, x / 0.003)


def sfx_whoosh(dur=0.35):
    n = int(SR * dur)
    rng = np.random.default_rng(3)
    nz = rng.standard_normal(n)
    b, a = butter(2, [600 / (SR / 2), 3500 / (SR / 2)], btype="band")
    nz = lfilter(b, a, nz)
    x = np.linspace(0, 1, n)
    return 0.22 * nz * np.sin(np.pi * x) ** 2


def sfx_ding(f=880, dur=0.6):
    return 0.35 * (tone(f, dur, 6) + 0.5 * tone(f * 1.5, dur, 7))


def sfx_down(dur=0.16):
    return sfx_pop(700, 260, dur) * 0.9


def sfx_tick():
    n = int(SR * 0.05)
    x = np.arange(n) / SR
    return 0.35 * np.sin(2 * np.pi * 1800 * x) * np.exp(-x * 90)


def sfx_thud():
    n = int(SR * 0.3)
    x = np.arange(n) / SR
    return 0.7 * np.sin(2 * np.pi * (110 - 60 * x) * x) * np.exp(-x * 14)


def sfx_sparkle():
    out = np.zeros(int(SR * 0.7))
    for k, f in enumerate((1318, 1568, 1976, 2349)):
        s = tone(f, 0.3, 10, vol=0.18)
        o = int(SR * 0.06 * k)
        out[o:o + len(s)] += s[: len(out) - o]
    return out


def sfx_boop(f0=420, f1=300, dur=0.2):
    return sfx_pop(f0, f1, dur) * 0.8


NOTE = lambda n: 440.0 * 2 ** ((n - 69) / 12)


GEN = dict(pop=sfx_pop, whoosh=sfx_whoosh, ding=sfx_ding, down=sfx_down, tick=sfx_tick, thud=sfx_thud,
           sparkle=sfx_sparkle, boop=sfx_boop, note=NOTE)


def sfx_events():
    S = {c["scene"]: scene_start[i] for i, c in enumerate(CHUNKS)}
    D = {c["scene"]: DUR[c["id"]] for c in CHUNKS}
    ev = [(scene_start[i], sfx_whoosh()) for i in range(1, len(CHUNKS))]
    ev += SCN.sfx(S, D, GEN)
    return ev


def bgm(total, bpm=108, seed=7):
    out = np.zeros(int(SR * total))
    eighth = 60 / bpm / 2
    chords = [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)]  # C G Am F
    bass = [36, 31, 33, 29]
    rng = random.Random(seed)
    pent = [72, 74, 76, 79, 81, 84]
    nsteps = int(total / eighth)
    for k in range(nsteps):
        t0 = k * eighth
        bar = (k // 8) % 4
        ch = chords[bar]
        pos = k % 8
        note = ch[[0, 1, 2, 1, 0, 1, 2, 1][pos]] + 12
        s = tone(NOTE(note), 0.5, 7, vol=0.5)
        o = int(t0 * SR)
        out[o:o + len(s)] += s[: len(out) - o]
        if pos in (0, 4):
            s = tone(NOTE(bass[bar]), 0.6, 4, vol=0.8)
            out[o:o + len(s)] += s[: len(out) - o]
        if pos in (2, 6) and rng.random() < 0.65:
            s = tone(NOTE(rng.choice(pent)), 0.4, 6, "tri", vol=0.32)
            out[o:o + len(s)] += s[: len(out) - o]
        if pos % 2 == 1:
            n = int(SR * 0.03)
            x = np.arange(n) / SR
            tk = 0.08 * np.random.default_rng(k).standard_normal(n) * np.exp(-x * 120)
            out[o:o + n] += tk[: len(out) - o]
    out *= np.minimum(1, np.arange(len(out)) / (SR * 0.5))
    out *= np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0))
    return out / (np.abs(out).max() + 1e-9)


def build_audio(path):
    total = END
    n = int(SR * total)
    voice = np.zeros(n)
    for i, c in enumerate(CHUNKS):
        with wave.open(f"{EP}/audio/{c['id']}.wav") as w:
            sr = w.getframerate()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
        if sr != SR:
            from math import gcd
            g = gcd(SR, sr)
            x = resample_poly(x, SR // g, sr // g)
        o = int(audio_start[i] * SR)
        voice[o:o + len(x)] += x[: n - o]
    voice /= (np.abs(voice).max() + 1e-9)
    voice *= 0.9
    fx = np.zeros(n)
    for t0, s in sfx_events():
        o = int(t0 * SR)
        if o >= n:
            continue
        fx[o:o + len(s)] += s[: n - o]
    music = bgm(total, getattr(SCN, 'BGM_BPM', 108), getattr(SCN, 'BGM_SEED', 7))
    mix = voice + 0.55 * fx + 0.11 * music
    mix = np.clip(mix / max(1.0, np.abs(mix).max()), -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


def main():
    mode = MODE
    if mode == "preview":
        for tt in sys.argv[3:]:
            tm = float(tt)
            s = new_surface()
            draw_frame(s.getCanvas(), tm)
            s.makeImageSnapshot().save(f"{OUT}/prev_{tm:05.2f}.png", skia.kPNG)
        print("END", round(END, 2), "scenes", [(c["scene"], round(scene_start[i], 2)) for i, c in enumerate(CHUNKS)])
    elif mode == "audio":
        build_audio(f"{OUT}/mix.wav")
        print("audio ok", round(END, 2))
    elif mode == "full":
        nframes = int(END * FPS)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{LW}x{LH}" if LONG else f"{W}x{H}",
               "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
               "-pix_fmt", "yuv420p", f"{OUT}/video_only.mp4"]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        s = new_surface()
        cv = s.getCanvas()
        for f in range(nframes):
            cv.clear(skia.ColorWHITE)
            draw_frame(cv, f / FPS)
            pr.stdin.write(np.ascontiguousarray(grab(s)).tobytes())
            if f % 300 == 0:
                print("frame", f, "/", nframes, flush=True)
        pr.stdin.close()
        pr.wait()
        print("video ok")
    elif mode == "mux":
        name = sys.argv[3]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{OUT}/video_only.mp4", "-i", f"{OUT}/mix.wav",
                        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", "-shortest", f"{OUT}/{name}"], check=True)
        print("mux ok", name)


main()
```

## tts.py
```python
"""사용: [REUSE=<롱폼폴더>] python3 -I tts.py <episode_dir> [sid speed steps]
→ <ep>/audio/*.wav + manifest.json, 받아쓰기(ASR) 검증. script.py의 LANG('ko'|'en'), 조각별 sid/speed 지원"""
import sys, os, json, wave, shutil, importlib.util, numpy as np, scipy.signal as sg, sherpa_onnx as so
B = "/home/claude/models"
ST = f"{B}/sherpa-onnx-supertonic-tts-int8-2026-03-06"
AS = f"{B}/sherpa-onnx-zipformer-korean-2024-06-24"
MS = f"{B}/sherpa-onnx-moonshine-tiny-en-int8"


def load_asr_ko():
    return so.OfflineRecognizer.from_transducer(
        encoder=f"{AS}/encoder-epoch-99-avg-1.int8.onnx", decoder=f"{AS}/decoder-epoch-99-avg-1.int8.onnx",
        joiner=f"{AS}/joiner-epoch-99-avg-1.int8.onnx", tokens=f"{AS}/tokens.txt", num_threads=2,
        sample_rate=16000, feature_dim=80, decoding_method="greedy_search", modeling_unit="bpe", bpe_vocab=f"{AS}/bpe.model")


def load_asr_en():
    return so.OfflineRecognizer.from_moonshine(preprocessor=f"{MS}/preprocess.onnx", encoder=f"{MS}/encode.int8.onnx",
                                               uncached_decoder=f"{MS}/uncached_decode.int8.onnx",
                                               cached_decoder=f"{MS}/cached_decode.int8.onnx", tokens=f"{MS}/tokens.txt", num_threads=2)


def asr(rec, x, sr):
    s = rec.create_stream(); s.accept_waveform(sr, x.astype(np.float32)); rec.decode_stream(s); return s.result.text


def lev(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1]


def make_supertonic():
    m = so.OfflineTtsSupertonicModelConfig(
        duration_predictor=f"{ST}/duration_predictor.int8.onnx", text_encoder=f"{ST}/text_encoder.int8.onnx",
        vector_estimator=f"{ST}/vector_estimator.int8.onnx", vocoder=f"{ST}/vocoder.int8.onnx",
        tts_json=f"{ST}/tts.json", unicode_indexer=f"{ST}/unicode_indexer.bin", voice_style=f"{ST}/voice.bin")
    cfg = so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=m, num_threads=2, provider="cpu"))
    return so.OfflineTts(cfg)


EP = sys.argv[1]
SID = int(sys.argv[2]) if len(sys.argv) > 2 else 0
SPEED = float(sys.argv[3]) if len(sys.argv) > 3 else 1.1
STEPS = int(sys.argv[4]) if len(sys.argv) > 4 else 8
spec = importlib.util.spec_from_file_location("script", f"{EP}/script.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
LANG = getattr(m, "LANG", "ko")
if LANG == "en":
    norm = lambda t: "".join(ch for ch in t.lower() if "a" <= ch <= "z")
else:
    norm = lambda t: "".join(ch for ch in t if "가" <= ch <= "힣")
cer = lambda ref, hyp: lev(norm(ref), norm(hyp)) / max(1, len(norm(ref)))
REUSE = os.environ.get("REUSE")   # 롱폼 폴더: 같은 id 음성을 그대로 재사용(쇼츠를 롱폼에서 잘라낼 때)
RU = {o["id"]: o for o in json.load(open(f"{REUSE}/audio/manifest.json"))} if REUSE else {}
os.makedirs(f"{EP}/audio", exist_ok=True)
tts = make_supertonic(); rec = load_asr_en() if LANG == "en" else load_asr_ko(); out, cs = [], []
for c in m.CHUNKS:
    if c["id"] in RU:
        shutil.copy(f"{REUSE}/audio/{c['id']}.wav", f"{EP}/audio/{c['id']}.wav"); out.append(RU[c["id"]])
        print(c["id"], "reused", flush=True); continue
    g = so.GenerationConfig(); g.sid = c.get("sid", SID); g.speed = c.get("speed", SPEED); g.num_steps = STEPS; g.extra = {"lang": LANG}
    a = tts.generate(c["tts"], g)
    x = np.asarray(a.samples, np.float32); sr = a.sample_rate
    thr = 0.012 * max(1e-6, np.abs(x).max()); idx = np.where(np.abs(x) > thr)[0]
    if len(idx): x = x[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
    hyp = asr(rec, sg.resample_poly(x, 16000, sr), 16000); cs.append(cer(c["tts"], hyp))
    with wave.open(f"{EP}/audio/{c['id']}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    out.append(dict(id=c["id"], dur=len(x) / sr, sr=sr)); print(c["id"], round(len(x) / sr, 2), "CER", round(cs[-1], 2), hyp, flush=True)
json.dump(out, open(f"{EP}/audio/manifest.json", "w"))
print("total speech", round(sum(o["dur"] for o in out), 1), "mean CER", round(float(np.mean(cs)) if cs else 0, 3))
```