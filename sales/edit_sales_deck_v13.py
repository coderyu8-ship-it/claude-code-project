import copy, sys
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
FONT = 'Noto Sans JP'
INK = RGBColor(0x2A, 0x2F, 0x33); SUB = RGBColor(0x5F, 0x66, 0x6B); TEAL = RGBColor(0x14, 0x5F, 0x6B)
TERRA = RGBColor(0xD9, 0x76, 0x4A); CREAM = RGBColor(0xF1, 0xE9, 0xDC); LINE = RGBColor(0xE6, 0xDD, 0xCF); WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GOLD = TEAL
W, MX = 12192000, 762000
CW = W - 2 * MX
SRC, OUT, HELPERS = sys.argv[1:4]
exec(open(HELPERS).read())
prs = Presentation(SRC)
S = list(prs.slides)
s26, s27, s28 = S[25], S[26], S[27]


def shp(s, i):
    return list(s.shapes)[i]


def delete(x):
    x._element.getparent().remove(x._element)


def is_pageno(x):
    return x.has_text_frame and x.text_frame.text.strip().isdigit() and x.left > 10900000 and x.top > 6400000


def clear_body(s, keep):
    for i, x in reversed(list(enumerate(s.shapes))):
        if i not in keep and not is_pageno(x):
            delete(x)


def set_notes(s, body):
    ns = s.notes_slide
    if ns.notes_text_frame is None:
        src = [x for x in S if x.has_notes_slide and x.notes_slide.notes_text_frame is not None][0].notes_slide
        ph = [p for p in src.placeholders if p.placeholder_format.type == 2][0]
        ns.shapes._spTree.append(copy.deepcopy(ph._element))
    ns.notes_text_frame.text = body.strip()


def lead(s, t):
    text(s, MX, 1200000, CW, 300000, t, 14, True, TEAL)


# 上原さんが色付けした一覧はそのまま使う
cust_list = copy.deepcopy(shp(s26, 10)._element)
cust_sub = shp(s26, 9).text_frame.text
part_list = copy.deepcopy(shp(s26, 15)._element)
notice = shp(s26, 16).text_frame.text
voices = [shp(s28, i).text_frame.text for i in (10, 14, 18, 22, 26)]
call_out = shp(s28, 27).text_frame.text

# ---- 26枚目：お客様になり得る方 ------------------------------------------
clear_body(s26, keep={0, 1, 2, 3, 4, 5})
lead(s26, 'お客様になり得る方')
LW = 5000000
box(s26, MX, 1650000, LW, 4150000, fill=WHITE, line=LINE)
box(s26, MX, 1650000, LW, 50800, fill=TERRA)
text(s26, MX + 300000, 1850000, LW - 600000, 400000, 'つながりたい方', 18, True)
text(s26, MX + 300000, 2300000, LW - 600000, 300000, cust_sub, 12, False, SUB)
s26.shapes._spTree.append(cust_list)
cl = list(s26.shapes)[-1]
cl.left, cl.top, cl.width = Emu(MX + 300000), Emu(2800000), Emu(LW - 600000)

RX = MX + LW + 300000
RW = W - MX - RX
text(s26, RX, 1650000, RW, 300000, 'こんな声を聞いたら', 13, True, TEAL)
for i, v in enumerate(voices):
    y = 1980000 + i * 520000
    box(s26, RX, y, RW, 450000, fill=CREAM)
    box(s26, RX, y, 50800, 450000, fill=TEAL)
    text(s26, RX + 200000, y + 60000, 500000, 330000, f'0{i+1}', 13, True, TERRA, anchor=MSO_ANCHOR.MIDDLE)
    text(s26, RX + 700000, y + 60000, RW - 850000, 330000, v, 12.5, True, INK, anchor=MSO_ANCHOR.MIDDLE)
box(s26, RX, 4700000, RW, 1100000, fill=TEAL)
text(s26, RX + 250000, 4800000, RW - 500000, 300000, '声がけの例', 11, True, WHITE)
text(s26, RX + 250000, 5100000, RW - 500000, 650000, call_out, 14, True, WHITE, spacing=1.35)
text(s26, MX, 5950000, CW, 300000, notice, 10, False, SUB)
set_notes(s26, """
（紹介を目指す場合、または契約の話のあとに）最後に、お願いが二つあります。
一つ目は、お客様になり得る方のご紹介です。特に、美容・健康系で集客や売上に課題を抱えている事業者さんとは相性がいいです。
お会いした方から、こんな声を聞いたら私を思い出してください。
そのときは「現在の売り方などを見直してくれる集客プランナーがいるよ」と声をかけていただけると嬉しいです。
お会いした方には、ぜひ「今の悩み」と「今後の目標」を聞いてみてください。そこにヒントがあります。
（対象外の方は、角が立たないよう「お役に立てる範囲が限られてしまうので」と伝える）
""")

