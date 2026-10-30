"""田丸屋お歳暮 15秒動画（静止画を動かす方式）。

PIL でフレームを描いて ffmpeg（imageio-ffmpeg 同梱）にパイプする。
使い方: python tools/video-gen/make_slideshow.py [916|45] [出力パス]
"""
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "brands/tamaruya/assets"
FONT = ROOT / "brands/_fonts/NotoSerifJP-VariableFont_wght.ttf"
FPS = 30
FADE = 0.4  # クロスフェード秒
INK = (245, 238, 222)  # 生成り
GOLD = (201, 168, 106)

# (秒, 写真, 上の大コピー, 小コピー)
SCENES = [
    (3.5, "gift_L1030070_2000.jpg", "今年のお歳暮、\n間違えたくない方へ。", "創業1582年 水沢うどん 田丸屋"),
    (3.5, "gift_L1030058_2000.jpg", "生うどん「打ちたて」", "打ちたての食感を、そのままに"),
    (3.5, "gift_L1030078_2000.jpg", "半生うどん「一番干し」", "日持ちして、贈りやすい"),
    (4.5, None, None, None),  # エンドカード
]


def font(size, weight="Bold"):
    f = ImageFont.truetype(str(FONT), size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def text_c(d, W, y, s, f, fill=INK, spacing=18):
    w = d.multiline_textbbox((0, 0), s, font=f, spacing=spacing, align="center")[2]
    d.multiline_text(((W - w) / 2, y), s, font=f, fill=fill, spacing=spacing, align="center")


def ease(t):
    return t * t * (3 - 2 * t)


def layout(fmt):
    if fmt == "916":  # 1080x1920。上14%・下35%は UI に隠れるので文字を置かない
        return dict(W=1080, H=1920, copy_y=330, photo_y=600, sub_y=1340 - 0)
    return dict(W=1080, H=1350, copy_y=110, photo_y=330, sub_y=1090)


def scene_frame(L, photo, copy, sub, t):
    W, H = L["W"], L["H"]
    img = Image.new("RGB", (W, H), (0, 0, 0))
    # 写真：横幅いっぱい、ゆっくりズームイン（1.00→1.08）
    z = 1.0 + 0.08 * t
    pw, ph = int(W * z), int(W * z * photo.height / photo.width)
    p = photo.resize((pw, ph), Image.LANCZOS)
    bh = int(W * photo.height / photo.width)
    p = p.crop(((pw - W) // 2, (ph - bh) // 2, (pw - W) // 2 + W, (ph - bh) // 2 + bh))
    img.paste(p, (0, L["photo_y"]))
    d = ImageDraw.Draw(img)
    a = ease(min(1, t * 3))  # 文字は最初の1/3でフェードイン
    col = tuple(int(c * a) for c in INK)
    text_c(d, W, L["copy_y"] - 20 * (1 - a), copy, font(76), fill=col)
    if L["W"] == 1080 and L["H"] == 1920:
        sub_y = L["photo_y"] + bh + 40
    else:
        sub_y = L["sub_y"]
    text_c(d, W, sub_y, sub, font(44, "Medium"), fill=tuple(int(c * a) for c in GOLD))
    return img


def end_frame(L, logo, t):
    W, H = L["W"], L["H"]
    img = Image.new("RGB", (W, H), (0, 0, 0))
    # 正規ロゴは黒の余白が大きいので、図柄部分だけ切り出して拡大する
    bbox = logo.convert("L").point(lambda v: 255 if v > 60 else 0).getbbox()
    lg = logo.crop(bbox)
    lw = 860
    lh = int(lw * lg.height / lg.width)
    lg = lg.resize((lw, lh), Image.LANCZOS)
    top = 420 if H == 1920 else 200
    img.paste(lg, ((W - lw) // 2, top))
    d = ImageDraw.Draw(img)
    a = ease(min(1, max(0, (t - 0.1) * 2.5)))
    c = lambda rgb: tuple(int(v * a) for v in rgb)
    y = top + lh + 110
    text_c(d, W, y, "国産小麦100%・400年以上の職人技", font(46, "Medium"), fill=c(INK))
    text_c(d, W, y + 95, "のし・包装無料", font(64), fill=c(GOLD))
    text_c(d, W, y + 200, "8人前 3,348円", font(72), fill=c(INK))
    text_c(d, W, y + 300, "（税込・送料別）", font(36, "Medium"), fill=c(INK))
    return img


def main():
    fmt = sys.argv[1] if len(sys.argv) > 1 else "916"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / f"output/tamaruya_oseibo_video_{fmt}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    L = layout(fmt)
    logo = Image.open(A / "logo_3631_tamaruya.jpg").convert("RGB")
    photos = {s[1]: Image.open(A / s[1]).convert("RGB") for s in SCENES if s[1]}

    def render(i, t_local):
        dur, ph, copy, sub = SCENES[i]
        if ph is None:
            return end_frame(L, logo, t_local / dur)
        return scene_frame(L, photos[ph], copy, sub, t_local / dur)

    starts, acc = [], 0.0
    for s in SCENES:
        starts.append(acc)
        acc += s[0]
    total = acc
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L['W']}x{L['H']}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
           "-c:a", "aac", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(int(total * FPS)):
        t = n / FPS
        i = max(k for k, s in enumerate(starts) if s <= t)
        frame = render(i, t - starts[i])
        # 次のシーンへのクロスフェード
        if i + 1 < len(SCENES) and t > starts[i + 1] - FADE:
            nxt = render(i + 1, 0)
            frame = Image.blend(frame, nxt, (t - (starts[i + 1] - FADE)) / FADE)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    print(out, f"{total}s")


if __name__ == "__main__":
    main()
