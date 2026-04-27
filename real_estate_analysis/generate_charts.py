"""
generate_charts.py
==================
Generates all market analysis charts (EN + CN) for:
  - Individual markets: Amesbury, Newburyport, Andover, Winchester, Lynnfield
  - NH Exeter 5-mile and 10-mile radius
  - Amesbury vs Newburyport comparison
  - 5-market combined comparison

Output PNGs are saved to DATA_DIR (see config.py).

Usage
-----
    python generate_charts.py
"""

import os
import statistics
from collections import defaultdict
from datetime import datetime, timedelta

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from config import DATA_DIR, MARKETS
from utils import load_quarterly, yoy_changes

SUB_DIR = os.path.join(DATA_DIR, "5 10 mi from school")


# ── Font helpers ──────────────────────────────────────────────────────────────

def set_font(lang):
    if lang == "cn":
        plt.rcParams["font.family"] = ["STHeiti", "Arial Unicode MS", "sans-serif"]
    else:
        plt.rcParams["font.family"] = ["DejaVu Sans", "sans-serif"]
    plt.rcParams["axes.unicode_minus"] = False


# ── Single-market chart ───────────────────────────────────────────────────────

def make_single(csvpath, field, filename, title, ylabel, yformatter,
                color, low_n, lang, dom_mode=False):
    set_font(lang)
    quarters, medians, counts, ann_years, ann_med = load_quarterly(csvpath, field)
    yoy = yoy_changes(ann_years, ann_med)

    fig, ax = plt.subplots(figsize=(13, 7))
    fig.patch.set_facecolor("#F8F9FA")
    ax.set_facecolor("#F8F9FA")

    # Low-sample shading
    for i, q in enumerate(quarters):
        if counts[i] < low_n:
            end = quarters[i + 1] if i + 1 < len(quarters) else datetime(q.year + 1, 1, 1)
            ax.axvspan(q, end, alpha=0.12, color="orange", zorder=0)

    # DOM reference line
    if dom_mode:
        ref_lbl = "卖方市场基准线（≤30天）" if lang == "cn" else "Seller's market threshold (≤30 days)"
        ax.axhline(30, color="#E74C3C", lw=1.2, ls=":", alpha=0.6, label=ref_lbl)

    # Trend line
    x_num = np.array([(q - quarters[0]).days for q in quarters])
    z = np.polyfit(x_num, medians, 2)
    p = np.poly1d(z)
    x_sm = np.linspace(x_num[0], x_num[-1], 300)
    q_sm = [quarters[0] + timedelta(days=int(d)) for d in x_sm]
    trend_lbl = "趋势线（多项式拟合）" if lang == "cn" else "Trend (poly fit)"
    ax.plot(q_sm, p(x_sm), color="#AAAAAA", lw=1.5, ls="--", label=trend_lbl, zorder=1)

    # Main line + scatter
    qm_lbl = ("季度中位挂牌天数" if dom_mode else "季度中位价") if lang == "cn" \
              else ("Quarterly Median DOM" if dom_mode else "Quarterly Median")
    ax.plot(quarters, medians, color=color, lw=2, zorder=3, label=qm_lbl, alpha=0.85)
    ax.scatter(quarters, medians, s=[max(40, c * 5) for c in counts],
               color=color, zorder=4, edgecolors="white", lw=1.5, alpha=0.9)

    # Point labels
    for q, m, c in zip(quarters, medians, counts):
        n_s  = f"（n={c}）" if lang == "cn" else f"(n={c})"
        v_s  = (f"{m:.0f}天" if lang == "cn" else f"{m:.0f}d") if dom_mode else yformatter(m)
        ax.annotate(f"{v_s}\n{n_s}", xy=(q, m), xytext=(0, 11),
                    textcoords="offset points", ha="center", fontsize=7, color="#333333",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.7))

    # Annual median diamonds
    ann_lbl = ("年度中位挂牌天数" if dom_mode else "年度中位价") if lang == "cn" \
              else ("Annual Median DOM" if dom_mode else "Annual Median")
    ax.scatter([datetime(yr, 7, 1) for yr in ann_years],
               [ann_med[yr] for yr in ann_years],
               s=180, marker="D", color="white", edgecolors=color, lw=2.5, zorder=5,
               label=ann_lbl)

    # YoY arrows
    arrow_y = max(medians) * 1.10
    for i in range(1, len(ann_years)):
        y0, y1 = ann_years[i - 1], ann_years[i]
        if (y0, y1) not in yoy:
            continue
        pct = yoy[(y0, y1)]
        x0, x1 = datetime(y0, 7, 1), datetime(y1, 7, 1)
        xm = x0 + (x1 - x0) / 2
        ac = ("#27AE60" if pct < 0 else "#C0392B") if dom_mode \
             else ("#27AE60" if pct >= 0 else "#C0392B")
        sign = "+" if pct >= 0 else ""
        yl = "同比" if lang == "cn" else "YoY"
        ax.annotate("", xy=(x1, arrow_y), xytext=(x0, arrow_y),
                    arrowprops=dict(arrowstyle="->", color=ac, lw=1.6), zorder=6)
        ax.text(xm, arrow_y * 1.03, f"{sign}{pct:.1f}%\n{yl}",
                ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=ac,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=ac, alpha=0.85, lw=1),
                zorder=7)

    ax.set_ylim(0 if dom_mode else ax.get_ylim()[0], max(medians) * 1.28)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"{x:.0f}" if dom_mode else yformatter(x)))
    ax.set_xlabel("季度" if lang == "cn" else "Quarter", fontsize=11, labelpad=8)
    ax.set_ylabel(ylabel, fontsize=11, labelpad=8)
    ax.set_title(title, fontsize=14, fontweight="bold", pad=14)
    ax.grid(axis="y", ls="--", alpha=0.35)
    ax.grid(axis="x", ls=":", alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)

    note = (f"橙色阴影 = 成交量少于{low_n}套的季度 | 气泡大小 ∝ 成交套数 | ◆ = 年度中位 | 箭头显示同比涨跌幅"
            if lang == "cn"
            else f"Orange shading = quarters with <{low_n} sales | Bubble ∝ # sales | "
                 f"◆ = annual median | Arrows = YoY % change")
    ax.text(0.01, 0.99, note, transform=ax.transAxes, fontsize=7.5, va="top", color="#666666")
    ax.legend(loc="upper right" if dom_mode else "lower right", fontsize=9)
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches="tight")
    print(f"  Saved: {os.path.basename(filename)}")
    plt.close()


