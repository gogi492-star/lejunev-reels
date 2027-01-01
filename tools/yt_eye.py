"""유튜브 '디자이너의 눈' 쇼츠(1080x1920, 24.5초). 가방 한 점을 가까이 보며 연필 선으로 설명한다.
쓰는 법: python3 tools/yt_eye.py 폴더 글씨체폴더 [미리]   글씨체폴더: kr.ttf(Noto Sans KR), en.ttf, eni.ttf(Bodoni Moda)
폴더/config.json: {"scenes":[앞 넷: {"title","shots":[{"img","cam":[[x,y,너비],[x,y,너비]],"box":"full|inset","line":[[x,y]..],"at":선 시작 초}],"cut":둘째 사진 초}, 마지막: {"title","shots"}]}
cam은 원본 좌표. 대표님이 2027-01-01에 좋다고 하신 1편의 틀을 옮긴 것."""
import json, math, os, subprocess, sys, tempfile, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, FPS, TOTAL = 1080, 1920, 30, 24.5
PAPER, INK, SUB, DARK, WT = (240, 236, 229), (38, 32, 28), (140, 126, 112), (52, 40, 32), (248, 244, 238)
C = [0, 4.5, 9.0, 12.7, 17.5]; END, FADE = 21.9, .45       # 장면이 바뀌는 때. 목소리는 0.7, 5.0, 9.5, 13.0, 18.0초
D, FD = sys.argv[1], sys.argv[2]; SC = json.load(open(D + "/config.json"))["scenes"]; IM = {}
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def kr(z, w):
    f = ImageFont.truetype(FD + "/kr.ttf", z); f.set_variation_by_axes([w]); return f
def en(z, it=True):
    f = ImageFont.truetype(FD + ("/eni.ttf" if it else "/en.ttf"), z); f.set_variation_by_axes([28 if z > 60 else 11, 400]); return f
def text(m, xy, s, f, c, a=1.0, anchor="la", sp=20, rise=0):
    if a <= 0: return
    o = Image.new("L", m.size, 0); g = ImageDraw.Draw(o); x, y = xy
    for ln in s.split("\n"):
        assert f.getlength(ln) < 960, ln
        g.text((x, y + rise * (1 - a)), ln, font=f, fill=int(255 * a), anchor=anchor); y += f.size + sp
    m.paste(c, (0, 0), o)
def smooth(P):          # 점 사이를 부드러운 곡선으로 잇는다
    P = [np.array(p, float) for p in P]; Q = [P[0]] + P + [P[-1]]; out = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        for t in np.linspace(0, 1, 14, endpoint=False): out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(P[-1])]
def shot(k, t, w, h):   # 천천히 움직이는 사진과 연필 선
    if k["img"] not in IM: IM[k["img"]] = Image.open(f"{D}/{k['img']}.jpg").convert("RGB")
    s = IM[k["img"]]; e = ease(t / 5.2); cx, cy, vw = (a + (b - a) * e for a, b in zip(*k["cam"])); vh = vw * h / w
    assert vh <= s.height and vw <= s.width, k
    x = min(max(cx - vw / 2, 0), s.width - vw); y = min(max(cy - vh / 2, 0), s.height - vh); m = s.resize((w, h), Image.BICUBIC, (x, y, x + vw, y + vh))
    p = ease((t - k.get("at", .9)) / 1.3)
    if k.get("line") and p > 0:
        q = [((a - x) * w / vw * 2, (b - y) * w / vw * 2) for a, b in (smooth(k["line"]) if k.get("curve") else k["line"])]
        left = sum(math.dist(a, b) for a, b in zip(q, q[1:])) * p; o = Image.new("L", (w * 2, h * 2), 0); g = ImageDraw.Draw(o)
        for a, b in zip(q, q[1:]):
            d = math.dist(a, b); r = min(1, left / max(d, 1e-6)); z = (a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r); g.line((*a, *z), fill=245, width=10)
            for c in (a, z): g.ellipse((c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5), fill=245)
            left -= d
            if left <= 0: break
        m.paste(WT, (0, 0), o.resize(m.size, Image.LANCZOS))
    return m
