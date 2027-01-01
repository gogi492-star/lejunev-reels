"""뉴스·다큐 쇼츠(1080x1920). 쓰는 법: python3 tools/yt_doc.py 폴더 글씨체폴더 [미리]   글씨체: krs.ttf(Noto Serif KR), kr.ttf(Noto Sans KR), en.ttf(Bodoni Moda)
폴더/config.json: {"total","style":"doc|news","shots":[...]} 폴더/대사.json: [{"at","max","say","cap"}] cap은 화면 자막(줄바꿈 \\n)
shot: {"t":시작 초,"img","mode":"cover|obj|card|split|end","cam":[[fx,fy,배율],[fx,fy,배율]],"label","year","count":[끝 숫자,"단위","설명","출처"],"cut":true면 겹치지 않고 바로 바뀜}"""
import json, os, subprocess, sys, tempfile, wave
from functools import lru_cache
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, FPS = 1080, 1920, 30; D, FD = sys.argv[1], sys.argv[2]
Z = json.load(open(D + "/config.json")); SH = Z["shots"]; SAY = json.load(open(D + "/대사.json")); TOTAL = Z["total"]; NEWS = Z["style"] == "news"
WT, INK, CREAM, RED, DARK = (250, 246, 240), (34, 28, 25), (241, 236, 228), (158, 44, 32), (30, 23, 20)
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def out(x): return 1 - (1 - min(max(x, 0), 1)) ** 4
@lru_cache(99)
def font(n, z, w):
    f = ImageFont.truetype(f"{FD}/{n}.ttf", z); f.set_variation_by_axes([28, w] if n == "en" else [w]); return f
@lru_cache(99)
def im(n): return Image.open(f"{D}/{n}.jpg").convert("RGB")
def text(m, x, y, s, f, c, a=1.0, anchor="la", sp=18, rise=0):
    if a <= 0: return
    o = Image.new("L", m.size, 0); g = ImageDraw.Draw(o)
    for ln in s.split("\n"):
        assert f.getlength(ln) <= 980, ln
        g.text((x, y + rise * (1 - a)), ln, font=f, fill=int(255 * a), anchor=anchor); y += f.size + sp
    m.paste(c, (0, 0), o)
def cover(s, w, h, cam, e):
    fx, fy, z = (a + (b - a) * e for a, b in zip(*cam)); r = max(w / s.width, h / s.height) * z; cw, ch = w / r, h / r
    x = min(max(fx * s.width - cw / 2, 0), s.width - cw); y = min(max(fy * s.height - ch / 2, 0), s.height - ch); return s.resize((w, h), Image.BICUBIC, (x, y, x + cw, y + ch))
@lru_cache(9)
def soft(w, h):         # 유물 사진의 네모난 가장자리를 바탕에 녹인다
    k = 50; o = Image.new("L", (w, h), 0); o.paste(255, (k, k, w - k, h - k)); return o.filter(ImageFilter.GaussianBlur(k / 2))
@lru_cache(99)
def edge(n):
    a = np.asarray(im(n).resize((60, 60))); return tuple(int(v) for v in np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), 0))
def lite(k): return k.get('mode') in ('card', 'end') and NEWS or k.get('mode') == 'obj' and sum(edge(k['img'])) > 420     # 밝은 바탕이면 진한 글씨
@lru_cache(3)
def shade(top, bot):
    y = np.arange(H); a = np.clip((y - 980) / 560, 0, 1) * bot + np.clip((430 - y) / 430, 0, 1) * top; return Image.fromarray(np.repeat(np.clip(a, 0, 255).astype(np.uint8)[:, None], W, 1))