# ── 5-market comparison chart ─────────────────────────────────────────────────

def make_5way(field, filename, title, ylabel, yformatter, lang, dom_mode=False):
    set_font(lang)

    fig, ax = plt.subplots(figsize=(15, 8))
    fig.patch.set_facecolor("#F8F9FA")
    ax.set_facecolor("#F8F9FA")

    if dom_mode:
        ref_lbl = "卖方市场基准线（≤30天）" if lang == "cn" else "Seller's market threshold (≤30 days)"
        ax.axhline(30, color="#E74C3C", lw=1.2, ls=":", alpha=0.5, label=ref_lbl)

    all_medians, all_yrs, mkt_data = [], set(), {}

    for csvfile, name_en, name_cn, color in MARKETS:
        csvpath = os.path.join(DATA_DIR, csvfile)
        quarters, medians, counts, ann_years, ann_med = load_quarterly(csvpath, field)
        mkt_data[name_en] = (ann_years, ann_med)
        all_medians += medians
        all_yrs |= set(ann_years)

        city = name_cn if lang == "cn" else name_en
        ax.plot(quarters, medians, color=color, lw=2, zorder=3, label=city, alpha=0.88)
        ax.scatter(quarters, medians, s=[max(25, c * 3) for c in counts],
                   color=color, zorder=4, edgecolors="white", lw=1.2, alpha=0.85)
        ax.scatter([datetime(yr, 7, 1) for yr in ann_years],
                   [ann_med[yr] for yr in ann_years],
                   s=130, marker="D", color="white", edgecolors=color, lw=2, zorder=5)
        x_num = np.array([(q - quarters[0]).days for q in quarters])
        z = np.polyfit(x_num, medians, 2)
        p_fn = np.poly1d(z)
        x_sm = np.linspace(x_num[0], x_num[-1], 300)
        q_sm = [quarters[0] + timedelta(days=int(d)) for d in x_sm]
        ax.plot(q_sm, p_fn(x_sm), color=color, lw=1, ls="--", alpha=0.35, zorder=1)

    # YoY table (matplotlib table widget)
    sorted_yrs = sorted(all_yrs)
    names_en   = [m[1] for m in MARKETS]
    names_disp = [m[2] if lang == "cn" else m[1] for m in MARKETS]
    col_labels = (["年份" if lang == "cn" else "Year"] + names_disp)
    cell_data, prev = [], {n: None for n in names_en}
    for yr in sorted_yrs:
        row = [str(yr)]
        for name_en in names_en:
            _, ann_med = mkt_data[name_en]
            cur = ann_med.get(yr)
            row.append(f"{(cur - prev[name_en]) / prev[name_en] * 100:+.1f}%"
                       if (cur and prev[name_en]) else "—")
            if cur:
                prev[name_en] = cur
        cell_data.append(row)

    tbl = ax.table(cellText=cell_data, colLabels=col_labels, loc="upper left", cellLoc="center")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(7.5)
    tbl.scale(1, 1.3)
    for j in range(len(col_labels)):
        tbl[0, j].set_facecolor("#2C3E50")
        tbl[0, j].set_text_props(color="white", fontweight="bold")
    for i, row in enumerate(cell_data):
        for j, val in enumerate(row[1:], start=1):
            if "+" in val:
                tbl[i + 1, j].set_facecolor("#D5F5E3")
            elif val not in ("—", "") and "-" in val:
                tbl[i + 1, j].set_facecolor("#FADBD8")

    ax.set_ylim(0 if dom_mode else min(all_medians) * 0.88, max(all_medians) * 1.18)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"{x:.0f}" if dom_mode else yformatter(x)))
    ax.set_xlabel("季度" if lang == "cn" else "Quarter", fontsize=11, labelpad=8)
    ax.set_ylabel(ylabel, fontsize=11, labelpad=8)
    ax.set_title(title, fontsize=14, fontweight="bold", pad=14)
    ax.grid(axis="y", ls="--", alpha=0.3)
    ax.grid(axis="x", ls=":", alpha=0.15)
    ax.spines[["top", "right"]].set_visible(False)
    note = "◆ = 年度中位  虚线 = 趋势线  绿色=上涨  红色=下跌" if lang == "cn" \
           else "◆ = Annual median  Dashed = trend line  Green = up  Pink = down"
    ax.text(0.99, 0.01, note, transform=ax.transAxes, fontsize=7.5, va="bottom",
            ha="right", color="#666666")
    ax.legend(loc="upper right" if dom_mode else "lower right", fontsize=9.5, framealpha=0.9)
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches="tight")
    print(f"  Saved: {os.path.basename(filename)}")
    plt.close()