def scene(i, t):
    k = SC[i]; u = t - C[i]
    if i < 4:
        m = Image.new("RGB", (W, H), PAPER); j = int(len(k["shots"]) > 1 and u >= k["cut"]); s = k["shots"][j]; u2 = u - (k["cut"] if j else 0)
        if s.get("box") == "inset": m.paste(shot(s, u2, 920, 940), (80, 620))
        else: m.paste(shot(s, u2, 1080, 1400), (0, 520))
        text(m, (80, 150), "Designer's Eye", en(46), SUB); text(m, (80, 235), k["title"], kr(78, 380), INK, 1 if i == 0 else ease(u / .5), sp=24, rise=14); return m
    m = Image.new("RGB", (W, H), DARK); m.paste(shot(k["shots"][0], u, 800, 1000), (140, 230)); b = ease((t - END) / .6)
    text(m, (540, 1310), k["title"], kr(64, 320), WT, ease(u / .6) * (1 - ease((t - END + .5) / .5)), "ma", 22, 14)
    text(m, (540, 1300), "Design Note", en(104, False), WT, b, "ma"); text(m, (540, 1450), "리쥬네브 디자인노트", kr(42, 300), (205, 190, 174), b, "ma"); return m
def frame(t):
    i = max(j for j in range(5) if t >= C[j]); m = scene(i, t)
    return Image.blend(scene(i - 1, t), m, ease((t - C[i]) / FADE)) if i and t - C[i] < FADE else m
def raw(n): return frame(n / FPS).tobytes()
def piano(p):           # 직접 만든 잔잔한 피아노. 목소리 뒤에 깔릴 크기
    R = 48000; n = int(TOTAL * R); rng = np.random.default_rng(3); mu = np.zeros((n + 4 * R, 2))
    def note(t, midi, v, pan):
        hz = 440 * 2 ** ((midi - 69) / 12); d = 4.2; x = np.arange(int(d * R)) / R
        y = sum(a * np.sin(2 * np.pi * hz * h * (1 + .0004 * h * h) * x) * np.exp(-x * (1 + .9 * h)) for h, a in ((1, 1), (2, .32), (3, .10), (4, .04)))
        y *= (1 - np.exp(-x * 160)) * np.minimum(1, (d - x) / .3) * v; i = int(t * R); e = min(len(mu), i + len(y)); mu[i:e, 0] += y[:e - i] * (1 - pan); mu[i:e, 1] += y[:e - i] * pan
    B = 60 / 66; CH = [(41, 60, 64, 67), (45, 60, 64, 71), (36, 59, 64, 67), (43, 59, 62, 69)]; t, k = .05, 0
    while t < TOTAL - 1.5:
        c = CH[k % 4]; note(t, c[0], .55, .5)
        for j, (b, x) in enumerate(((.5, c[1]), (1, c[2]), (1.5, c[3]), (2.5, c[2] + 12))): note(t + b * B + rng.uniform(-.012, .012), x, .30 if j < 3 else .16, .4 + .07 * j)
        t += 4 * B; k += 1
    N = 1 << 21; out = mu.copy(); rt = int(1.8 * R)
    for c in range(2):
        ir = np.convolve(rng.standard_normal(rt) * np.exp(-np.arange(rt) / R * 3.6), np.ones(24) / 24, "same"); ir /= np.sqrt((ir ** 2).sum())
        out[:, c] += .38 * np.fft.irfft(np.fft.rfft(mu[:, c], N) * np.fft.rfft(ir, N), N)[:len(mu)]
    out = out[:n] / np.abs(out[:n]).max(); f = int(1.6 * R); out[-f:] *= (np.linspace(1, 0, f) ** 1.5)[:, None]
    with wave.open(p, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((out * .16 * 32767).astype(np.int16).tobytes())
if __name__ == "__main__":
    if sys.argv[3:] == ["미리"]:
        T = [1, 4, 7, 8.6, 11, 12.4, 15, 17, 19.5, 23.8]; s = Image.new("RGB", (1650, 1170), "white")
        for i, t in enumerate(T): s.paste(frame(t).resize((324, 576), Image.LANCZOS), (i % 5 * 330, i // 5 * 585))
        s.save(D + "/미리보기.jpg", quality=90); sys.exit()
    a = tempfile.mkdtemp() + "/a.wav"; piano(a)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", a, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", D + "/voice_base.mp4"], stdin=subprocess.PIPE)
    with Pool() as q:
        for b in q.imap(raw, range(int(TOTAL * FPS)), 8): p.stdin.write(b)
    p.stdin.close(); assert p.wait() == 0; print(D, TOTAL)
