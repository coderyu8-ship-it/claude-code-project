"""田丸屋 年末年始 縦型15秒（12/7企画書 V1=帰省の手土産 / V2=自家用）。

目を止める仕掛け:
- 写真を画面いっぱいに出す（横長写真はぼかした同じ写真を背景に敷く）
- カット頭は白フラッシュ＋ズームの「パンチイン」、その後ゆっくり寄る
- 文字は縁取り付きで大きく、拡大→等倍に弾ませて出す。「444」は特大
新規撮影カット（冷凍庫・食卓・盛り付け）は未撮影のため既存写真で代替。
使い方: python tools/video-gen/make_v50.py v1|v2
"""
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from make_motion import A, FPS, GOLD, H, IMG, INK, ROOT, W, clamp, font, out_cubic  # noqa: E402

P42 = Image.open(A / "ver42_photo_crop.jpg").convert("RGB")
P29 = Image.open(A / "ver29_photo_crop.jpg").convert("RGB")
CURRY = IMG["curry"]
_bg = {}


def cover(im, w, h, zoom=1.0, ax=0.5, ay=0.5):
    s = max(w / im.width, h / im.height) * zoom
    p = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.BILINEAR)
    l, t = int((p.width - w) * ax), int((p.height - h) * ay)
    return p.crop((l, t, l + w, t + h))


def blur_bg(im):
    if id(im) not in _bg:
        b = cover(im, W, H).filter(ImageFilter.GaussianBlur(40))
        _bg[id(im)] = ImageEnhance.Brightness(b).enhance(0.45)
    return _bg[id(im)]


def punch(t, z0, z1, dur):
    """カット頭0.35秒で1.25倍→z0に寄せ戻し、その後 dur かけて z1 へ"""
    if t < 0.35:
        return z0 + 0.25 * (1 - out_cubic(t / 0.35))
    return z0 + (z1 - z0) * clamp((t - 0.35) / dur)


_AI = {}
CLIPS = {"lift": "ver42_ai_lift.mp4",        # ver42 から: 麺の持ち上げ・つゆ・湯気
         "freezer": "pack_ai_freezer.mp4",   # 商品パック(カレー/タンタン)を冷凍庫へ
         "family": "family_ai_eating.mp4"}   # 家族で食べる


class Clip:
    """Gemini生成動画（720x1280）の start 秒目から再生する"""
    def __init__(self, start, key="lift", rev=False):
        self.start, self.key, self.rev = start, key, rev

    def frame(self, t):
        if self.key not in _AI:
            src = A / "video" / CLIPS[self.key]
            cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", str(src),
                   "-vf", f"fps={FPS},scale=720:1280", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
            raw = subprocess.run(cmd, capture_output=True).stdout
            n = 720 * 1280 * 3
            _AI[self.key] = [Image.frombytes("RGB", (720, 1280), raw[i:i + n])
                             for i in range(0, len(raw) - n + 1, n)]
        fr = _AI[self.key]
        i = min(len(fr) - 1, int((self.start + t) * FPS))
        return fr[len(fr) - 1 - i] if self.rev else fr[i]


def draw_photo(img, im, t, dur, full, z0=1.0, z1=1.1, ax=0.5, ay=0.5):
    z = punch(t, z0, z1, dur)
    if isinstance(im, Clip):
        im, full = im.frame(t), True
    if full:
        img.paste(cover(im, W, H, z, ax, ay), (0, 0))
    else:
        img.paste(blur_bg(im), (0, 0))
        bw, bh = W, 1100
        img.paste(cover(im, bw, bh, z, ax, ay), (0, 560))
    # 上部の文字の下地に黒グラデーション
    g = Image.linear_gradient("L").resize((W, 900)).transpose(Image.FLIP_TOP_BOTTOM)
    shade = Image.new("RGB", (W, 900), (0, 0, 0))
    img.paste(shade, (0, 0), g.point(lambda v: int(v * 0.85)))


