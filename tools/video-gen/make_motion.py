"""田丸屋お歳暮 縦型モーション動画（24秒・1080x1920）。

参考：スライド型モーション＋番号カード＋下部字幕の説明動画を、広告尺に縮めた型。
文字は Reels の UI に隠れる上14%・下35%を避けて、y=270〜1240 に収める。
使い方: python tools/video-gen/make_motion.py [出力パス]
"""
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "brands/tamaruya/assets"
FONT = ROOT / "brands/_fonts/NotoSerifJP-VariableFont_wght.ttf"
W, H, FPS = 1080, 1920, 30
BG = (0, 0, 0)           # 正規ロゴ・ギフト写真の黒背景に合わせる
CARD = (38, 34, 30)
INK = (245, 238, 222)    # 生成り
GOLD = (201, 168, 106)
SUB_Y = 1150             # 字幕の位置（下35%より上）

_fc = {}


def font(size, weight="Bold"):
    k = (size, weight)
    if k not in _fc:
        f = ImageFont.truetype(str(FONT), size)
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
        _fc[k] = f
    return _fc[k]


def clamp(x):
    return max(0.0, min(1.0, x))


def out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def prog(t, start, dur=0.5):
    return out_cubic((t - start) / dur)


class Canvas:
    def __init__(self):
        self.img = Image.new("RGBA", (W, H), BG + (255,))

    def layer(self, alpha, fn):
        """fn(draw, layer_img) で描いた層を alpha で重ねる。"""
        if alpha <= 0:
            return
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fn(ImageDraw.Draw(lay), lay)
        if alpha < 1:
            a = lay.getchannel("A").point(lambda v: int(v * alpha))
            lay.putalpha(a)
        self.img.alpha_composite(lay)

    def text(self, s, y, size, fill=INK, weight="Bold", alpha=1, dy=0, x=None, spacing=20):
        f = font(size, weight)

        def fn(d, _):
            bb = d.multiline_textbbox((0, 0), s, font=f, spacing=spacing, align="center")
            xx = (W - bb[2]) / 2 if x is None else x
            d.multiline_text((xx, y + dy), s, font=f, fill=fill, spacing=spacing,
                             align="center" if x is None else "left")
        self.layer(alpha, fn)

    def photo(self, im, box, alpha=1, zoom=1.0, dy=0, ay=0.5):
        """ay: 縦の切り抜き位置（0=上端, 0.5=中央, 1=下端）"""
        x0, y0, x1, y1 = box
        bw, bh = x1 - x0, y1 - y0
        s = max(bw / im.width, bh / im.height) * zoom
        p = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        l, t = (p.width - bw) // 2, int((p.height - bh) * ay)
        p = p.crop((l, t, l + bw, t + bh)).convert("RGBA")

        def fn(_, lay):
            lay.paste(p, (x0, int(y0 + dy)))
        self.layer(alpha, fn)

    def subtitle(self, s, alpha=1):
        f = font(46, "Medium")

        def fn(d, _):
            bb = d.textbbox((0, 0), s, font=f)
            w = bb[2] + 72
            d.rounded_rectangle(((W - w) / 2, SUB_Y, (W + w) / 2, SUB_Y + 92), 18, fill=(0, 0, 0, 200))
            d.text(((W - bb[2]) / 2, SUB_Y + 18), s, font=f, fill=INK)
        self.layer(alpha, fn)

    def rgb(self):
        return self.img.convert("RGB")


IMG = {k: Image.open(A / f).convert("RGB") for k, f in {
    "set": "gift_L1030070_2000.jpg", "nama": "gift_L1030058_2000.jpg",
    "han": "gift_L1030078_2000.jpg", "curry": "curry_L1030010_2000.jpg", "logo": "logo_3631_tamaruya.jpg"}.items()}
_lg = IMG["logo"]
IMG["logo"] = _lg.crop(_lg.convert("L").point(lambda v: 255 if v > 60 else 0).getbbox())
IMG["curry_crop"] = IMG["curry"].crop((0, 320, 1333, 1300))


# ---- シーン（開始秒, 長さ, 描画関数(c, 経過秒)） ----
def s_hook(c, t):
    p = prog(t, 0.1, 0.6)
    c.text("今年のお歳暮、", 470, 92, alpha=p, dy=40 * (1 - p))
    p2 = prog(t, 0.6, 0.6)
    c.text("何を贈るか\n決まりましたか？", 610, 108, alpha=p2, dy=40 * (1 - p2))
    w = int(520 * prog(t, 1.2, 0.6))
    c.layer(1, lambda d, _: d.rectangle(((W - w) / 2, 975, (W + w) / 2, 983), fill=GOLD))
    c.subtitle("相手に喜ばれて、失礼のないものを。", prog(t, 1.4, 0.4))


def s_worry(c, t):
    c.text("こんな悩み、ありませんか？", 330, 62, fill=GOLD, alpha=prog(t, 0, 0.4))
    items = ["好みがわからない", "ありきたりは避けたい", "目上の方にも安心して贈りたい"]
    for i, s in enumerate(items):
        p = prog(t, 0.4 + i * 0.45, 0.5)
        y = 470 + i * 190

        def fn(d, _, y=y, s=s):
            d.rounded_rectangle((110, y, 970, y + 150), 24, fill=CARD + (255,))
            d.text((170, y + 44), "✓", font=font(56), fill=GOLD)
            d.text((250, y + 48), s, font=font(48), fill=INK)
        c.layer(p, lambda d, l, fn=fn, p=p: fn(d, l))
        # 横からスライド（層ごと動かす代わりに簡易：alphaのみ）
    c.subtitle("その答えに、400年以上の老舗の味を。", prog(t, 2.0, 0.4))