def pic(k, u, n):
    cam = k.get("cam", [[.5, .5, 1.02], [.5, .5, 1.12]]); e = u / max(n, .1); e = min(e, 1); kick = .10 * (1 - out(u / .35)); cam = [[*c[:2], c[2] + kick] for c in cam]; md = k.get("mode", "cover")
    if md == "cover": return cover(im(k["img"]), W, H, cam, e)
    if md == "obj":     # 유물 하나를 바탕색 위에 크게
        m = Image.new("RGB", (W, H), edge(k["img"])); s = im(k["img"]); z = min(k.get("w", 980), k.get("h", 820) * s.width / s.height) * (1 + .07 * e + kick); w, h = int(z), int(z * s.height / s.width); m.paste(s.resize((w, h), Image.BICUBIC), (W // 2 - w // 2, k.get("y", 830) - h // 2), soft(w, h)); return m
    if md == "split":   # 위아래로 견주기
        m = Image.new("RGB", (W, H), CREAM); a = int(960 * out(u / .5)); q = im(k["img2"])
        m.paste(cover(im(k["img"]), W, 955, cam, e), (0, 0)); m.paste(cover(q, W, 965, k.get("cam2", cam), e), (0, H - a if a < 960 else 965 - 5)); return m
    m = Image.new("RGB", (W, H), CREAM if NEWS else DARK)
    if md == "card": m.paste(cover(im(k["img"]), 920, 760, cam, e), (80, 700 + int(60 * (1 - out(u / .5)))))
    return m
def scene(i, t):
    k = SH[i]; u = t - k["t"]; n = (SH[i + 1]["t"] if i + 1 < len(SH) else TOTAL) - k["t"]; md = k.get("mode", "cover"); m = pic(k, u, n); flat = md in ("card", "end")
    if not flat and not lite(k): m.paste((14, 10, 8), (0, 0), shade(k.get("top", 120), 215))
    c = INK if lite(k) or k.get("top") == 0 else WT       # 밝은 그림은 top:0으로 위 글씨를 진하게
    if NEWS:
        g = ImageDraw.Draw(m); g.rectangle((80, 176, 98, 218), fill=RED); text(m, 118, 170, Z["brand"], font("kr", 38, 700), c); text(m, 1000, 170, Z["date"], font("kr", 34, 400), c, anchor="ra")
    if k.get("year"): text(m, k.get("x", 76), 250 if NEWS else 170, k["year"], font("en", 190 if len(k["year"]) < 6 else 130, 400), c, ease(u / .5), rise=30)
    if k.get("label"): text(m, k.get("x", 76) + 8, k.get("ly", 400), k["label"], font("kr", 36, 400), c, ease((u - .25) / .5) * .92, sp=12)
    if k.get("count"):
        v, unit, d, src = k["count"]; text(m, 72, 560, f"{round(v * out(u / 1.5)):,}{unit}", font("en" if unit in "%" else "krs", 270 if unit in "%" else 240, 500), RED, anchor="ls"); text(m, 80, 612, d, font("kr", 42, 600), c, ease((u - .2) / .4)); text(m, 80, 1478, src, font("kr", 28, 400), (120, 110, 100), 1)
    if k.get("pair"): ImageDraw.Draw(m).rectangle((0, 860, 250, 1060), fill=CREAM); text(m, 48, 880, k["pair"][0], font("kr", 44, 700), INK); text(m, 48, 985, k["pair"][1], font("kr", 44, 700), RED)
    if md == "end": text(m, 540, 640, k["big"], font("krs", 84, 600), c, ease(u / .5), "ma", 34, 24); text(m, 540, 1180, "Design Note", font("en", 92, 400), c, ease((u - 1.2) / .6), "ma"); text(m, 540, 1310, "리쥬네브 디자인노트", font("kr", 38, 400), c, ease((u - 1.2) / .6) * .8, "ma")
    return m
def frame(t):
    i = max(j for j, k in enumerate(SH) if t >= k["t"]); m = scene(i, t); k = SH[i]; u = t - k["t"]
    if i and not k.get("cut") and u < .3: m = Image.blend(scene(i - 1, t), m, ease(u / .3))
    for j, s in enumerate(SAY):
        end = min(s["at"] + s["max"] + .2, SAY[j + 1]["at"] - .08 if j + 1 < len(SAY) else TOTAL)
        if s["at"] - .15 <= t < end and s.get("cap"):
            flat = k.get("mode") in ("card", "end"); ln = s["cap"].count("\n") + 1; hook = j == 0
            text(m, 80, (1180 if hook else 1290) if not flat else 1540, s["cap"], font("krs", 84 if hook else 66, 700 if hook else 600), INK if lite(k) else WT, 1 if hook else ease((t - s["at"] + .15) / .25), sp=24, rise=16)
    return m
def raw(n): return frame(n / FPS).tobytes()
def music(p):           # 직접 만든 음악: 낮은 화음, 튕기는 소리, 가벼운 박자, 장면이 바뀔 때 바람 소리
    R = 48000; n = int(TOTAL * R); y = np.zeros(n + 5 * R); rng = np.random.default_rng(5); bpm = 104 if NEWS else 84; B = 60 / bpm; hz = lambda q: 440 * 2 ** ((q - 69) / 12)
    def add(t, s): i = int(t * R); e = min(len(y), i + len(s)); y[i:e] += s[:e - i]
    def pluck(t, q, v): x = np.arange(int(1.1 * R)) / R; add(t, v * np.exp(-x * 5.5) * (1 - np.exp(-x * 900)) * sum(np.sin(2 * np.pi * hz(q) * h * x) / h ** 1.7 for h in range(1, 6)))
    def pad(t, qs, d, v): x = np.arange(int(d * R)) / R; e = np.minimum(1, x / .8) * np.minimum(1, (d - x) / .8); add(t, v * e * sum(np.sin(2 * np.pi * hz(q) * x * (1 + w)) for q in qs for w in (-.0015, .0015)))
    def kick(t, v): x = np.arange(int(.3 * R)) / R; add(t, v * np.exp(-x * 13) * np.sin(2 * np.pi * (48 * x + 5 * (1 - np.exp(-x * 28)))))
    def hat(t, v): x = np.arange(int(.07 * R)) / R; add(t, v * np.exp(-x * 70) * np.diff(rng.standard_normal(len(x) + 1)))
    CH = [(38, 62, 65, 69), (34, 62, 65, 70), (41, 60, 65, 69), (36, 60, 64, 67)] if not NEWS else [(40, 64, 67, 71), (36, 64, 67, 72), (43, 62, 67, 71), (38, 62, 66, 69)]
    for b in range(int((TOTAL - 2.2) / B)):
        c = CH[b // 4 % 4]; t = b * B
        if b % 4 == 0: pad(t, c[:1] + tuple(q - 12 for q in c[1:]), 4 * B + .8, .055)
        for h, q in ((0, c[1 + b % 3]), (.5, c[1 + (b + 1) % 3] + (12 if b % 2 else 0))): pluck(t + h * B, q, .16 if h else .2)
        if t > SAY[1]["at"] - .4:
            if b % 2 == 0: kick(t, .5 if NEWS else .32)
            hat(t + .5 * B, .10 if NEWS else .05)
            if NEWS: hat(t, .05)
    for k in SH[1:]:
        if k.get("cut"): hat(k["t"], .2); continue
        x = np.arange(int(.5 * R)) / R; w = np.convolve(rng.standard_normal(len(x)), np.ones(14) / 14, "same"); add(max(0, k["t"] - .3), .30 * np.sin(np.pi * x / .5) ** 3 * w)
    for k in SH:
        if k.get("count"):
            for q in np.linspace(0, 1, 18) ** 1.8 * 1.4: hat(k["t"] + q, .14)
    y = np.tanh(y[:n] / np.abs(y[:n]).max() * 1.3); y /= np.abs(y).max(); f = int(1.8 * R); y[-f:] *= np.linspace(1, 0, f) ** 1.5
    with wave.open(p, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((y * .17 * 32767).astype(np.int16).tobytes())
if __name__ == "__main__":
    if sys.argv[3:] == ["미리"]:
        T = [min(k["t"] + min(1.6, ((SH[i + 1]["t"] if i + 1 < len(SH) else TOTAL) - k["t"]) * .8), TOTAL - .1) for i, k in enumerate(SH)]; s = Image.new("RGB", (7 * 290, -(-len(T) // 7) * 515), "white")
        for i, t in enumerate(T): s.paste(frame(t).resize((286, 508), Image.LANCZOS), (i % 7 * 290, i // 7 * 515))
        s.save(D + "/미리보기.jpg", quality=90); sys.exit()
    a = tempfile.mkdtemp() + "/a.wav"; music(a)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", a, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", D + "/voice_base.mp4"], stdin=subprocess.PIPE)
    with Pool() as q:
        for b in q.imap(raw, range(round(TOTAL * FPS)), 8): p.stdin.write(b)
    p.stdin.close(); assert p.wait() == 0; print(D, TOTAL)
