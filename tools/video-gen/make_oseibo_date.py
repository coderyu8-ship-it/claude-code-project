"""田丸屋 お歳暮「12/11(金)までのご注文がおすすめ」縦型15秒。

部品（Canvas・字幕・写真）は make_motion.py を流用する。
使い方: python tools/video-gen/make_oseibo_date.py [出力パス]
"""
import calendar
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from make_motion import (BG, CARD, FPS, GOLD, H, IMG, INK, ROOT, W, Canvas,  # noqa: E402
                         clamp, font, out_cubic, prog)

DATE_BIG = "12/11"
DATE_DOW = "（金）"
DEADLINE = (2026, 12, 11)


def s_hook(c, t):
    p = prog(t, 0.0, 0.4)
    c.text("お歳暮は", 400, 84, alpha=p, dy=30 * (1 - p))
    # 日付を大きく、少し弾ませて出す
    p2 = prog(t, 0.35, 0.5)
    c.text(DATE_BIG, 520 - 30 * (1 - p2), 260, fill=GOLD, alpha=p2)
    p3 = prog(t, 0.8, 0.4)
    c.text(DATE_DOW + "までの", 870, 80, alpha=p3, dy=20 * (1 - p3))
    c.text("ご注文がおすすめ", 985, 92, alpha=p3, dy=20 * (1 - p3))
    c.subtitle("今年のお歳暮、準備はお早めに。", prog(t, 1.4, 0.4))


def s_calendar(c, t):
    y0, m0, d0 = DEADLINE
    c.text(f"{y0}年 {m0}月", 300, 64, fill=GOLD, alpha=prog(t, 0, 0.4))
    cal = calendar.Calendar(firstweekday=6)  # 日曜始まり
    weeks = cal.monthdayscalendar(y0, m0)
    cw, ch, x0, ty = 130, 112, (W - 130 * 7) // 2, 420
    p = prog(t, 0.1, 0.5)

    def grid(d, _):
        for i, s in enumerate("日月火水木金土"):
            col = (200, 110, 100) if i == 0 else ((120, 150, 200) if i == 6 else (190, 182, 166))
            d.text((x0 + i * cw + 46, ty), s, font=font(40, "Medium"), fill=col)
        for r, wk in enumerate(weeks):
            for i, day in enumerate(wk):
                if not day:
                    continue
                past = day > d0
                col = (110, 104, 96) if past else INK
                s = str(day)
                bb = d.textbbox((0, 0), s, font=font(46))
                d.text((x0 + i * cw + (cw - bb[2]) / 2, ty + 80 + r * ch), s, font=font(46), fill=col)
    c.layer(p, grid)

    # 11日に丸を描く（円弧が伸びる）
    r_i = next(r for r, wk in enumerate(weeks) if d0 in wk)
    c_i = weeks[r_i].index(d0)
    cx, cy = x0 + c_i * cw + cw / 2, ty + 80 + r_i * ch + 30
    a = 360 * out_cubic((t - 0.8) / 0.7)
    if a > 0:
        c.layer(1, lambda d, _: d.arc((cx - 56, cy - 56, cx + 56, cy + 56), -90, -90 + a,
                                      fill=GOLD, width=8))
    c.subtitle("12/11（金）までのご注文がおすすめです。", prog(t, 1.2, 0.4))


def s_food(c, t):
    # 料理写真で目を止めてから、ギフト箱へ（箱だけの写真はCTRが低い）
    p = prog(t, 0, 0.6)
    c.photo(IMG["curry"], (90, 300, 990, 760), alpha=p, ay=0.3, zoom=1.0 + 0.05 * clamp(t / 4))
    p2 = prog(t, 1.0, 0.6)
    c.photo(IMG["set"], (90, 790, 990, 1110), alpha=p2, ay=0.6, dy=40 * (1 - p2))
    c.subtitle("この味を、大切な人へ。", prog(t, 0.4, 0.4))


def s_end(c, t):
    lw = 820
    lg = IMG["logo"].resize((lw, int(lw * IMG["logo"].height / IMG["logo"].width)), Image.LANCZOS)
    c.layer(prog(t, 0, 0.5), lambda d, l: l.paste(lg.convert("RGBA"), ((W - lw) // 2, 330)))
    p = prog(t, 0.3, 0.5)

    def badges(d, _):
        for i, s in enumerate(["のし・包装無料", "お届け日指定OK"]):
            x = 120 + i * 430
            d.rounded_rectangle((x, 520, x + 410, 610), 45, outline=GOLD + (255,), width=4)
            bb = d.textbbox((0, 0), s, font=font(44))
            d.text((x + (410 - bb[2]) / 2, 538), s, font=font(44), fill=INK)
    c.layer(p, badges)
    p2 = prog(t, 0.6, 0.5)
    c.text("お歳暮は 12/11（金）までの\nご注文がおすすめ", 680, 58, alpha=p2, dy=20 * (1 - p2))
    p3 = prog(t, 1.0, 0.5)

    def btn(d, _):
        d.rounded_rectangle((240, 900, 840, 1010), 55, fill=GOLD + (255,))
        bb = d.textbbox((0, 0), "商品を見てみる", font=font(52))
        d.text(((W - bb[2]) / 2, 920), "商品を見てみる", font=font(52), fill=BG)
    c.layer(p3, btn)
    c.subtitle("創業1582年、水沢うどん 田丸屋。", prog(t, 1.0, 0.4))


SCENES = [(3.5, s_hook), (3.5, s_calendar), (3.5, s_food), (4.5, s_end)]
FADE = 0.35


def frame_at(t):
    acc = 0
    for i, (d, fn) in enumerate(SCENES):
        if t < acc + d or i == len(SCENES) - 1:
            c = Canvas()
            fn(c, t - acc)
            img = c.rgb()
            if i + 1 < len(SCENES) and t > acc + d - FADE:
                c2 = Canvas()
                SCENES[i + 1][1](c2, 0)
                img = Image.blend(img, c2.rgb(), (t - (acc + d - FADE)) / FADE)
            return img
        acc += d


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "output/tamaruya_oseibo_1211_916.mp4"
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
