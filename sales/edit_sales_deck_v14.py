import copy, sys
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.oxml.ns import qn
FONT = 'Noto Sans JP'
INK = RGBColor(0x2A, 0x2F, 0x33); SUB = RGBColor(0x5F, 0x66, 0x6B); TEAL = RGBColor(0x14, 0x5F, 0x6B)
TERRA = RGBColor(0xD9, 0x76, 0x4A); CREAM = RGBColor(0xF1, 0xE9, 0xDC); LINE = RGBColor(0xE6, 0xDD, 0xCF); WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BEIGE = RGBColor(0xC9, 0xBD, 0xA8)
GOLD = TEAL
W, MX = 12192000, 762000
CW = W - 2 * MX
SRC, OUT, HELPERS = sys.argv[1:4]
exec(open(HELPERS).read())
prs = Presentation(SRC)
S = list(prs.slides)


def delete(x):
    x._element.getparent().remove(x._element)


def is_pageno(x):
    return x.has_text_frame and x.text_frame.text.strip().isdigit() and x.left > 10900000 and x.top > 6400000


def set_notes(s, body):
    ns = s.notes_slide
    if ns.notes_text_frame is None:
        src = [x for x in S if x.has_notes_slide and x.notes_slide.notes_text_frame is not None][0].notes_slide
        ph = [p for p in src.placeholders if p.placeholder_format.type == 2][0]
        ns.shapes._spTree.append(copy.deepcopy(ph._element))
    ns.notes_text_frame.text = body.strip()


# ---- 27枚目：収益イメージを削除して詰める ------------------------------------
s27 = S[26]
box_ = [x for x in s27.shapes if x.top == 3400000 and x.height == 1350000][0]
for x in list(s27.shapes):
    if x.has_text_frame and (x.text_frame.text.startswith('収益のイメージ') or x.text_frame.text.startswith('顧問プラン（月額')):
        delete(x)
delete(box_)
for x in s27.shapes:
    if 4800000 <= x.top < 5900000 and x.left >= 5300000:
        x.top = Emu(x.top - 1350000)
for x in list(s27.shapes):
    if x.has_text_frame and x.text_frame.text.startswith('※ 収益イメージ'):
        delete(x)
set_notes(s27, """
二つ目は、協業パートナーになり得る方とのつながりです。
特に、医療・美容機器ディーラー、店舗物件の不動産仲介、ビジネスマッチングサービスの運営者の方とは、お互いのお客様を紹介し合える関係を作りたいと思っています。
私からご紹介するのはもちろん、○○さんからのご紹介が契約につながった場合は、紹介料をお支払いしています。
商談や提案はすべて私が行うので、○○さんはおつなぎいただくだけで大丈夫です。
（相手が協業パートナー候補なら、ここで「逆に、私から○○さんにご紹介できるのはどんな方ですか？」と聞く）
""")

# ---- 新スライド：初期費用を抑えて、伴走する（7枚目の後） ----------------------
tpl = S[23]   # 料金一覧（カワリミ）の見出し・フッターを流用
s = prs.slides.add_slide(tpl.slide_layout)
for x in list(s.shapes):
    delete(x)
s.background.fill.solid()
s.background.fill.fore_color.rgb = RGBColor(0xFA, 0xF6, 0xEF)
for x in tpl.shapes:
    if (x.top < 1150000 and x.shape_type != 19) or x.top >= 6380000:
        s.shapes._spTree.append(copy.deepcopy(x._element))
for x in s.shapes:
    if x.has_text_frame and x.text_frame.text == 'PRICE':
        x.text_frame.paragraphs[0].runs[0].text = 'MY APPROACH'
    elif x.has_text_frame and x.text_frame.text.startswith('料金一覧'):
        rs = x.text_frame.paragraphs[0].runs
        rs[0].text = '私の提案スタイル'
        for e in rs[1:]:
            e._r.getparent().remove(e._r)
text(s, MX, 1200000, CW, 300000, '初期費用は相場の半額〜3分の1。小さく始めて、伴走しながら育てる', 14, True, TEAL)