# ---- 27枚目：協業パートナーになり得る方＋紹介パートナー制度 -------------------
clear_body(s27, keep={0, 1, 2, 3, 4, 5})
for x in list(s27.shapes):
    if x.has_text_frame and x.text_frame.text == 'REFERRAL PROGRAM':
        x.text_frame.paragraphs[0].runs[0].text = 'WHO TO INTRODUCE'
    if x.has_text_frame and x.text_frame.text == '紹介パートナー制度':
        x.text_frame.paragraphs[0].runs[0].text = 'ご紹介いただきたい方'
lead(s27, '協業パートナーになり得る方 ― 紹介し合うことで、お互いの収益に')
LW = 4300000
box(s27, MX, 1650000, LW, 4250000, fill=WHITE, line=LINE)
box(s27, MX, 1650000, LW, 50800, fill=TEAL)
text(s27, MX + 300000, 1850000, LW - 600000, 400000, 'つながりたい方', 18, True)
text(s27, MX + 300000, 2300000, LW - 600000, 300000, 'お互いに紹介し合える方', 12, False, SUB)
s27.shapes._spTree.append(part_list)
pl = list(s27.shapes)[-1]
pl.left, pl.top, pl.width = Emu(MX + 300000), Emu(2750000), Emu(LW - 600000)

RX = MX + LW + 300000
RW = W - MX - RX
text(s27, RX, 1650000, RW, 300000, '紹介パートナー制度：ご紹介が契約につながると、紹介料をお支払いします', 13, True, TEAL)
fees = [('集客顧問「ミチスジ」顧問プラン', '20%', '契約金額の20%', '毎月・契約が続く限り'),
        ('制作代行「カワリミ」', '10%', '契約金額の10%', '10万円以上の契約')]
fw = (RW - 200000) // 2
for i, (h_, pct, a_, b_) in enumerate(fees):
    x = RX + i * (fw + 200000)
    box(s27, x, 2000000, fw, 1250000, fill=CREAM)
    text(s27, x + 200000, 2080000, fw - 400000, 300000, h_, 11, True)
    text(s27, x + 200000, 2380000, 1300000, 650000, pct, 32, True, TERRA)
    text(s27, x + 1450000, 2480000, fw - 1600000, 300000, a_, 11, True)
    text(s27, x + 1450000, 2780000, fw - 1600000, 300000, b_, 9.5, False, SUB)

box(s27, RX, 3400000, RW, 1350000, fill=TEAL)
text(s27, RX + 250000, 3480000, RW - 500000, 300000, '収益のイメージ（1件ご紹介の場合）', 11, True, WHITE)
text(s27, RX + 250000, 3800000, RW - 500000, 900000, [
    ('顧問プラン（月額49,800円）→ 毎月 約1万円（1年で約12万円）', 13, True, WHITE),
    ('LP制作（100,000円）→ 1万円', 13, True, WHITE)], spacing=1.6)

steps = ['ご紹介', '商談は私が担当', '直接契約', '紹介料お支払い']
sw = (RW - 3 * 120000) // 4
for i, t in enumerate(steps):
    x = RX + i * (sw + 120000)
    box(s27, x, 4900000, sw, 520000, fill=WHITE, line=LINE)
    o = box(s27, x + 100000, 5010000, 300000, 300000, fill=TEAL, shape=MSO_SHAPE.OVAL)
    text(s27, x + 100000, 5010000, 300000, 300000, str(i + 1), 10, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s27, x + 450000, 4960000, sw - 500000, 400000, t, 10, True, INK, anchor=MSO_ANCHOR.MIDDLE)
text(s27, RX, 5520000, RW, 400000, 'メリット：自社サービスの付加価値として提案できる／商談は私が行うのでリスクなく収益源になる／薬機法対応を任せられる', 10, False, SUB, spacing=1.4)
text(s27, MX, 6050000, CW, 250000, '※ 収益イメージは税込価格をもとにした目安です。紹介料は着金確認後にお支払いします。', 9, False, SUB)
set_notes(s27, """
二つ目は、協業パートナーになり得る方とのつながりです。
特に、医療・美容機器ディーラー、店舗物件の不動産仲介、ビジネスマッチングサービスの運営者の方とは、お互いのお客様を紹介し合える関係を作りたいと思っています。
私からご紹介するのはもちろん、○○さんからのご紹介が契約につながった場合は、紹介料をお支払いしています。
例えば顧問プランを1件ご紹介いただくと、契約が続く限り毎月約1万円。1年続けば約12万円になります。
商談や提案はすべて私が行うので、○○さんはおつなぎいただくだけで大丈夫です。
（相手が協業パートナー候補なら、ここで「逆に、私から○○さんにご紹介できるのはどんな方ですか？」と聞く）
""")

# ---- 28枚目を削除（26・27に統合） ------------------------------------------
lst = prs.slides._sldIdLst
sid = list(lst)[27]
prs.part.drop_rel(sid.rId)
lst.remove(sid)

# ---- ページ番号を振り直し
for n, s in enumerate(prs.slides, 1):
    for x in s.shapes:
        if is_pageno(x):
            ts = list(x.text_frame._txBody.iter(qn('a:t')))
            ts[0].text = str(n)
            for t in ts[1:]:
                t.text = ''
prs.save(OUT)
print('saved', len(prs.slides))