def pop_text(img, s, y, size, t, start, fill=INK, stroke=6):
    """拡大(1.35倍)→等倍に弾ませて出す。縁取り付き。"""
    p = out_cubic((t - start) / 0.3)
    if p <= 0:
        return
    sc = 1 + 0.35 * (1 - p)
    f = font(int(size * sc))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bb = d.multiline_textbbox((0, 0), s, font=f, spacing=16, align="center", stroke_width=stroke)
    x = (W - bb[2]) / 2
    yy = y - (bb[3] - bb[3] / sc) / 2
    d.multiline_text((x, yy), s, font=f, fill=fill, spacing=16, align="center",
                     stroke_width=stroke, stroke_fill=(0, 0, 0))
    if p < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * p)))
    img.alpha_composite(lay)


def flash(img, t):
    if t < 0.12:
        w = Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - t / 0.12))))
        img.alpha_composite(w)


def scene(im, l1, l2, full=False, z0=1.0, z1=1.1, ax=0.5, ay=0.5, size2=110, size1=64):
    def fn(t, dur):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        draw_photo(img, im, t, dur, full, z0, z1, ax, ay)
        pop_text(img, l1, 290, size1, t, 0.1)
        if l2:
            pop_text(img, l2, 400, size2, t, 0.4, fill=GOLD, stroke=8)
        flash(img, t)
        return img
    return fn


def big444(im, pre, post, sub, full=False, z0=1.25, z1=1.45, ax=0.5, ay=0.35):
    """「創業 444 年」の数字を特大で叩きつける"""
    def fn(t, dur):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        draw_photo(img, im, t, dur, full, z0, z1, ax, ay)
        pop_text(img, pre, 270, 60, t, 0.05)
        pop_text(img, "444", 330, 280, t, 0.25, fill=GOLD, stroke=10)
        pop_text(img, post, 700, 60, t, 0.45)
        pop_text(img, sub, 800, 96, t, 0.8, fill=GOLD, stroke=8)
        flash(img, t)
        return img
    return fn


BAND = 680  # 上部の黒帯（文字はここに集める）


def contain_below(img, im):
    """帯の下の領域に、写真・動画の全体が写るように収める。余白はぼかした同じ画で埋める"""
    aw, ah = W, H - BAND
    small = cover(im, aw // 8, ah // 8).filter(ImageFilter.GaussianBlur(5)).resize((aw, ah), Image.BILINEAR)
    img.paste(ImageEnhance.Brightness(small).enhance(0.45), (0, BAND))
    s = min(aw / im.width, ah / im.height)
    p = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    img.paste(p, ((W - p.width) // 2, BAND + (ah - p.height) // 2))


def band_text(img, lines, t, size):
    """文章ブロックは画面中央、ブロック内は左揃え。lines=[(文字, 色), ...]"""
    f = font(size)
    d0 = ImageDraw.Draw(img)
    bw = max(d0.textbbox((0, 0), s, font=f)[2] for s, _ in lines)
    lh = int(size * 1.4)
    x0 = (W - bw) / 2
    y0 = 270 + (BAND - 270 - lh * len(lines)) / 2
    for i, (s, col) in enumerate(lines):
        p = out_cubic((t - 0.1 - 0.15 * i) / 0.35)
        if p <= 0:
            continue
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((x0, y0 + i * lh + 20 * (1 - p)), s, font=f, fill=col)
        if p < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * p)))
        img.alpha_composite(lay)


def band_scene(im, l1, l2, size, sub=None, fl=True):
    """sub: 黒帯のすぐ下（映像の上）に、本文の半分の大きさで添える補足"""
    lines = [(s, INK) for s in l1.split("\n")] + [(s, GOLD) for s in l2.split("\n") if s]

    def fn(t, dur):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        contain_below(img, im.frame(t) if isinstance(im, Clip) else im)
        band_text(img, lines, t, size)
        if sub:
            f = font(size // 2)
            d0 = ImageDraw.Draw(img)
            bw = max(d0.textbbox((0, 0), s, font=font(size))[2] for s, _ in lines)
            p = out_cubic((t - 0.6) / 0.35)
            if p > 0:
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(lay).multiline_text(((W - bw) / 2, BAND + 24 + 12 * (1 - p)), sub, font=f,
                                                   fill=INK, spacing=10, stroke_width=4, stroke_fill=(0, 0, 0))
                if p < 1:
                    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * p)))
                img.alpha_composite(lay)
        if fl:
            flash(img, t)
        return img
    return fn


