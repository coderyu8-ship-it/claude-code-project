"""ver36改：ギフト版／自宅用版の縦型動画。

ver36（24秒・最初の7.5秒は文字だけ）の反省から、0秒目から料理を見せ、
見る人の目的（贈る／自分で食べる）で2本に分けた。
部品は make_motion.py を流用する。
使い方: python tools/video-gen/make_ver36kai.py gift|home|friday|ieudon|explain|delivery [出力パス]
"""
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from make_motion import (A, BG, CARD, FPS, GOLD, H, IMG, INK, ROOT, W, Canvas,  # noqa: E402
                         clamp, font, out_cubic, prog, s_points, s_products)

# ver29 の完成バナーから、文字・ロゴ・ボタンのない写真部分（y=280〜940）を切り出したもの
NIGHT = Image.open(A / "ver29_photo_crop.jpg").convert("RGB")
FADE = 0.35


def night_photo(c, box, t_zoom, alpha=1, focus=(0.6, 0.45), z0=1.0, z1=1.08):
    """夜のカレー写真を、focus（0〜1の相対位置）に向かってズームしながら box に描く。"""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    z = z0 + (z1 - z0) * out_cubic(t_zoom)
    s = max(bw / NIGHT.width, bh / NIGHT.height) * z
    p = NIGHT.resize((int(NIGHT.width * s), int(NIGHT.height * s)), Image.LANCZOS)
    l = int(clamp((p.width * focus[0] - bw / 2) / max(1, p.width - bw)) * (p.width - bw))
    tp = int(clamp((p.height * focus[1] - bh / 2) / max(1, p.height - bh)) * (p.height - bh))
    p = p.crop((l, tp, l + bw, tp + bh)).convert("RGBA")
    c.layer(alpha, lambda d, lay: lay.paste(p, (x0, y0)))


