"""BNIメインプレゼン用スライドの部品。使い方は example.py を参照。"""
import copy
import re

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

BG, TEAL, INK, OR = "FAF6EF", "145F6B", "2A2F33", "D9764A"
BEIGE, LINE, GRAY, WHITE = "F1E9DC", "E6DDCF", "5F666B", "FFFFFF"
FONT = "Noto Sans JP"
L, W = .625, 8.75  # 左余白と本文幅（インチ）
CENTER, LEFT = PP_ALIGN.CENTER, PP_ALIGN.LEFT
MID, TOP = MSO_ANCHOR.MIDDLE, MSO_ANCHOR.TOP
PICTURE = 18


def as_list(v):
    return [v] if isinstance(v, str) else list(v)


def write(tf, lines, size=24, color=INK, bold=True, align=LEFT, anchor=MID, spacing=1.35, sizes=None):
    """lines: 段落のリスト。段落は文字列か [文字列 | (文字列, 色), ...]。sizes: {段落番号: pt}"""
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(as_list(lines)):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.line_spacing = align, spacing
        for part in [line] if isinstance(line, str) else line:
            text, c = (part, color) if isinstance(part, str) else part
            r = p.add_run()
            r.text = text
            r.font.size, r.font.bold, r.font.name = Pt((sizes or {}).get(i, size)), bold, FONT
            r.font.color.rgb = RGBColor.from_string(c)
            rpr = r._r.get_or_add_rPr()
            rpr.set("lang", "ja-JP")
            etree.SubElement(rpr, qn("a:ea")).set("typeface", FONT)


