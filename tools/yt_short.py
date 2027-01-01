"""유튜브 쇼츠 만들기 (1080x1920). 쓰는 법: python3 tools/yt_short.py 폴더/config.json 글씨체폴더
config: {"out","music","scenes":[{"sec","kind":"pattern|bars|photo","small","big":[줄],"note","img":[..],"bars":[[이름,값],..]}]}
글씨체는 Pretendard(npm pack pretendard). 목소리는 넣지 않는다(대표님이 직접 녹음)."""
import json, sys, os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel_engine

W, H, FPS, HEAD = 1080, 1920, 30, 520
CREAM, INK, RUST = (250, 243, 232), (58, 36, 24), (190, 84, 38)

def fawn(w, h, seed=3):
    """아기 사슴 등 같은 갈색 털에 흰 점. 캐릭터는 그리지 않는다."""
    r = np.random.default_rng(seed)
    n = Image.fromarray(r.integers(0, 255, (h // 9, w), np.uint8)).resize((w, h), Image.BICUBIC)
    n = (np.asarray(n, np.float32) - 127) / 127
    base = np.array([158, 98, 54], np.float32) + n[..., None] * 17
    m = Image.new("L", (w, h)); d = ImageDraw.Draw(m); pts = []
    while len(pts) < w * h // 26000:
        x, y = r.uniform(0, w), r.uniform(0, h)
        for _ in range(60):
            if all((x - a) ** 2 + (y - b) ** 2 > 118 ** 2 for a, b in pts): break
            x, y = r.uniform(0, w), r.uniform(0, h)
        pts.append((x, y)); a, b = r.uniform(17, 31), r.uniform(21, 38)
        d.ellipse((x - a, y - b, x + a, y + b), fill=235)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255 * (.9 + n * .25)
    m = np.clip(m, 0, 1)[..., None]
    return Image.fromarray(np.clip(base * (1 - m) + np.array([252, 244, 230]) * m, 0, 255).astype(np.uint8))

def ease(t): t = min(1, max(0, t)); return 1 - (1 - t) ** 3

def main(path, fonts):
    cfg = json.load(open(path)); here = os.path.dirname(path)
    F = lambda s, w="ExtraBold": ImageFont.truetype(f"{fonts}/Pretendard-{w}.otf", s)
    pat = fawn(1180, 2100)

    def center(d, y, t, f, fill):
        assert f.getlength(t) <= 960, f"글씨가 넘침: {t}"
        d.text((W / 2, y), t, font=f, fill=fill, anchor="mm")

    def card(s):  # 글씨 층
        L = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(L); big, bf = s["big"], F(s.get("size", 92))
        if s["kind"] == "photo":
            d.rectangle((0, 0, W, HEAD), fill=CREAM + (255,))
            center(d, 185, s["small"], F(46, "Bold"), RUST)
            for i, t in enumerate(big): center(d, 285 + i * 112, t, bf, INK)
            if s.get("note"):
                f = F(32, "Bold"); w = f.getlength(s["note"])
                d.rounded_rectangle((40, HEAD + 30, 40 + w + 44, HEAD + 88), 29, fill=CREAM + (235,))
                d.text((62, HEAD + 59), s["note"], font=f, fill=INK, anchor="lm")
            return L
        bars = s["kind"] == "bars"; top, bot = (230, 1440) if bars else (560, 560 + 300 + 122 * len(big) + (70 if s.get("note") else 0))
        d.rounded_rectangle((50, top, W - 50, bot), 56, fill=CREAM + (248,))
        y = top + 105; center(d, y, s["small"], F(48, "Bold"), RUST); y += 125
        for t in big: center(d, y, t, bf, INK); y += 122
        if s.get("note"):
            for i, t in enumerate(s["note"].split("\n")): center(d, (bot - 112 if bars else bot - 95) + i * 50, t, F(38 if bars else 44, "Bold"), (110, 82, 64))
        return L

    tmp = tempfile.mkdtemp(); dur = sum(s["sec"] for s in cfg["scenes"]); out = os.path.join(here, cfg["out"])
    cuts = list(np.cumsum([s["sec"] for s in cfg["scenes"]])[:-1])
    reel_engine.music(f"{tmp}/a.wav", dur, cuts, cfg.get("music", "lofi"))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", f"{tmp}/a.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for k, s in enumerate(cfg["scenes"]):
        L = card(s); n = round(s["sec"] * FPS)
        ph = [Image.open(os.path.join(here, x)).convert("RGB") for x in s.get("img", [])]
        for i in range(n):
            t = i / FPS
            if ph:
                j = min(len(ph) - 1, i * len(ph) // n); im = ph[j]; q = (i - j * n / len(ph)) / (n / len(ph))
                z = 1 - .06 * q; w, h = im.width * z, im.height * z; x, y = (im.width - w) / 2, (im.height - h) * .55
                fr = Image.new("RGB", (W, H), CREAM)
                fr.paste(im.resize((W, H - HEAD), Image.BICUBIC, box=(x, y, x + w, y + h)), (0, HEAD))
            else:
                x, y = int(50 + 45 * np.sin(k + t * .5)), int(20 + t * 22); fr = pat.crop((x, y, x + W, y + H))
            # 첫 장면은 첫 순간부터 글씨가 보이게 한다
            e = 1 if k == 0 else ease(t / .35); dy = int((1 - e) * 50) if not ph else 0
            fr.paste(L, (0, dy), L)
            if s["kind"] == "bars":
                d = ImageDraw.Draw(fr); g = ease((t - .5) / 1.3); hi = max(v for _, v in s["bars"])
                for b, (name, v) in enumerate(s["bars"]):
                    cx = 350 + b * 380; hh = 420 * v / hi * (g if b else 1); base = 1200
                    d.rectangle((cx - 95, base - hh, cx + 95, base), fill=RUST if b else (205, 184, 164))
                    d.text((cx, base + 42), name, font=F(38, "Bold"), fill=INK, anchor="mm")
                    if b and g > .97: d.text((cx, base - hh - 50), f"{v}배", font=F(72), fill=RUST, anchor="mm")
            p.stdin.write(fr.tobytes())
            if k == 0 and i == 0: fr.save(os.path.join(here, "thumb.jpg"), quality=92)
    p.stdin.close(); assert p.wait() == 0; print(out, dur, "초")

if __name__ == "__main__": main(*sys.argv[1:3])
