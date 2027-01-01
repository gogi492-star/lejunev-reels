"""사진이 계속 바뀌는 유튜브 쇼츠(1080x1920). 위 검은 띠에 견주는 말, 사진 위에 짧은 자막.
쓰는 법: python3 tools/yt_cuts.py 폴더/config.json 글씨체폴더
config: {"out","music","beat":컷 하나 길이(초),"cuts":[{"img":[사진 1장 또는 2장(반반)],"old","new","no","sub","fy":사진 세로 중심 0~1}]}"""
import json, sys, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel_engine
W, H, FPS, HEAD = 1080, 1920, 30, 420
YEL, GREY, BLK = (255, 214, 64), (165, 165, 165), (16, 15, 14)

def crop(im, w, h, z, fx, fy):
    s = max(w / im.width, h / im.height) * z; cw, ch = w / s, h / s
    x, y = (im.width - cw) * fx, (im.height - ch) * fy
    return im.resize((w, h), Image.LANCZOS, box=(x, y, x + cw, y + ch))

def main(path, fonts):
    c = json.load(open(path)); here = os.path.dirname(path); b = c["beat"]; cuts = c["cuts"]
    F = lambda s, w="ExtraBold": ImageFont.truetype(f"{fonts}/Pretendard-{w}.otf", s)
    def layer(k):
        L = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(L); d.rectangle((0, 0, W, HEAD), fill=BLK)
        if k.get("old"):
            f, g = F(64, "Bold"), F(104); t = f"{k['no']}. {k['old']}"; w = f.getlength(t); x = (W - w) / 2
            d.text((x, 190), t, font=f, fill=GREY, anchor="lm"); x0 = x + f.getlength(f"{k['no']}. ")
            d.line((x0 - 6, 192, x + w + 6, 192), fill=(235, 84, 70), width=8)
        else:
            f, g = F(64, "Bold"), F(104); d.text((W / 2, 190), k["top"], font=f, fill="white", anchor="mm")
        assert g.getlength(k["new"]) < 1000, k["new"]
        d.text((W / 2, 312), k["new"], font=g, fill=YEL, anchor="mm")
        s = F(66); assert s.getlength(k["sub"]) < 960, k["sub"]
        d.text((W / 2, k.get("sy", 1455)), k["sub"], font=s, fill="white", anchor="mm", stroke_width=9, stroke_fill=BLK)
        return L
    tmp = tempfile.mkdtemp(); dur = b * len(cuts); out = os.path.join(here, c["out"])
    reel_engine.music(f"{tmp}/a.wav", dur, [], c.get("music", "bouncy"))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{tmp}/a.wav",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(dur), "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    edge = [round(i * b * FPS) for i in range(len(cuts) + 1)]
    for i, k in enumerate(cuts):
        L = layer(k); ims = [Image.open(os.path.join(here, f"{n}.jpg")).convert("RGB") for n in k["img"]]; n = edge[i + 1] - edge[i]
        for j in range(n):
            q = j / n; z = 1.0 + .05 * q + .07 * max(0, 1 - j / 5) ** 2; w = W // len(ims)  # 바뀔 때 살짝 튀고 천천히 다가간다
            fr = Image.new("RGB", (W, H), BLK)
            for m, im in enumerate(ims): fr.paste(crop(im, w - (4 if len(ims) > 1 else 0), H - HEAD, z, k.get("fx", [.5, .5])[m], k.get("fy", .5)), (m * (w + 4), HEAD))
            fr.paste(L, (0, 0), L); p.stdin.write(fr.tobytes())
            if i == 0 and j == 12: fr.save(os.path.join(here, "thumb.jpg"), quality=92)
    p.stdin.close(); assert p.wait() == 0; print(out, dur, "초")
if __name__ == "__main__": main(*sys.argv[1:3])