def end(l1, band=False):
    lw = 420
    lg = IMG["logo"].resize((lw, int(lw * IMG["logo"].height / IMG["logo"].width)), Image.LANCZOS)

    def fn(t, dur):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        if band:
            contain_below(img, CURRY)
        else:
            img.paste(cover(CURRY, W, H, punch(t, 1.0, 1.06, dur), 0.5, 0.4), (0, 0))
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 140)))
        if l1:
            if band:
                band_text(img, [(x, GOLD) for x in l1.split("\n")], t, M)
            else:
                pop_text(img, l1, 330, 110, t, 0.1, fill=GOLD, stroke=8)
        # ボタンは脈打たせる
        p = out_cubic((t - 0.5) / 0.3)
        if p > 0:
            pulse = 1 + 0.05 * max(0, __import__("math").sin((t - 0.8) * 6)) if t > 0.8 else 1
            bw, bh = int(560 * pulse), int(120 * pulse)
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            cy = 1050
            d.rounded_rectangle(((W - bw) / 2, cy - bh / 2, (W + bw) / 2, cy + bh / 2), bh // 2,
                                fill=GOLD + (int(255 * p),))
            f = font(int(60 * pulse))
            tb = d.textbbox((0, 0), "商品を見る", font=f)
            d.text(((W - tb[2]) / 2, cy - tb[3] / 2 - 4), "商品を見る", font=f, fill=(0, 0, 0, int(255 * p)))
            img.alpha_composite(lay)
        # ロゴ：黒帯の左下
        if t > 0.3:
            strip = Image.new("RGBA", (W, lg.height + 50), (0, 0, 0, 230))
            img.alpha_composite(strip, (0, 1150))
            img.paste(lg, ((W - lw) // 2 if band else 50, 1175))
        flash(img, t)
        return img
    return fn


M = 86  # 小(64)と大(110)の中間
VARIANTS = {
    "v1": [  # テロップは全て同じ大きさ（M=86）
        # 上部の黒帯に文字を集め、映像は帯の下に全体を写す
        (2.0, band_scene(Clip(2.0), "年末年始の帰省、", "手土産は\n決まりましたか？", M)),
        (3.0, band_scene(Clip(4.5), "創業444年", "元祖 水沢うどん", M)),
        (4.0, band_scene(Clip(0.5, "freezer"), "冷凍うどんを注文して", "帰省先の冷凍庫へ", M,
                         sub="坦々うどん\nカレーうどん など")),
        (3.0, band_scene(Clip(1.0, "family"), "集まったみんなで", "お店の味を楽しもう", M)),
        (3.0, end(None, band=True)),
    ],
    "v2": [
        # V1と同じ帯レイアウト。2カット目は冷凍庫の動画を逆再生（取り出す動き）
        (2.0, band_scene(Clip(2.0), "年末年始は、", "家でお店の味", M)),
        # 取り出すカット(4秒)は映像を続けたまま、後半で文言を「かんたん」に切り替える
        (2.0, band_scene(Clip(1.0, "freezer", rev=True), "冷凍庫から出して", "", M)),
        (2.0, band_scene(Clip(3.0, "freezer", rev=True), "冷凍うどんだから、", "かんたん", M,
                         sub="坦々うどん\nカレーうどん など", fl=False)),
        (3.0, band_scene(Clip(4.5), "創業444年の、", "もちもち太麺", M)),
        (3.0, end("老舗のカレーうどん", band=True)),
    ],
}


def main():
    v = sys.argv[1]
    sc = VARIANTS[v]
    out = ROOT / f"output/tamaruya_ver50_{v}_916.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    total = sum(d for d, _ in sc)
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
           "-c:a", "aac", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(int(total * FPS)):
        t, acc = n / FPS, 0
        for d, fn in sc:  # ハードカット（フラッシュで繋ぐ）
            if t < acc + d or fn is sc[-1][1]:
                proc.stdin.write(fn(t - acc, d).convert("RGB").tobytes())
                break
            acc += d
    proc.stdin.close()
    proc.wait()
    print(out, f"{total}s")


if __name__ == "__main__":
    main()