# ── Amesbury vs Newburyport comparison ───────────────────────────────────────

def make_comparison(field, filename, title, ylabel, yformatter, lang, dom_mode=False):
    set_font(lang)
    color_a, color_n = "#E67E22", "#2471A3"
    city_a = "阿姆斯伯里（MA）" if lang == "cn" else "Amesbury, MA"
    city_n = "纽伯里波特（MA）" if lang == "cn" else "Newburyport, MA"

    qa, ma, ca, ayr_a, amed_a = load_quarterly(os.path.join(DATA_DIR, "Amesbury.csv"), field)
    qn, mn, cn, ayr_n, amed_n = load_quarterly(os.path.join(DATA_DIR, "Newburyport.csv"), field)

    fig, ax = plt.subplots(figsize=(14, 7))
    fig.patch.set_facecolor("#F8F9FA")
    ax.set_facecolor("#F8F9FA")

    if dom_mode:
        ref_lbl = "卖方市场基准线（≤30天）" if lang == "cn" else "Seller's market threshold (≤30 days)"
        ax.axhline(30, color="#E74C3C", lw=1.2, ls=":", alpha=0.5, label=ref_lbl)

    for quarters, medians, color, city, ayr, amed, marker in [
        (qa, ma, color_a, city_a, ayr_a, amed_a, "D"),
        (qn, mn, color_n, city_n, ayr_n, amed_n, "s"),
    ]:
        qm_lbl = f"{'季度中位挂牌天数' if dom_mode else '季度中位价'} — {city}" if lang == "cn" \
                 else f"{'Quarterly Median DOM' if dom_mode else 'Quarterly Median'} — {city}"
        ax.plot(quarters, medians, color=color, lw=2.2, zorder=3, label=qm_lbl, alpha=0.9)
        ax.scatter(quarters, medians, s=[max(30, c * 5) for c in (ca if color == color_a else cn)],
                   color=color, zorder=4, edgecolors="white", lw=1.2, alpha=0.9)
        ax.scatter([datetime(yr, 7, 1) for yr in ayr], [amed[yr] for yr in ayr],
                   s=160, marker=marker, color="white", edgecolors=color, lw=2.2, zorder=5,
                   label=f"{'年度中位' if lang=='cn' else 'Annual Median'} — {city}")
        x_num = np.array([(q - quarters[0]).days for q in quarters])
        z = np.polyfit(x_num, medians, 2)
        p = np.poly1d(z)
        x_sm = np.linspace(x_num[0], x_num[-1], 300)
        q_sm = [quarters[0] + timedelta(days=int(d)) for d in x_sm]
        ax.plot(q_sm, p(x_sm), color=color, lw=1.5, ls="--", alpha=0.4, zorder=1)

    for quarters, medians, color in [(qa, ma, color_a), (qn, mn, color_n)]:
        offset = 9 if color == color_a else -14
        for q, m in zip(quarters, medians):
            v_s = (f"{m:.0f}d") if dom_mode else yformatter(m)
            ax.annotate(v_s, xy=(q, m), xytext=(0, offset), textcoords="offset points",
                        ha="center", fontsize=6.5, color=color,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.6))

    # YoY table
    all_yrs = sorted(set(ayr_a) | set(ayr_n))
    hdr_cities = ["阿姆斯伯里", "纽伯里波特"] if lang == "cn" else ["Amesbury", "Newburyport"]
    col_labels = ["年份" if lang == "cn" else "Year"] + hdr_cities
    cell_data, prev_a, prev_n = [], None, None
    for yr in all_yrs:
        a = amed_a.get(yr); n = amed_n.get(yr)
        a_s = f"{(a-prev_a)/prev_a*100:+.1f}%" if (a and prev_a) else "—"
        n_s = f"{(n-prev_n)/prev_n*100:+.1f}%" if (n and prev_n) else "—"
        cell_data.append([str(yr), a_s, n_s])
        if a: prev_a = a
        if n: prev_n = n

    tbl = ax.table(cellText=cell_data, colLabels=col_labels, loc="upper left", cellLoc="center")
    tbl.auto_set_font_size(False); tbl.set_fontsize(8); tbl.scale(1, 1.3)
    for j in range(3):
        tbl[0, j].set_facecolor("#2C3E50")
        tbl[0, j].set_text_props(color="white", fontweight="bold")
    for i, row in enumerate(cell_data):
        for j, val in enumerate(row[1:], start=1):
            if "+" in val: tbl[i+1, j].set_facecolor("#D5F5E3")
            elif val != "—" and "-" in val: tbl[i+1, j].set_facecolor("#FADBD8")

    all_m = list(ma) + list(mn)
    ax.set_ylim(0 if dom_mode else min(all_m) * 0.88, max(all_m) * 1.15)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"{x:.0f}" if dom_mode else yformatter(x)))
    ax.set_xlabel("季度" if lang == "cn" else "Quarter", fontsize=11, labelpad=8)
    ax.set_ylabel(ylabel, fontsize=11, labelpad=8)
    ax.set_title(title, fontsize=14, fontweight="bold", pad=14)
    ax.grid(axis="y", ls="--", alpha=0.3); ax.grid(axis="x", ls=":", alpha=0.15)
    ax.spines[["top", "right"]].set_visible(False)
    note = "◆ = 阿姆斯伯里年度中位  ■ = 纽伯里波特年度中位  虚线 = 趋势线" if lang == "cn" \
           else "◆ = Amesbury annual median  ■ = Newburyport annual median  Dashed = trend lines"
    ax.text(0.99, 0.01, note, transform=ax.transAxes, fontsize=7.5, va="bottom",
            ha="right", color="#666666")
    ax.legend(loc="lower right" if not dom_mode else "upper right", fontsize=8.5, framealpha=0.9)
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches="tight")
    print(f"  Saved: {os.path.basename(filename)}")
    plt.close()


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=== Generating Amesbury vs Newburyport comparison charts ===")
    for lang, sfx in [("en", ""), ("cn", "_CN")]:
        period = "2021年4月—2026年4月" if lang == "cn" else "Apr 2021–Apr 2026"
        for field, slug, ylabel, yf, dom in [
            ("SALE_PRICE",         "median_sale_price", "成交中位价（美元）" if lang=="cn" else "Median Sale Price",
             lambda x: f"${x/1000:.0f}K", False),
            ("SOLD_PRICE_PER_SQFT","price_per_sqft",    "每平方英尺成交中位价（美元）" if lang=="cn" else "Median Price per Sqft ($)",
             lambda x: f"${x:.0f}/sf", False),
            ("MARKET_TIME",        "DOM",               "挂牌天数中位值（天）" if lang=="cn" else "Median Days on Market",
             None, True),
        ]:
            title = (f"阿姆斯伯里 vs 纽伯里波特（MA）\n{'房屋成交中位价' if slug=='median_sale_price' else '每平方英尺成交中位价' if slug=='price_per_sqft' else '挂牌天数中位值'}对比（季度，{period}）"
                     if lang == "cn"
                     else f"Amesbury vs Newburyport, MA\n{'Median Sale Price' if slug=='median_sale_price' else 'Median Price per Sqft' if slug=='price_per_sqft' else 'Median Days on Market'} Comparison (Quarterly, {period})")
            out = os.path.join(DATA_DIR, f"Amesbury_vs_Newburyport_{slug}{sfx}.png")
            make_comparison(field, out, title, ylabel, yf, lang, dom_mode=dom)

    print("\n=== Generating 5-market comparison charts ===")
    for lang, sfx in [("en", ""), ("cn", "_CN")]:
        period = "2021年4月—2026年4月" if lang == "cn" else "Apr 2021–Apr 2026"
        for field, slug, ylabel, yf, dom in [
            ("SALE_PRICE",         "median_sale_price",
             "成交中位价（美元）" if lang=="cn" else "Median Sale Price",
             lambda x: f"${x/1000:.0f}K", False),
            ("SOLD_PRICE_PER_SQFT","price_per_sqft",
             "每平方英尺成交中位价（美元）" if lang=="cn" else "Median Price per Sqft ($)",
             lambda x: f"${x:.0f}/sf", False),
            ("MARKET_TIME",        "DOM",
             "挂牌天数中位值（天）" if lang=="cn" else "Median Days on Market",
             None, True),
        ]:
            title = (f"{'5大市场房屋成交中位价' if slug=='median_sale_price' else '5大市场每平方英尺成交中位价' if slug=='price_per_sqft' else '5大市场挂牌天数中位值'}对比（季度，{period}）"
                     if lang == "cn"
                     else f"5-Market {'Median Sale Price' if slug=='median_sale_price' else 'Median Price per Sqft' if slug=='price_per_sqft' else 'Median Days on Market'} Comparison (Quarterly, {period})")
            out = os.path.join(DATA_DIR, f"5market_{slug}{sfx}.png")
            make_5way(field, out, title, ylabel, yf, lang, dom_mode=dom)

    print("\nAll charts generated.")
