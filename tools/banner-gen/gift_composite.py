"""Gemini で作った背景（文字・ボタン入り、商品なし）に、田丸屋ギフト箱の実物写真を合成する。

商品の印刷（田丸屋・家紋・半生/生・ふたの文字）は AI に描かせると崩れるため、
商品は実物写真の画素をそのまま使い、拡大縮小だけで重ねる（変形しない）。

実物写真 gift_L1030070_2000.jpg では、ふたは箱の奥に立てかけてあり、ふたの下側は箱に隠れている。
そのため、ふた→箱の順に重ね、箱はふたに対して上・右にだけ寄せられる（左や下に離すと、隠れていたふたの欠けが見える）。

  py -3.12 tools/banner-gen/gift_composite.py \
    --bg output/tamaruya/20261030/raw/c5_bg_1x1.png \
    --out output/tamaruya/20261030/raw/c5_real_1x1.png \
    --scale 0.62 --lid-cx 635 --lid-top 352 --box-dx 50 --box-dy -110 \
    --text-front 150,280,930,430
"""
import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
REAL = ROOT / "brands" / "tamaruya" / "assets" / "gift_L1030070_2000.jpg"


def cutouts(real):
    """実物写真からふたと箱（4袋入り）のマスクを作る。座標は実物写真（2000×1333）上の値。"""
    L = real.convert("L")

    def poly(pts):
        m = Image.new("L", real.size, 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        return m

    def clean(m):
        return m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))

    # 箱は右側面まで含める。ただし右枠の外にある明るいふたの画素は箱に入れない
    box_area = poly([(492, 503), (1452, 503), (1458, 1137), (492, 1137)])
    right_lid = ImageChops.multiply(poly([(1430, 503), (1470, 503), (1470, 1137), (1430, 1137)]),
                                    L.point(lambda v: 255 if v > 120 else 0))
    box = clean(ImageChops.subtract(ImageChops.multiply(box_area, L.point(lambda v: 255 if v > 22 else 0)), right_lid))
    # ふたは灰色の壁（暗め）を除くため明るい画素だけ。箱に隠れている部分は抜く
    lid = ImageChops.multiply(poly([(928, 0), (1710, 70), (1716, 90), (1546, 730), (826, 446)]),
                              L.point(lambda v: 255 if v > 80 else 0))
    lid = clean(ImageChops.subtract(lid, box_area))
    return lid, box


def grade(p, top, bot):
    """背景の光に合わせる：やや暗く・暖色に、上から下へ少し落とす。"""
    p = ImageEnhance.Color(ImageEnhance.Brightness(p).enhance(0.9)).enhance(0.92)
    r, g, b = p.split()
    p = Image.merge("RGB", (r.point(lambda v: min(255, v * 1.04)), g, b.point(lambda v: v * 0.92)))
    grad = Image.new("L", p.size)
    d = ImageDraw.Draw(grad)
    for y in range(p.height):
        d.line([(0, y), (p.width, y)], fill=round(255 * (top + (bot - top) * y / max(1, p.height - 1))))
    return ImageChops.multiply(p, Image.merge("RGB", (grad, grad, grad)))


def composite(bg_path, out, scale, lid_cx, lid_top, box_dx, box_dy, text_front=None):
    bg = Image.open(bg_path).convert("RGB").resize((1080, 1080), Image.LANCZOS)
    real = Image.open(REAL).convert("RGB")
    lid, box = cutouts(real)

    def part(m):
        b = m.getbbox()
        size = (round((b[2] - b[0]) * scale), round((b[3] - b[1]) * scale))
        return (real.crop(b).resize(size, Image.LANCZOS),
                m.crop(b).filter(ImageFilter.GaussianBlur(1.2)).resize(size, Image.LANCZOS), b)

    lp, lm, lb = part(lid)
    bp, bm, bb = part(box)
    lp, bp = grade(lp, 1.0, 0.85), grade(bp, 0.92, 0.72)
    lx, ly = lid_cx - lp.width // 2, lid_top
    # 箱の位置は、実物写真でのふたとの位置関係（＋ずらし量、実物写真の画素単位）で決める
    bx = lx + round((bb[0] - lb[0] + box_dx) * scale)
    by = ly + round((bb[1] - lb[1] + box_dy) * scale)

    canvas = bg.copy()

    def shadow(m, x, y, off, blur, alpha):
        s = Image.new("L", canvas.size, 0)
        s.paste(m, (x + off[0], y + off[1]))
        canvas.paste((0, 0, 0), (0, 0), s.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: round(v * alpha)))

    shadow(lm, lx, ly, (10, 18), 18, 0.5)
    canvas.paste(lp, (lx, ly), lm)
    shadow(bm, bx, by, (6, 16), 20, 0.6)  # 落ち影
    shadow(bm, bx, by, (0, 4), 4, 0.5)    # 接地影
    canvas.paste(bp, (bx, by), bm)

    # 背景の文字をふたより手前に戻す（指定範囲の明るい文字部分だけを重ね直す）
    if text_front:
        x0, y0, x1, y1 = text_front
        area = Image.new("L", bg.size, 0)
        ImageDraw.Draw(area).rectangle([x0, y0, x1, y1], fill=255)
        tm = ImageChops.multiply(area, bg.convert("L").point(lambda v: 255 if v > 110 else 0))
        tm = tm.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1))
        canvas.paste((0, 0, 0), (3, 5), tm.filter(ImageFilter.GaussianBlur(6)).point(lambda v: round(v * 0.7)))
        canvas.paste(bg, (0, 0), tm)

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, "PNG")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bg", required=True, help="Gemini の背景（文字・ボタン入り、商品なし）")
    p.add_argument("--out", required=True)
    p.add_argument("--scale", type=float, default=0.6, help="実物写真に対する縮尺")
    p.add_argument("--lid-cx", type=int, default=540, help="ふたの中心 x（1080 基準）")
    p.add_argument("--lid-top", type=int, default=400, help="ふたの上端 y（1080 基準）")
    p.add_argument("--box-dx", type=int, default=0, help="箱をふたから右へずらす量（実物写真の画素、0以上）")
    p.add_argument("--box-dy", type=int, default=0, help="箱をふたへ上に寄せる量（実物写真の画素、0以下）")
    p.add_argument("--text-front", help="ふたより手前に戻す文字の範囲 x0,y0,x1,y1（1080 基準）")
    a = p.parse_args()
    tf = tuple(int(v) for v in a.text_front.split(",")) if a.text_front else None
    print(composite(a.bg, a.out, a.scale, a.lid_cx, a.lid_top, a.box_dx, a.box_dy, tf))


if __name__ == "__main__":
    main()