def s_brand(c, t):
    p = prog(t, 0, 0.7)
    c.photo(IMG["set"], (0, 300, W, 1020), alpha=p, zoom=1.12 - 0.08 * clamp(t / 4), dy=60 * (1 - p))
    p2 = prog(t, 0.6, 0.5)
    lw = 760
    lg = IMG["logo"].resize((lw, int(lw * IMG["logo"].height / IMG["logo"].width)), Image.LANCZOS)
    c.layer(p2, lambda d, l: l.paste(lg.convert("RGBA"), ((W - lw) // 2, 1050)))
    c.subtitle("創業1582年、水沢うどん 田丸屋。", prog(t, 0.8, 0.4))


def s_points(c, t):
    c.text("選ばれる3つの理由", 320, 70, fill=GOLD, alpha=prog(t, 0, 0.4))
    pts = [("01", "国産小麦100%", "小麦・水・塩だけで打つ"),
           ("02", "400年以上の職人技", "創業1582年から受け継ぐ"),
           ("03", "のし・包装無料", "御歳暮のしに対応")]
    for i, (n, h, s) in enumerate(pts):
        p = prog(t, 0.5 + i * 0.8, 0.5)
        y = 450 + i * 230

        def fn(d, _, y=y, n=n, h=h, s=s):
            d.rounded_rectangle((90, y, 990, y + 200), 26, fill=CARD + (255,))
            d.text((140, y + 40), n, font=font(96), fill=GOLD)
            d.text((330, y + 38), h, font=font(60), fill=INK)
            d.text((330, y + 122), s, font=font(38, "Medium"), fill=(190, 182, 166))
        c.layer(p, fn)
    c.subtitle("だから、贈り物で間違えない。", prog(t, 3.0, 0.4))


def s_products(c, t):
    c.text("生・半生・冷凍から選べる。", 290, 62, alpha=prog(t, 0, 0.4))
    # 上段：生・半生を左右に並べる
    for i, (k, name, box) in enumerate([("nama", "生うどん「打ちたて」", (90, 380, 530, 640)),
                                        ("han", "半生うどん「一番干し」", (550, 380, 990, 640))]):
        p = prog(t, 0.3 + i * 0.45, 0.6)
        c.photo(IMG[k], box, alpha=p, dy=40 * (1 - p), ay=0.68)
        c.text(name, box[3] + 10, 36, alpha=p, x=box[0] + 4, dy=40 * (1 - p))
    # 下段：カレーうどんは写真全体を縮小し、手・箸〜器の上半分（元画像 y=320〜1300）を収める。
    # 名前は写真の右に置く
    p = prog(t, 1.2, 0.6)
    c.photo(IMG["curry_crop"], (90, 720, 607, 1100), alpha=p, dy=40 * (1 - p))
    c.text("冷凍うどん\n「和豚もち豚の\nカレーうどん」\nなど", 790, 40, alpha=p, x=640,
           dy=40 * (1 - p), spacing=16)
    c.subtitle("贈り物にも、ご自宅用にも。", prog(t, 1.6, 0.4))


def s_end(c, t):
    lw = 860
    lg = IMG["logo"].resize((lw, int(lw * IMG["logo"].height / IMG["logo"].width)), Image.LANCZOS)
    c.layer(prog(t, 0, 0.5), lambda d, l: l.paste(lg.convert("RGBA"), ((W - lw) // 2, 400)))
    p = prog(t, 0.4, 0.5)
    c.text("贈る相手に合わせて、\n選べるうどんギフト。", 600, 72, alpha=p, dy=30 * (1 - p))
    p2 = prog(t, 0.9, 0.5)

    def btn(d, _):
        d.rounded_rectangle((240, 900, 840, 1010), 55, fill=GOLD + (255,))
        bb = d.textbbox((0, 0), "商品を見てみる", font=font(52))
        d.text(((W - bb[2]) / 2, 920), "商品を見てみる", font=font(52), fill=BG)
    c.layer(p2, btn)
    c.subtitle("生・半生・冷凍。人数違いもご用意。", prog(t, 0.9, 0.4))


SCENES = [(3.5, s_hook), (4.0, s_worry), (3.5, s_brand), (5.0, s_points), (4.0, s_products), (4.0, s_end)]
FADE = 0.35


def frame_at(t):
    acc = 0
    for i, (d, fn) in enumerate(SCENES):
        if t < acc + d or i == len(SCENES) - 1:
            c = Canvas()
            fn(c, t - acc)
            img = c.rgb()
            # シーン末尾で次へクロスフェード
            if i + 1 < len(SCENES) and t > acc + d - FADE:
                c2 = Canvas()
                SCENES[i + 1][1](c2, 0)
                img = Image.blend(img, c2.rgb(), (t - (acc + d - FADE)) / FADE)
            return img
        acc += d


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "output/tamaruya_oseibo_motion_916.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    total = sum(d for d, _ in SCENES)
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
           "-c:a", "aac", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(int(total * FPS)):
        proc.stdin.write(frame_at(n / FPS).tobytes())
    proc.stdin.close()
    proc.wait()
    print(out, f"{total}s")


if __name__ == "__main__":
    main()