# 左：棒グラフ（相場との比較）
LW = 6200000
box(s, MX, 1650000, LW, 4400000, fill=WHITE, line=LINE)
text(s, MX + 250000, 1760000, LW - 500000, 300000, '初期費用の比較（相場の目安との比較）', 12, True, INK)
cd = CategoryChartData()
cd.categories = ['LP制作', 'LINE構築', '集客顧問（月額）']
cd.add_series('一般的な相場', (30, 10, 10))
cd.add_series('U-ライティング', (10, 5, 4.98))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Emu(MX + 150000), Emu(2050000), Emu(LW - 300000), Emu(3300000), cd)
ch = gf.chart
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.TOP
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(10)
ch.legend.font.name = FONT
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
ch.category_axis.tick_labels.font.size = Pt(11)
ch.category_axis.tick_labels.font.name = FONT
ch.category_axis.format.line.color.rgb = LINE
plot = ch.plots[0]
plot.gap_width = 60
plot.overlap = -10
plot.has_data_labels = True
dl = plot.data_labels
dl.number_format = '0.##"万円"'
dl.number_format_is_linked = False
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size = Pt(11)
dl.font.bold = True
dl.font.name = FONT
for ser, col in zip(plot.series, (BEIGE, TEAL)):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = col
# 倍率の吹き出し
for i, (lab, x_off) in enumerate([('約1/3', 0), ('約1/2', 1), ('約1/2', 2)]):
    pass
text(s, MX + 250000, 5420000, LW - 500000, 550000, [('LP制作は相場の約3分の1、LINE構築・集客顧問は約半額から', 12, True, TERRA)])

# 右：伴走の流れ
RX = MX + LW + 300000
RW = W - MX - RX
text(s, RX, 1650000, RW, 300000, '初期費用を抑えて、伴走し続ける', 12, True, INK)
flow = [('小さく始める', '必要なところだけ、少額からスタート。資金が少なくても事業を前に進められます。'),
        ('伴走して改善', '数字を見ながら、何を直すかを一緒に決めます。作って終わりにしません。'),
        ('成果に合わせて広げる', '効果が見えたところに予算を寄せ、無理なく事業を育てます。')]
for i, (h_, b_) in enumerate(flow):
    y = 2000000 + i * 1350000
    box(s, RX, y, RW, 1150000, fill=CREAM if i == 0 else WHITE, line=LINE)
    o = box(s, RX + 200000, y + 330000, 500000, 500000, fill=TEAL, shape=MSO_SHAPE.OVAL)
    text(s, RX + 200000, y + 330000, 500000, 500000, str(i + 1), 16, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, RX + 900000, y + 150000, RW - 1050000, 350000, h_, 14, True, INK)
    text(s, RX + 900000, y + 500000, RW - 1050000, 620000, b_, 10.5, False, SUB, spacing=1.4)
    if i < 2:
        tri = box(s, RX + 350000, y + 1170000, 200000, 160000, fill=TERRA, shape=MSO_SHAPE.ISOSCELES_TRIANGLE)
        tri.rotation = 180
text(s, MX, 6110000, CW, 250000, '※ 相場は目安：LP制作は中央値30万円（PRONIアイミツ取引データ）、LINE構築は個人依頼の下限10万円、集客顧問は中小企業向け月額10万円〜（各社の公開記事より）。U-ライティングの価格は税込・最低価格。', 8, False, SUB)
set_notes(s, """
（よく聞く声03のあとに）
だから私は、資金が少ない方でも事業を前に進められるように、初期費用を可能な限り抑えた提案をしています。
例えばLP制作は、一般的な相場の3分の1くらい。LINEの構築や集客顧問も、相場のおよそ半額から始められます。
そのうえで、作って終わりではなく、数字を見ながら伴走し続けます。小さく始めて、効果が見えたところに予算を寄せていく。広告は投資なので、この順番が大事だと思っています。

【注意】他社が高いとは言わない。「相場の目安と比べると」という言い方にとどめる。
【根拠】LP制作の相場：PRONIアイミツの取引データで中央値30万円・平均40万円。LINE構築：個人依頼で初期10〜30万円。集客顧問：中小企業向けで月10〜30万円が目安（いずれも各社の公開記事）。
""")

# 並べ替え：7枚目の後へ
lst = prs.slides._sldIdLst
els = list(lst)
new_el = els[-1]
lst.remove(new_el)
els = list(lst)
els[6].addnext(new_el)

for n, sl in enumerate(prs.slides, 1):
    for x in sl.shapes:
        if is_pageno(x):
            ts = list(x.text_frame._txBody.iter(qn('a:t')))
            ts[0].text = str(n)
            for t in ts[1:]:
                t.text = ''
prs.save(OUT)
print('saved', len(prs.slides))