def logo(c, y, alpha, lw=760):
    lg = IMG["logo"].resize((lw, int(lw * IMG["logo"].height / IMG["logo"].width)), Image.LANCZOS)
    c.layer(alpha, lambda d, l: l.paste(lg.convert("RGBA"), ((W - lw) // 2, y)))


def button(c, alpha, y=960):
    def fn(d, _):
        d.rounded_rectangle((240, y, 840, y + 110), 55, fill=GOLD + (255,))
        bb = d.textbbox((0, 0), "商品を見てみる", font=font(52))
        d.text(((W - bb[2]) / 2, y + 20), "商品を見てみる", font=font(52), fill=BG)
    c.layer(alpha, fn)


def chips(c, labels, y, alpha):
    def fn(d, _):
        f = font(44)
        ws = [d.textbbox((0, 0), s, font=f)[2] + 70 for s in labels]
        x = (W - (sum(ws) + 24 * (len(ws) - 1))) / 2
        for s, w in zip(labels, ws):
            d.rounded_rectangle((x, y, x + w, y + 90), 45, outline=GOLD + (255,), width=4)
            d.text((x + 35, y + 18), s, font=f, fill=INK)
            x += w + 24
    c.layer(alpha, fn)


# ---------------- ギフト版（16秒） ----------------
def g1_hook(c, t):
    # 冒頭は贈答品そのもの（詰め合わせの化粧箱）。冷凍のカレーと取り違えさせない
    c.photo(IMG["set"], (0, 560, W, 1130), alpha=prog(t, 0, 0.3), ay=0.55,
            zoom=1.12 - 0.08 * clamp(t / 3.5))
    # 冒頭で日付を見せる
    p = prog(t, 0.1, 0.4)
    c.text("お歳暮は", 250, 56, alpha=p)
    p2 = prog(t, 0.3, 0.5)
    c.text("12/11（金）", 315 - 20 * (1 - p2), 116, fill=GOLD, alpha=p2)
    p3 = prog(t, 0.6, 0.4)
    c.text("までのご注文がおすすめ", 470, 58, alpha=p3)
    c.subtitle("化粧箱入りで、贈りやすく。", prog(t, 1.2, 0.4))


def g2_box(c, t):
    # 生・半生の2種類を左右に
    c.text("生と半生、\n2つの味から選べます。", 300, 66, alpha=prog(t, 0, 0.4))
    for i, (k, name, x) in enumerate([("nama", "生うどん「打ちたて」", 60),
                                      ("han", "半生うどん「一番干し」", 560)]):
        p = prog(t, 0.3 + i * 0.4, 0.6)
        c.photo(IMG[k], (x, 520, x + 460, 900), alpha=p, ay=0.6, dy=40 * (1 - p))
        c.text(name, 915, 36, alpha=p, x=x + 4, dy=40 * (1 - p))
    c.subtitle("詰め合わせも、同じ8人前でご用意。", prog(t, 1.2, 0.4))


def g3_support(c, t):
    c.text("贈り物の準備は、\nすべてお任せください。", 330, 70, alpha=prog(t, 0, 0.4))
    chips(c, ["のし・包装無料"], 620, prog(t, 0.4, 0.4))
    chips(c, ["お届け日指定OK", "直送OK"], 740, prog(t, 0.8, 0.4))
    c.subtitle("のしの書き方も、ご相談いただけます。", prog(t, 1.4, 0.4))


def g4_end(c, t):
    # 主役はロゴとボタン。日付はボタンに添える1行だけ（冒頭で大きく見せているため）
    logo(c, 470, prog(t, 0, 0.5), lw=860)
    p = prog(t, 0.5, 0.5)
    c.text("お歳暮は 12/11（金）までのご注文がおすすめ", 860, 40, fill=GOLD, alpha=p)
    button(c, prog(t, 0.5, 0.5))
    c.subtitle("創業1582年、水沢うどん 田丸屋。", prog(t, 0.9, 0.4))


# ---------------- 自宅用版（15秒） ----------------
def h1_hook(c, t):
    night_photo(c, (0, 560, W, 1130), t / 3.5, alpha=prog(t, 0, 0.3))
    p = prog(t, 0.2, 0.5)
    c.text("今週も、\nがんばりましたか？", 290, 88, alpha=p, dy=30 * (1 - p))
    c.subtitle("がんばった1週間に、老舗のカレーうどん。", prog(t, 1.2, 0.4))


def h2_zoom(c, t):
    # 箸上げの麺へ寄る
    night_photo(c, (0, 300, W, 1110), t / 5.5, focus=(0.6, 0.35), z0=1.25, z1=1.6)
    p = prog(t, 0.4, 0.5)

    def band(d, _):
        d.rectangle((0, 300, W, 470), fill=(0, 0, 0, 150))
    c.layer(p, band)
    c.text("お店の味を、ご自宅で。", 340, 72, alpha=p)
    c.subtitle("国産小麦100%、400年以上の職人技。", prog(t, 1.2, 0.4))


def h3_end(c, t):
    p = prog(t, 0, 0.5)
    c.text("冷凍うどん", 330, 56, fill=GOLD, alpha=p)
    c.text("「和豚もち豚の\nカレーうどん」", 420, 84, alpha=p, dy=20 * (1 - p))
    logo(c, 720, prog(t, 0.4, 0.5))
    button(c, prog(t, 0.8, 0.5))
    c.subtitle("創業1582年、水沢うどん 田丸屋。", prog(t, 0.8, 0.4))


# ---------------- ①金曜の夜は（15秒）ver29写真×ver35/ver11のコピー ----------------
def f1_days(c, t):
    night_photo(c, (0, 640, W, 1130), t / 3.5, alpha=prog(t, 0, 0.3))
    days = "月火水木金"
    for i, s in enumerate(days):
        p = prog(t, 0.15 + i * 0.35, 0.3)
        is_fri = s == "金"
        size = 150 if is_fri else 84
        x = 95 + i * 190 - (size - 84) / 2
        y = 380 - (size - 84) / 2
        col = GOLD if is_fri else (150, 144, 134)
        c.text(s, y + 20 * (1 - p), size, fill=col, alpha=p, x=x)
    c.subtitle("今週も、おつかれさまでした。", prog(t, 1.9, 0.4))


def f2_copy(c, t):
    night_photo(c, (0, 300, W, 1110), t / 5.5, focus=(0.55, 0.45), z0=1.15, z1=1.4)
    p = prog(t, 0.3, 0.5)

    def band(d, _):
        d.rectangle((0, 300, W, 540), fill=(0, 0, 0, 160))
    c.layer(p, band)
    c.text("金曜の夜は、\nお店の味で甘やかす。", 330, 76, alpha=p, dy=20 * (1 - p))
    c.subtitle("創業1582年の老舗が打つ、カレーうどん。", prog(t, 1.2, 0.4))


# ---------------- ②家うどんとは違う（15秒）ver29写真×ver14のコピー ----------------
def i1_copy(c, t):
    night_photo(c, (0, 680, W, 1130), t / 3.5, alpha=prog(t, 0, 0.3))
    p = prog(t, 0.1, 0.4)
    c.text("正直、", 280, 70, alpha=p)
    p2 = prog(t, 0.5, 0.5)
    c.text("いつもの「家うどん」\nとは違う。", 380, 90, alpha=p2, dy=20 * (1 - p2))
    c.subtitle("その違いは、ひと口で分かります。", prog(t, 1.6, 0.4))


def i2_zoom(c, t):
    night_photo(c, (0, 300, W, 1110), t / 5.5, focus=(0.6, 0.35), z0=1.3, z1=1.7)
    p = prog(t, 0.3, 0.5)

    def band(d, _):
        d.rectangle((0, 300, W, 500), fill=(0, 0, 0, 160))
    c.layer(p, band)
    chips(c, ["国産小麦100%", "400年以上の職人技"], 355, p)
    c.subtitle("小麦・水・塩だけで打つ、水沢うどん。", prog(t, 1.0, 0.4))


# ---------------- ②お届け日、ご指定いただけます（15秒） ----------------
# カート分析（11/19〜25）で、決済に進む人の多くが配送日を指定していたことに対応。
# 実際のカート画面（配送希望日を選択／配送時間を選択、どちらも初期値「指定なし」）に似せる。
# 「お届け日目安」の具体的な日付は日々変わり、保証にも読めるため入れない。
CART_BG = (236, 234, 224)
CART_NAVY = (52, 52, 110)
CART_RED = (214, 0, 0)
CART_TXT = (30, 30, 30)


def d2_picker(c, t):
    c.text("配送希望日と時間帯は、\nカートで選べます。", 300, 68, alpha=prog(t, 0, 0.4))
    p = prog(t, 0.4, 0.5)
    def card(d, _):
        d.rounded_rectangle((90, 540, 990, 1020), 24, fill=CART_BG + (255,))
        rows = [("配送希望日を選択", "指定なし", "cal", 590),
                ("配送時間を選択", "指定なし", "arrow", 830)]
        for label, val, icon, y in rows:
            d.text((130, y + 30), label, font=font(42, "Medium"), fill=CART_TXT)
            d.rectangle((560, y, 950, y + 110), fill=(255, 255, 255, 255), outline=CART_NAVY + (255,), width=4)
            d.text((590, y + 28), val, font=font(42, "Medium"), fill=CART_TXT)
            if icon == "cal":
                d.rectangle((880, y + 32, 922, y + 80), outline=CART_TXT + (255,), width=4)
                d.line((880, y + 44, 922, y + 44), fill=CART_TXT + (255,), width=4)
            else:
                d.line((885, y + 48, 902, y + 64), fill=CART_TXT + (255,), width=4)
                d.line((902, y + 64, 919, y + 48), fill=CART_TXT + (255,), width=4)
        d.text((130, 725), "お届け日の目安も表示されます", font=font(38, "Medium"), fill=CART_RED)
    c.layer(p, card)
    # 入力欄をタップする丸（2回）
    for t0, y in [(1.2, 645), (2.6, 885)]:
        q = clamp((t - t0) / 0.8)
        if 0 < q < 1:
            r = 30 + 40 * q
            a = int(255 * (1 - q))
            c.layer(1, lambda d, _, r=r, a=a, y=y: d.ellipse((760 - r, y - r, 760 + r, y + r),
                                                            outline=GOLD + (a,), width=6))
    c.subtitle("贈り先への直送も承ります。", prog(t, 1.0, 0.4))


def d3_box(c, t):
    c.photo(IMG["set"], (0, 340, W, 900), alpha=prog(t, 0, 0.5), ay=0.55,
            zoom=1.1 - 0.06 * clamp(t / 3))
    chips(c, ["のし・包装無料", "化粧箱入り"], 960, prog(t, 0.5, 0.4))
    c.subtitle("8人前以上は化粧箱でお届けします。", prog(t, 0.8, 0.4))


VARIANTS = {
    "gift": [(3.5, g1_hook), (4.5, g2_box), (4.0, g3_support), (4.0, g4_end)],
    "home": [(3.5, h1_hook), (5.5, h2_zoom), (6.0, h3_end)],
    "friday": [(3.5, f1_days), (5.5, f2_copy), (6.0, h3_end)],
    "ieudon": [(3.5, i1_copy), (5.5, i2_zoom), (6.0, h3_end)],
    # ①ver36の短縮版：購入(v4)が最良だった ver36 の「理由→商品」の流れを残し、冒頭を日付＋ギフト箱に
    "explain": [(3.5, g1_hook), (4.5, s_points), (3.5, s_products), (4.0, g3_support), (4.0, g4_end)],
    "delivery": [(3.5, g1_hook), (4.5, d2_picker), (3.0, d3_box), (4.0, g4_end)],
}


def frame_at(scenes, t):
    acc = 0
    for i, (d, fn) in enumerate(scenes):
        if t < acc + d or i == len(scenes) - 1:
            c = Canvas()
            fn(c, t - acc)
            img = c.rgb()
            if i + 1 < len(scenes) and t > acc + d - FADE:
                c2 = Canvas()
                scenes[i + 1][1](c2, 0)
                img = Image.blend(img, c2.rgb(), (t - (acc + d - FADE)) / FADE)
            return img
        acc += d


def main():
    v = sys.argv[1] if len(sys.argv) > 1 else "gift"
    scenes = VARIANTS[v]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / f"output/tamaruya_ver36kai_{v}_916.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    total = sum(d for d, _ in scenes)
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
           "-c:a", "aac", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(int(total * FPS)):
        proc.stdin.write(frame_at(scenes, n / FPS).tobytes())
    proc.stdin.close()
    proc.wait()
    print(out, f"{total}s")


if __name__ == "__main__":
    main()