class Deck:
    ROWS3 = [(6.2, 1.13 + i * 1.42, 3.18, 1.28) for i in range(3)]
    ROWS2 = [(5.9, 1.13 + i * 2.12, 3.48, 1.95) for i in range(2)]
    PAIR = [(L, 1.13, 4.2, 2.15), (5.175, 1.13, 4.2, 2.15)]
    HALF, WIDE = [(5, 0, 5, 5.625)], [(0, 1.12, 10, 2.33)]

    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(10), Inches(5.625)
        for rel in self.prs.slide_master.part.rels.values():
            if rel.reltype.endswith("/theme"):
                xml = rel.target_part.blob.decode()
                rel.target_part._blob = re.sub(r'(<a:(?:latin|ea) typeface=")[^"]*', r"\1" + FONT, xml).encode()
        ls = self.prs.slide_layouts
        proto = copy.deepcopy(next(p for p in ls[8].placeholders if p.placeholder_format.type == PICTURE)._element)
        self.layouts = {
            "plain": self._layout(ls[5], "見出し", [], proto),
            "half": self._layout(ls[8], "左文章＋右画像", self.HALF, proto),
            "wide": self._layout(ls[7], "横長画像＋帯", self.WIDE, proto),
            "rows3": self._layout(ls[1], "3項目＋画像", self.ROWS3, proto),
            "rows2": self._layout(ls[2], "2項目＋画像", self.ROWS2, proto),
            "pair": self._layout(ls[4], "左右2画像", self.PAIR, proto),
        }
        self.marks = []

    def _layout(self, l, name, boxes, proto):
        l.name = name
        for ph in list(l.placeholders):
            if ph.placeholder_format.type != 1:
                ph._element.getparent().remove(ph._element)
        l.background.fill.solid()
        l.background.fill.fore_color.rgb = RGBColor.from_string(BG)
        t = l.placeholders[0]
        t.left, t.top, t.width, t.height = map(Inches, (.78, .47, 4.1 if boxes is self.HALF else 8.6, .43))
        body = t._element.txBody.find(qn("a:bodyPr"))
        for e in list(body):
            body.remove(e)
        for k, box in enumerate(boxes):
            e = copy.deepcopy(proto)
            e.nvSpPr.cNvPr.set("id", str(50 + k))
            e.nvSpPr.cNvPr.set("name", f"画像{k + 1}")
            e.nvSpPr.nvPr.find(qn("p:ph")).set("idx", str(20 + k))
            l.shapes._spTree.append(e)
            p = next(q for q in l.placeholders if q.placeholder_format.idx == 20 + k)
            p.left, p.top, p.width, p.height = map(Inches, box)
            p.text_frame.text = " "
        return l

    # ---- 基本の図形（独自の図を足す時にも使う） ----
    def text(self, s, x, y, w, h, lines, **k):
        t = s.shapes.add_textbox(*map(Inches, (x, y, w, h)))
        write(t.text_frame, lines, **k)
        return t

    def box(self, s, x, y, w, h, fill, line=None, lines=None, shape=MSO_SHAPE.RECTANGLE, **k):
        r = s.shapes.add_shape(shape, *map(Inches, (x, y, w, h)))
        style = r._element.find(qn("p:style"))
        if style is not None:
            r._element.remove(style)
        r.fill.solid()
        r.fill.fore_color.rgb = RGBColor.from_string(fill)
        if line:
            r.line.color.rgb, r.line.width = RGBColor.from_string(line), Pt(1)
        else:
            r.line.fill.background()
        if lines:
            write(r.text_frame, lines, **{"align": CENTER, **k})
        return r

    def arrow(self, s, x, y, size=.24, down=False):
        a = self.box(s, x, y, size, size * .8, OR, shape=MSO_SHAPE.ISOSCELES_TRIANGLE)
        a.rotation = 180 if down else 90

    def band(self, s, text, y=4.5):
        self.box(s, L, y, W, .62, TEAL, lines=text, size=20, color=WHITE, spacing=1)

    def _slide(self, layout, title, mark):
        s = self.prs.slides.add_slide(self.layouts[layout])
        write(s.shapes.title.text_frame, title, size=22 if len(title) < 13 or layout != "half" else 20, spacing=1)
        self.box(s, L, .47, .062, .43, TEAL)
        self.marks.append(mark)
        return s

    def _images(self, s, boxes, images, labels, size=14):
        phs = {p.placeholder_format.idx: p for p in s.placeholders}
        for k, b in enumerate(boxes):
            path, label = (images or [None] * 9)[k], (labels or [None] * 9)[k]
            if path:
                pic = phs[20 + k].insert_picture(path)
                pic._element.nvPicPr.cNvPr.set("descr", "".join(as_list(label or "画像")))
            elif label:
                lab = as_list(label)
                r = self.box(s, *b, LINE, "BDB3A1", ["【画像】" + lab[0]] + lab[1:], size=size, color=GRAY, anchor=TOP, spacing=1.2)
                r.text_frame.margin_top = Inches(.15)
                r.name = "画像の説明（写真を入れたら削除可）"
                s.shapes._spTree.remove(r._element)
                s.shapes._spTree.insert(2, r._element)
            else:
                raise ValueError("image か label のどちらかが必要です")

    # ---- スライドの型 ----
    def cover(self, role, name, mark, title="メインプレゼン"):
        s = self.prs.slides.add_slide(self.layouts["plain"])
        t = s.shapes.title
        t.left, t.top, t.width, t.height = map(Inches, (L, 1.35, W, 1))
        write(t.text_frame, title, size=54, align=CENTER, spacing=1)
        self.box(s, 4.6, 2.62, .8, .05, OR)
        self.text(s, L, 2.95, W, .5, role, size=26, color=TEAL, align=CENTER, spacing=1)
        self.text(s, L, 3.65, W, .6, name, size=32, align=CENTER, spacing=1)
        self.marks.append(mark)
        return s

    def message(self, title, lines, mark, size=32, color=INK, sizes=None, spacing=1.6):
        s = self._slide("plain", title, mark)
        self.text(s, L, 1.13, W, 3.94, lines, size=size, color=color, align=CENTER, spacing=spacing, sizes=sizes)
        return s

    def rows(self, title, items, mark):
        """items: [(用語, 説明)] 最大3つ"""
        s = self._slide("plain", title, mark)
        for i, (a, b) in enumerate(items):
            y = 1.3 + i * 1.25
            self.text(s, L, y, 2.4, 1.05, a, size=36 if len(a) < 4 else 24, color=OR, spacing=1)
            self.text(s, 3.1, y, 6.25, 1.05, b, size=24, spacing=1.2)
            if i < len(items) - 1:
                self.box(s, L, y + 1.14, W, .012, LINE)
        return s

    def rows_with_images(self, title, items, mark):
        """items: [dict(name=, lines=, label= または image=)] 2つか3つ"""
        n = len(items)
        boxes = {2: self.ROWS2, 3: self.ROWS3}[n]
        s = self._slide(f"rows{n}", title, mark)
        self._images(s, boxes, [d.get("image") for d in items], [d.get("label") for d in items], 12)
        for d, (x, y, w, h) in zip(items, boxes):
            self.text(s, L, y + .05, x - L - .2, .4, d["name"], size=18 if n == 3 else 22, color=d.get("color", GRAY), spacing=1)
            self.text(s, L, y + .5, x - L - .2, h - .55, d["lines"], size=27 if n == 3 else 22, color=TEAL if n == 3 else INK, spacing=1.25)
            if (x, y, w, h) != boxes[-1]:
                self.box(s, L, y + h + .075, x - L - .2, .012, LINE)
        return s

    def table(self, title, items, mark, note=None):
        """2列の表。items: [(名前, 説明)] 最大7行"""
        s = self._slide("plain", title, mark)
        step = 4.025 / len(items)
        for i, (a, b) in enumerate(items):
            y = 1.08 + i * step
            self.box(s, L, y, 3.1, step - .035, TEAL, lines=a, size=18, color=WHITE, spacing=1)
            self.box(s, L + 3.1, y, W - 3.1, step - .035, WHITE, LINE)
            self.text(s, L + 3.32, y, W - 3.4, step - .035, b, size=20, spacing=1)
        if note:
            self.text(s, L, 5.17, 8.6, .25, note, size=12, color=GRAY, bold=False, spacing=1)
        return s

    def text_image(self, title, lines, mark, image=None, label=None, size=27, color=INK, sizes=None):
        s = self._slide("half", title, mark)
        self._images(s, self.HALF, [image], [label], 16)
        self.text(s, L, 1.13, 4.25, 3.94, lines, size=size, color=color, sizes=sizes, spacing=1.45)
        return s

    def hero(self, title, small, big, mark, image=None, label=None):
        s = self._slide("wide", title, mark)
        self._images(s, self.WIDE, [image], [label], 16)
        self.box(s, 0, 3.45, 10, 2.175, TEAL)
        self.box(s, 0, 3.45, .22, 2.175, OR)
        self.text(s, L, 3.65, 9, .4, small, size=18, color=WHITE, spacing=1)
        self.text(s, L, 4.15, 9, .9, big, size=30, color=WHITE, spacing=1)
        return s

    def flow(self, title, steps, mark, issues, fixes=None, heat=None, message=None):
        """左端に行見出しが付くフローチャート（4工程）。
        issues/fixes: 工程ごとの課題と修正ポイント（行リスト）。heat: 見込み客の気持ち（低→高の順）。
        message: 課題だけの時に、下部へ置くひと言"""
        s = self._slide("plain", title, mark)
        n, w, step = len(steps), 1.83, 2.0
        rows = [("媒体", 1.1, .55), ("課題", 1.71, .72), (["修正", "ポイント"], 2.49, 1.2), (["見込み客", "の熱量"], 3.75, 1.3)]
        if not fixes:
            rows = [("媒体", 1.25, .8), ("課題", 2.12, 1.7)]
        elif not heat:
            rows = rows[:3]
        for name, y, h in rows:
            self.box(s, L, y, .82, h, GRAY, lines=name, size=16 if isinstance(name, str) else 13, color=WHITE, spacing=1.15)
        for i, a in enumerate(steps):
            x, last = 1.545 + i * step, i == n - 1
            _, y, h = rows[0]
            self.box(s, x, y, w, h, OR if last else TEAL, lines=a, size=18, color=WHITE, spacing=1)
            if not last:
                self.arrow(s, x + w - .005, y + h / 2 - .075, .18)
            _, y, h = rows[1]
            self.box(s, x, y, w, h, WHITE, LINE, issues[i], size=14 if fixes else 19,
                     color=GRAY if fixes else OR if last else INK, spacing=1.15 if fixes else 1.3)
            if fixes:
                _, y, h = rows[2]
                self.box(s, x, y, w, h, BEIGE, lines=fixes[i], size=17, color=OR if last else INK, spacing=1.2)
            if fixes and heat:
                self.box(s, x, 3.75, w, 1.3, WHITE, LINE)
                self.text(s, x, 3.83, w, .35, f"「{heat[i]}」", size=16, color=OR, align=CENTER, spacing=1)
                for k in range(n):
                    bar = .2 + .13 * k
                    self.box(s, x + .36 + k * .29, 4.95 - bar, .24, bar, OR if k <= i else LINE)
        if message and not fixes:
            self.text(s, L, 4.1, W, .8, message, size=26, align=CENTER, spacing=1)
        return s

    def benefits(self, title, items, mark):
        """協業先向け。items: [(相手, 手伝えることの行リスト, 相手の得の行リスト)] 2つ"""
        s = self._slide("plain", title, mark)
        for i, (a, b, c) in enumerate(items):
            y = 1.15 + i * 2.05
            self.text(s, L, y, W, .5, a, size=26, color=TEAL, spacing=1)
            self.box(s, L, y + .62, 3.6, 1.05, WHITE, LINE, b, size=20, spacing=1.25)
            self.arrow(s, 4.38, y + 1.02, .3)
            self.box(s, 4.85, y + .62, 4.525, 1.05, OR, lines=c, size=21, color=WHITE, spacing=1.25)
        self.box(s, L, 3.01, W, .012, LINE)
        return s

    def two_images(self, title, items, mark, band=None):
        """items: [dict(lines=, label= または image=)] 2つ"""
        s = self._slide("pair", title, mark)
        self._images(s, self.PAIR, [d.get("image") for d in items], [d.get("label") for d in items], 15)
        for i, (d, (x, y, w, h)) in enumerate(zip(items, self.PAIR)):
            self.text(s, x, 3.38, .7, .95, str(i + 1), size=44, color=OR, spacing=1)
            self.text(s, x + .7, 3.38, w - .7, .95, d["lines"], size=23, spacing=1.2)
        if band:
            self.band(s, band)
        return s

    # ---- 仕上げ ----
    def save(self, path, script, extra_notes=None):
        """script: 読み原稿の全文。各スライドの mark の位置で区切ってノートに入れる。
        extra_notes: {スライド番号(1〜): 冒頭に足す注釈}"""
        slides = list(self.prs.slides)
        starts = []
        for i, m in enumerate(self.marks):
            if script.count(m) != 1:
                raise ValueError(f"{i + 1}枚目の mark は原稿に1回だけ出る一節にしてください（{script.count(m)}回）: {m}")
            starts.append(script.index(m))
        order = sorted(starts)
        if order[0] != len(script) - len(script.lstrip()):
            raise ValueError(f"原稿の冒頭がどのスライドにも入りません: {script[:order[0]][:40]}")
        ends = dict(zip(order, order[1:] + [len(script)]))
        for i, (s, a) in enumerate(zip(slides, starts), 1):
            note = script[a:ends[a]].strip()
            if extra_notes and i in extra_notes:
                note = extra_notes[i] + "\n\n" + note
            s.notes_slide.notes_text_frame.text = note
            self._number(s, i)
        self.prs.save(path)
        empty = [i for i, s in enumerate(slides, 1) for p in s.placeholders
                 if p.placeholder_format.type == PICTURE and not hasattr(p, "image")]
        print(f"{len(slides)}枚 / 差し込み枠 {len(empty)}か所（スライド {empty}）/ 読み原稿 {len(re.sub(chr(92) + 's', '', script))}字")

    def _number(self, s, i):
        r = self.box(s, 9.45, 5.25, .35, .24, TEAL, lines=" ", size=9, color=WHITE, spacing=1)
        p = r.text_frame.paragraphs[0]._p
        run = p.find(qn("a:r"))
        f = etree.Element(qn("a:fld"), id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum")
        f.append(copy.deepcopy(run.find(qn("a:rPr"))))
        etree.SubElement(f, qn("a:t")).text = str(i)
        p.replace(run, f)
