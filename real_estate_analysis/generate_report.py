"""
generate_report.py
==================
Generates the Chinese PDF market analysis report:
  市场分析报告_2026.pdf

Requires:
    pip install reportlab pillow

Usage
-----
    python generate_report.py
"""

import os
from datetime import date

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable, Image, KeepTogether, PageBreak, Paragraph,
    SimpleDocTemplate, Spacer, Table, TableStyle,
)

from config import DATA_DIR, FONT_PATH

# ── Constants ─────────────────────────────────────────────────────────────────
W, H   = A4
NAVY   = colors.HexColor("#1A3A5C")
TEAL   = colors.HexColor("#1A6B9A")
ACCENT = colors.HexColor("#E67E22")
LGRAY  = colors.HexColor("#F2F4F7")
MGRAY  = colors.HexColor("#CCCCCC")
WHITE  = colors.white
GREEN  = colors.HexColor("#1E8449")

OUT_PDF = os.path.join(DATA_DIR, "市场分析报告_2026.pdf")

# ── Font registration ─────────────────────────────────────────────────────────
pdfmetrics.registerFont(TTFont("CJK", FONT_PATH))


# ── Style factory ─────────────────────────────────────────────────────────────
def style(name, size=10, color=colors.black, align=TA_LEFT,
          leading=None, spaceAfter=4, spaceBefore=0, bold=False):
    return ParagraphStyle(
        name, fontName="CJK", fontSize=size, textColor=color,
        alignment=align, leading=leading or size * 1.4,
        spaceAfter=spaceAfter, spaceBefore=spaceBefore,
    )


S_COVER_TITLE = style("ct", size=28, color=WHITE, align=TA_CENTER, leading=38)
S_COVER_SUB   = style("cs", size=14, color=colors.HexColor("#BDC3C7"), align=TA_CENTER)
S_COVER_DATE  = style("cd", size=11, color=colors.HexColor("#ECF0F1"), align=TA_CENTER)
S_H1          = style("h1", size=17, color=NAVY, bold=True, spaceBefore=14, spaceAfter=6)
S_H2          = style("h2", size=13, color=TEAL, bold=True, spaceBefore=10, spaceAfter=4)
S_H3          = style("h3", size=11, color=NAVY, bold=True, spaceBefore=6,  spaceAfter=3)
S_BODY        = style("body", size=9.5, leading=15, spaceAfter=5)
S_CAPTION     = style("cap", size=8, color=colors.HexColor("#666666"), align=TA_CENTER, spaceAfter=8)
S_TOC_ENTRY   = style("toc", size=10, leading=18)


# ── Helpers ───────────────────────────────────────────────────────────────────
def embed_image(path, max_w=16 * cm):
    if not os.path.exists(path):
        return Paragraph(f"[图表未找到: {os.path.basename(path)}]", S_CAPTION)
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        iw, ih = im.size
    fw = min(max_w, W - 4 * cm)
    return Image(path, width=fw, height=fw * (ih / iw))


def chart_block(path, caption):
    return KeepTogether([embed_image(path), Paragraph(caption, S_CAPTION), Spacer(1, 0.3 * cm)])


def divider():
    return HRFlowable(width="100%", thickness=0.5, color=MGRAY, spaceAfter=8, spaceBefore=4)


def summary_table(headers, rows, col_widths=None):
    h_cells = [Paragraph(h, style("th", size=8.5, color=WHITE, bold=True, align=TA_CENTER))
               for h in headers]
    d_cells = [[Paragraph(str(c), style("td", size=8.5, align=TA_CENTER)) for c in row]
               for row in rows]
    cw = col_widths or [(W - 4 * cm) / len(headers)] * len(headers)
    t = Table([h_cells] + d_cells, colWidths=cw)
    t.setStyle(TableStyle([
        ("BACKGROUND",     (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LGRAY]),
        ("GRID",           (0, 0), (-1, -1), 0.5, MGRAY),
        ("TOPPADDING",     (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 5),
        ("ALIGN",          (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def town_overview_table():
    headers = ["城镇", "学区评级", "成交中位价", "至波士顿", "至Exeter", "亚裔人口", "适合人群"]
    rows = [
        ["Winchester",           "A级\n(MA #16高中)",  "~$1.74M",       "~25分钟", "~55分钟",   "15.7%", "华人社区最强，顶级学区，距波士顿最近"],
        ["Lynnfield",            "A级\n(MA #25高中)",  "~$1M",          "~25分钟", "~50分钟",   "中等",  "低调高端，波士顿与Exeter双优位置"],
        ["Andover /\nN. Andover","A级\n(MA #24高中)",  "$742K–$1.07M",  "~45分钟", "~38-40分钟","7–8%",  "华人社区，Phillips Academy文化，价格跨度大"],
        ["Newburyport",          "A−级\n(MA #67高中)", "~$900K–$1.1M",  "~55分钟", "~20分钟",   "低",    "海岸生活方式，距Exeter最近的优质市场"],
        ["Amesbury",             "B级",                "~$530–$570K",   "~60分钟", "~15分钟",   "低",    "最具性价比，距Exeter绝对最近"],
    ]
    cw = [2.4*cm, 2.2*cm, 2.4*cm, 1.8*cm, 2.0*cm, 1.6*cm, 4.8*cm]

    def hcell(txt):
        return Paragraph(txt, style("th2", size=8, color=WHITE, bold=True, align=TA_CENTER))

    def dcell(txt, align=TA_CENTER, bold=False):
        return Paragraph(txt, style("td2", size=8, align=align, leading=11))

    h_row  = [hcell(h) for h in headers]
    d_rows = [[dcell(r[0], bold=True), dcell(r[1]), dcell(r[2]),
               dcell(r[3]), dcell(r[4]), dcell(r[5]), dcell(r[6], align=TA_LEFT)]
              for r in rows]

    grade_bg = [
        colors.HexColor("#D5F5E3"),  # Winchester  A
        colors.HexColor("#D5F5E3"),  # Lynnfield   A
        colors.HexColor("#D5F5E3"),  # Andover     A
        colors.HexColor("#FDFEE0"),  # Newburyport A-
        colors.HexColor("#FEF9E7"),  # Amesbury    B
    ]
    t = Table([h_row] + d_rows, colWidths=cw)
    ts = [
        ("BACKGROUND",    (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, LGRAY]),
        ("GRID",          (0, 0), (-1, -1), 0.5, MGRAY),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 5),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 5),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]
    for i, bg in enumerate(grade_bg, start=1):
        ts.append(("BACKGROUND", (1, i), (1, i), bg))
    t.setStyle(TableStyle(ts))
    return t


# ── Page callbacks ────────────────────────────────────────────────────────────
def on_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, W, H, fill=1, stroke=0)
    canvas.setFillColor(ACCENT)
    canvas.rect(0, H * 0.38, W, 0.6 * cm, fill=1, stroke=0)
    canvas.restoreState()


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("CJK", 7.5)
    canvas.setFillColor(colors.HexColor("#999999"))
    canvas.drawCentredString(
        W / 2, 1.5 * cm,
        f"大波士顿 / NH 海岸区域房产市场分析报告  |  2026年4月  |  第 {doc.page} 页",
    )
    canvas.restoreState()


# ── Story builder ─────────────────────────────────────────────────────────────
def build_story():
    story = []

    # Cover
    story += [
        Spacer(1, 5.5 * cm),
        Paragraph("大波士顿 / NH 海岸区域", S_COVER_TITLE),
        Spacer(1, 0.4 * cm),
        Paragraph("住宅市场分析报告", S_COVER_TITLE),
        Spacer(1, 3.5 * cm),
        Paragraph("数据来源：MLS 历史成交记录  |  分析区域：5 个核心市场", S_COVER_SUB),
        Spacer(1, 0.5 * cm),
        Paragraph("数据时间范围：2021年4月 — 2026年4月", S_COVER_DATE),
        Spacer(1, 0.5 * cm),
        Paragraph(f"报告生成日期：{date.today().strftime('%Y年%m月%d日')}", S_COVER_DATE),
        PageBreak(),
    ]

    # TOC
    story.append(Paragraph("目录", S_H1))
    story.append(divider())
    toc_items = [
        ("一、执行摘要",                        "3"),
        ("二、各城镇综合概览",                  "3"),
        ("三、Amesbury vs Newburyport 对比分析", "4"),
        ("四、5大市场综合对比",                  "6"),
        ("五、关键结论",                         "8"),
    ]
    toc_data = [[Paragraph(t, S_TOC_ENTRY),
                 Paragraph(p, style("tp", size=10, align=TA_RIGHT))]
                for t, p in toc_items]
    toc_t = Table(toc_data, colWidths=[13 * cm, 3 * cm])
    toc_t.setStyle(TableStyle([
        ("LINEBELOW",     (0, 0), (-1, -1), 0.3, MGRAY),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [toc_t, PageBreak()]

    # 一、Executive Summary
    story.append(Paragraph("一、执行摘要", S_H1))
    story.append(divider())
    story.append(Paragraph(
        "本报告基于 MLS 系统导出的历史成交数据，覆盖大波士顿北部至新罕布什尔海岸区域共 5 个核心住宅市场，"
        "分析时间跨度为 2021年4月至 2026年4月，合计样本量约 4,900 套成交房源。"
        "核心指标包括成交中位价、每平方英尺中位价及挂牌天数（DOM）。", S_BODY))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("各市场核心指标汇总（2021—2025年）", S_H2))
    story.append(summary_table(
        ["市场", "成交中位价（2025）", "5年涨幅", "$/sqft（2025）", "中位DOM", "S/L比率"],
        [
            ["Amesbury, MA",    "$725,000",   "+34%", "$377/sf", "20天", "100.1%"],
            ["Newburyport, MA", "$1,190,000", "+40%", "$550/sf", "22天",  "99.0%"],
            ["Andover, MA",     "$980,000",   "+21%", "$384/sf", "19天", "100.0%"],
            ["Winchester, MA",  "$1,800,000", "+31%", "$565/sf", "19天", "100.0%"],
            ["Lynnfield, MA",   "$1,058,000", "+28%", "$424/sf", "20天", "102.0%"],
        ]
    ))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("主要发现", S_H3))
    for b in [
        "全部5个市场挂牌天数中位值始终低于30天卖方市场基准线，显示持续供不应求格局。",
        "Winchester 为绝对高端市场，2025年成交中位价达 $1,800,000，$/sqft 高达 $565。",
        "Newburyport 5年涨幅最高（+40%），是区域升值最快的市场。",
        "Amesbury 绝对价格最低，但涨幅（+34%）位居第二，显示出强劲的追赶效应。",
        "2024—2025年各市场全面反弹，Sale/List 比率重回100%以上，多伦价竞购现象普遍。",
        "$/sqft 趋势比总价更能反映真实升值，5年平均涨幅约 20—40%。",
    ]:
        story.append(Paragraph(f"• {b}", S_BODY))

    # 二、Town Overview
    story += [Spacer(1, 0.5 * cm), Paragraph("二、各城镇综合概览", S_H1), divider()]
    story.append(Paragraph(
        "以下概览综合考量学区质量、房价水平、通勤距离及社区特征，帮助买家快速定位最匹配自身需求的城镇。"
        "学区评级参考 Niche.com 马萨诸塞州公立高中排名。", S_BODY))
    story.append(Spacer(1, 0.3 * cm))
    story.append(town_overview_table())
    story.append(Spacer(1, 0.3 * cm))
    legend_data = [[
        Paragraph("  ", style("l0", size=8)),
        Paragraph("■ 深绿 = A级学区",  style("l1", size=7.5, color=GREEN)),
        Paragraph("■ 浅黄 = A−级学区", style("l2", size=7.5, color=colors.HexColor("#B7950B"))),
        Paragraph("■ 米色 = B级学区",  style("l3", size=7.5, color=colors.HexColor("#AAA"))),
    ]]
    lt = Table(legend_data, colWidths=[1*cm, 4*cm, 4*cm, 4*cm])
    lt.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("TOPPADDING", (0,0), (-1,-1), 2)]))
    story += [lt, PageBreak()]

    # 三、Amesbury vs Newburyport
    story.append(Paragraph("三、Amesbury vs Newburyport 对比分析", S_H1))
    story.append(divider())
    story.append(Paragraph(
        "两市同属马萨诸塞州梅里马克河谷海岸地带，地理位置相近，但定价层级差异显著。"
        "Newburyport 以历史街区、港口景观及高收入人群为核心吸引力；"
        "Amesbury 定价更亲民，近年呈现较快追赶态势。", S_BODY))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph("市场基本面对比", S_H3))
    story.append(summary_table(
        ["指标", "Amesbury, MA", "Newburyport, MA"],
        [
            ["样本量（5年）",     "633套",         "717套"],
            ["成交中位价（总体）","$635,000",       "$985,000"],
            ["每平方英尺（总体）","$339/sf",        "$504/sf"],
            ["中位挂牌天数",      "20天",           "20天"],
            ["S/L 比率（中位）",  "102.4%",         "100.0%"],
            ["5年价格涨幅",       "+34%",           "+40%"],
            ["价格区间",          "$200K — $2.78M", "$415K — $4.15M"],
        ]
    ))
    story.append(Spacer(1, 0.3 * cm))
    for path, cap in [
        (os.path.join(DATA_DIR, "Amesbury_vs_Newburyport_median_sale_price_CN.png"),
         "图1：Amesbury vs Newburyport — 成交中位价走势对比"),
        (os.path.join(DATA_DIR, "Amesbury_vs_Newburyport_price_per_sqft_CN.png"),
         "图2：Amesbury vs Newburyport — 每平方英尺走势对比"),
        (os.path.join(DATA_DIR, "Amesbury_vs_Newburyport_DOM_CN.png"),
         "图3：Amesbury vs Newburyport — 挂牌天数走势对比"),
    ]:
        story.append(chart_block(path, cap))
    story.append(Paragraph("关键观察", S_H3))
    for b in [
        "Newburyport 中位价约为 Amesbury 的 1.55倍，价差稳定在 $350,000 左右。",
        "两市 DOM 走势高度同步，说明需求驱动因素相同（利率、就业、库存）。",
        "Amesbury $/sqft 涨幅斜率更陡，追赶效应明显，对价格敏感型买家具吸引力。",
        "2025年两市 S/L 比率均接近100%，市场趋于平衡但仍偏向卖方。",
    ]:
        story.append(Paragraph(f"• {b}", S_BODY))
    story.append(PageBreak())

    # 四、5-Market Comparison
    story.append(Paragraph("四、5大市场综合对比", S_H1))
    story.append(divider())
    story.append(Paragraph(
        "将 Amesbury、Newburyport、Andover、Winchester、Lynnfield 五个马萨诸塞州核心市场合并分析，"
        "覆盖从入门级（$635K）到高端豪宅（$1.8M）的完整价格梯队，合计约 4,900 套有效成交记录。", S_BODY))
    story.append(Spacer(1, 0.2 * cm))
    for path, cap in [
        (os.path.join(DATA_DIR, "5market_median_sale_price_CN.png"), "图4：5大市场 — 成交中位价走势对比"),
        (os.path.join(DATA_DIR, "5market_price_per_sqft_CN.png"),    "图5：5大市场 — 每平方英尺成交价走势对比"),
        (os.path.join(DATA_DIR, "5market_DOM_CN.png"),               "图6：5大市场 — 挂牌天数走势对比"),
    ]:
        story.append(chart_block(path, cap))
    story.append(Paragraph("市场分层解读", S_H3))
    for tier, mkt, desc in [
        ("顶端豪宅层", "Winchester",         "$1,375K→$1,800K，$/sqft $481→$565，顶尖学区溢价显著"),
        ("高端层",     "Newburyport",        "$850K→$1,190K，历史港口城市，5年涨幅最高（+40%）"),
        ("中高端层",   "Lynnfield / Andover","$825K / $812K → $1,058K / $980K，优质郊区学区，家庭自住需求主导"),
        ("入门层",     "Amesbury",           "$541K→$725K，性价比最高，涨幅追赶明显"),
    ]:
        story.append(Paragraph(f"<b>{tier}：{mkt}</b> — {desc}", S_BODY))
    story.append(PageBreak())

    # 五、Conclusions
    story.append(Paragraph("五、关键结论", S_H1))
    story.append(divider())
    for title, desc in [
        ("持续卖方市场",
         "5个市场 DOM 均值约18—22天，S/L 比率普遍≥100%，供应长期短缺格局未改变。"),
        ("价格已完成永久性重置",
         "$/sqft 较2021年涨幅约20—40%，并未随利率上升大幅回落，说明价格底部已被上移。"),
        ("2023年软着陆，2024—2025年强势回归",
         "利率冲击导致2023年短暂量减，但价格并未崩盘；2024年起各市场全面反弹。"),
        ("2026年数据仍早",
         "各市场2026年样本量较少（19—57套），需观察全年完整数据再作年度判断。"),
    ]:
        story.append(Paragraph(f"<b>{title}</b>", S_H3))
        story.append(Paragraph(desc, S_BODY))

    story += [
        Spacer(1, 0.8 * cm),
        divider(),
        Paragraph(
            "本报告数据来源于 MLS 系统历史成交记录，仅供参考，不构成投资建议。"
            "市场状况随时变化，建议结合当前挂牌库存及利率环境综合判断。",
            style("disc", size=8, color=colors.HexColor("#888888"), align=TA_CENTER),
        ),
    ]
    return story


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    doc = SimpleDocTemplate(
        OUT_PDF, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2.2*cm, bottomMargin=2.2*cm,
        title="大波士顿/NH海岸区域住宅市场分析报告",
        author="TMG Real Estate Analysis",
    )
    doc.build(build_story(), onFirstPage=on_cover, onLaterPages=on_page)
    print(f"PDF saved: {OUT_PDF}")
