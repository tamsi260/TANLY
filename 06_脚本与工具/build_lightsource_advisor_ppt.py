# -*- coding: utf-8 -*-
"""Build 9-slide 16:9 advisor-review PPTX for the Elsevier dual-target paper:
Primary: Optics & Laser Technology (CAS Q2 / JCR Q1, 0-fee Subscription)
Backup:  Optics Communications (JCR Q2 / CAS Q3, 0-fee Subscription)
"""
import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

FIG_DIR = r"E:\比赛\挑战杯\02_文献与调研\光源论文_202701\配图_v2"
OUT_PPT = r"E:\比赛\挑战杯\02_文献与调研\光源论文_202701\02_小型化均匀打光论文_导师审图PPT_v2.pptx"

NAVY = RGBColor(0x1F, 0x38, 0x64)
DARK_TXT = RGBColor(0x1A, 0x20, 0x2C)
SLATE = RGBColor(0x4A, 0x55, 0x68)
LIGHT_BG = RGBColor(0xF7, 0xFA, 0xFC)
BORDER = RGBColor(0xCB, 0xD5, 0xE0)
GREEN_BG = RGBColor(0xE6, 0xFF, 0xFA)
GREEN_FG = RGBColor(0x0F, 0x76, 0x6E)
AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
AMBER_FG = RGBColor(0xB7, 0x79, 0x1F)
BLUE_BG = RGBColor(0xEB, 0xF8, 0xFF)
BLUE_FG = RGBColor(0x1E, 0x4E, 0x8C)
RED_FG = RGBColor(0xC5, 0x30, 0x30)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

CN_FONT = "微软雅黑"
EN_FONT = "Segoe UI"


def set_run(run, text, size=12, bold=False, color=DARK_TXT, font=CN_FONT):
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_rect(slide, x, y, w, h, fc=WHITE, ec=None, lw=0.75, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fc
    if ec is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = ec
        s.line.width = Pt(lw)
    if rounded:
        s.adjustments[0] = 0.15
    return s


def add_textbox(slide, x, y, w, h, text, size=12, bold=False, color=DARK_TXT,
                align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, font=CN_FONT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    set_run(r, text, size=size, bold=bold, color=color, font=font)
    return tb


def add_header(slide, fig_tag, title_cn, badge_txt, badge_fg=GREEN_FG, badge_bg=GREEN_BG):
    add_rect(slide, 0, 0, 13.333, 0.72, fc=NAVY)
    add_textbox(slide, 0.35, 0.12, 1.35, 0.48, fig_tag, size=13, bold=True, color=WHITE,
                valign=MSO_ANCHOR.MIDDLE, font=EN_FONT)
    add_textbox(slide, 1.55, 0.12, 8.6, 0.48, title_cn, size=16, bold=True, color=WHITE,
                valign=MSO_ANCHOR.MIDDLE)
    b = add_rect(slide, 10.25, 0.17, 2.75, 0.38, fc=badge_bg, ec=badge_fg, lw=1.0, rounded=True)
    tf = b.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(), badge_txt, size=9.5, bold=True, color=badge_fg)


def add_image_fit(slide, img_path, box_x, box_y, box_w, box_h):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(box_w / iw, box_h / ih)
    nw, nh = iw * ratio, ih * ratio
    px = box_x + (box_w - nw) / 2.0
    py = box_y + (box_h - nh) / 2.0
    slide.shapes.add_picture(img_path, Inches(px), Inches(py), width=Inches(nw), height=Inches(nh))


def add_footer_note(slide, note_title, note_body, page_num):
    add_rect(slide, 0.35, 6.46, 12.63, 0.80, fc=LIGHT_BG, ec=BORDER, lw=0.75)
    add_rect(slide, 0.35, 6.46, 0.08, 0.80, fc=NAVY)
    add_textbox(slide, 0.52, 6.50, 11.75, 0.24, note_title, size=9.5, bold=True, color=NAVY)
    add_textbox(slide, 0.52, 6.73, 11.75, 0.46, note_body, size=9.2, color=DARK_TXT)
    add_textbox(slide, 12.28, 6.73, 0.65, 0.32, f"{page_num} / 9", size=8.5, color=SLATE,
                align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE, font=EN_FONT)


def build_ppt():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # --- SLIDE 1: Cover & Dual-Target Elsevier Plan ---
    s1 = prs.slides.add_slide(blank)
    add_rect(s1, 0, 0, 13.333, 2.35, fc=NAVY)
    add_textbox(s1, 0.65, 0.42, 12.0, 0.36, "SCI 论文架构与核心配图审阅稿  ·  交导师检查版 (v2)",
                size=11, bold=True, color=RGBColor(0x90, 0xCD, 0xF4))
    add_textbox(s1, 0.65, 0.82, 12.0, 0.65, "一种小型化均匀打光方法", size=28, bold=True, color=WHITE)
    add_textbox(s1, 0.65, 1.48, 12.0, 0.55,
                "Compact Compound Uniform Illumination for Multi-Band Coaxial Microscopy:\nOptical Modeling, Design Evolution, and Quantitative Comparison with Köhler Illumination",
                size=12, color=RGBColor(0xE2, 0xE8, 0xF0), font=EN_FONT)

    # Journal target cards
    cards = [
        (0.65, 2.68, 3.92, 1.85, "首选主冲期刊（中科院 2 区 / JCR Q1）", "Optics & Laser Technology (OLT)",
         "Elsevier 混合 OA  ·  订阅模式 0 元\nIF ≈ 5.2  ·  一审 1.5–2.5 个月\n侧重：实用光学系统 + 硬件实装 + 实验对照", BLUE_FG, BLUE_BG),
        (4.71, 2.68, 3.92, 1.85, "导师推荐稳妥刊（JCR Q2 / 中科院 3 区）", "Optics Communications (OC)",
         "Elsevier 混合 OA  ·  订阅模式 0 元\nIF ≈ 2.7  ·  一审 1–2 个月\n侧重：光学设计机理 + 仿真与实验闭环", GREEN_FG, GREEN_BG),
        (8.77, 2.68, 3.92, 1.85, "避坑提示（不可投稿）", "Optik (ISSN 0030-4026)",
         "已于 2023 年被 Web of Science 移出 SCIE\n当前无官方 JCR 影响因子（仅剩 Scopus）\n建议排除；Applied Optics (10页免费) 可作保底", RED_FG, AMBER_BG),
    ]
    for cx, cy, cw, ch, tag, name, desc, fg, bg in cards:
        add_rect(s1, cx, cy, cw, ch, fc=bg, ec=fg, lw=1.1, rounded=True)
        add_textbox(s1, cx + 0.16, cy + 0.12, cw - 0.32, 0.28, tag, size=9.2, bold=True, color=fg)
        add_textbox(s1, cx + 0.16, cy + 0.44, cw - 0.32, 0.42, name, size=13.5, bold=True, color=DARK_TXT, font=EN_FONT)
        add_textbox(s1, cx + 0.16, cy + 0.90, cw - 0.32, 0.85, desc, size=9.3, color=SLATE)

    # 7-Figure Roadmap strip
    add_textbox(s1, 0.65, 4.78, 12.0, 0.32, "核心论文图组逻辑（图内全英文对标 Elsevier 规范，PPT 顶栏与批注为中文）",
                size=11.5, bold=True, color=NAVY)
    roadmap = [
        ("Fig. 1", "原理与方程\n科勒 vs 复合", GREEN_FG, GREEN_BG),
        ("Fig. 2", "结构演进\n双环痛点→V5.3", GREEN_FG, GREEN_BG),
        ("Fig. 3", "系统与仿真\nD8/D9 实据", GREEN_FG, GREEN_BG),
        ("Fig. 4", "消融与扫描\nR/L 帕累托*", AMBER_FG, AMBER_BG),
        ("Fig. 5", "样面与瞳面\nCH4 配对*", AMBER_FG, AMBER_BG),
        ("Fig. 6", "七波段一致性\n42 组实验*", AMBER_FG, AMBER_BG),
        ("Fig. 7", "尺寸与成像\n靶标对比*", BLUE_FG, BLUE_BG),
    ]
    for i, (ft, fd, fg, bg) in enumerate(roadmap):
        rx = 0.65 + i * 1.73
        add_rect(s1, rx, 5.18, 1.56, 1.05, fc=bg, ec=fg, lw=0.95, rounded=True)
        add_textbox(s1, rx + 0.08, 5.28, 1.40, 0.30, ft, size=11, bold=True, color=fg,
                    align=PP_ALIGN.CENTER, font=EN_FONT)
        add_textbox(s1, rx + 0.08, 5.60, 1.40, 0.52, fd, size=8.8, color=DARK_TXT, align=PP_ALIGN.CENTER)

    add_textbox(s1, 0.65, 6.45, 12.0, 0.45,
                "数据状态说明：绿色 = 已有真实模型 / 实拍 / Zemax 仿真数据；琥珀色（*）= 预期趋势示意与版式模板，待完成双路仿真与 42 组实测后原位替换。\n"
                "注：所有正式稿件均按 Elsevier 订阅模式（Subscription）撰写，版面费 0 元。",
                size=9.0, color=SLATE)
    add_textbox(s1, 12.0, 6.95, 0.7, 0.30, "1 / 9", size=8.5, color=SLATE, align=PP_ALIGN.RIGHT, font=EN_FONT)

    # --- SLIDES 2-8: Fig 1 - Fig 7 ---
    slides_meta = [
        ("FIG 1", "原理对比：传统科勒照明 vs. 小型化复合匀光", "真实矢量模型", GREEN_FG, GREEN_BG,
         "Fig1_Principle_Comparison.png",
         "导师审图关注点（Fig. 1｜对应 Section 2.1）",
         "① (a) 传统科勒两组共轭面（光源↔孔径光阑、视场光阑↔样面）与 (b) 本文复合匀光（180° 对置单环 LED + 扩散片 + PTFE 锥腔 + 6×50 mm 六角棒）是否准确表达？\n"
         "② 下方 (c)/(d) 概念曲线直观解释“离轴多波段切换质心漂移”痛点。"),
        ("FIG 2", "结构设计演进：双环直通光痛点诊断 → 单环紧凑模块", "100% 真实 CAD + 实拍", GREEN_FG, GREEN_BG,
         "Fig2_Architecture_Evolution.png",
         "导师审图关注点（Fig. 2｜对应 Section 2.2）",
         "① (a)(b) 集成 V5.3 真实 3D 爆炸图与纵剖图；(c)(d) 展示单环 14×3535 对置布局与 7 波段窄带通道（450–645 nm）。\n"
         "② (e) 为 12/20 真实芯片键合球拍摄（内环 CH5 33.6% / CH6 27.6% 过曝偏斜 vs. 对称外环 CH7 均匀锐利），(f) 给出真实蒙特卡洛到孔效率/直通光对比。"),
        ("FIG 3", "同轴配对实验平台与现有 V5.3 Zemax NSC 仿真结果", "100% 真实 Zemax 数据", GREEN_FG, GREEN_BG,
         "Fig3_System_Model_Zemax.png",
         "导师审图关注点（Fig. 3｜对应 Section 2.3 & 3.1）",
         "① (a)(b) 明确两路共享 1× 同轴镜筒、19.6× 物镜与 G3M662M 相机，严控 FOV、NA 与输入功率；\n"
         "② (c)(d)(e) 为真实 Zemax 探测器数据：喉口 D8（7×7 mm, 71.247 mW）经六角棒后在出口 D9（8×8 mm, 55.516 mW, 77.92%）转化为边界清晰的平顶六边形光斑。"),
        ("FIG 4", "关键器件消融对比与几何参数扫描（R / L 帕累托优化）", "预期趋势·待 Zemax 联仿", AMBER_FG, AMBER_BG,
         "Fig4_Ablation_ParamSweep_Template.png",
         "导师审图关注点（Fig. 4｜对应 Section 3.2 & 3.3）｜注：本页为预期趋势版式模板",
         "① 请审定 4 组消融对照（直耦 / 仅 PTFE 腔 / 仅六角棒 / 腔+棒串联）是否足以回应审稿人对“为何需要腔棒串联”的质疑？\n"
         "② (e) 灯环半径 R（7–16 mm）与 (f) 石英棒长 L（20–80 mm）双扫描用于确定小型化与均匀度/光效的最优折中点。"),
        ("FIG 5", "CH4 基准波段下科勒与复合匀光的仿真 / 实验 / 瞳面配对", "预期趋势·待双路实测", AMBER_FG, AMBER_BG,
         "Fig5_Sim_Exp_Comparison_Template.png",
         "导师审图关注点（Fig. 5｜对应 Section 4.1）｜注：本页为预期趋势版式模板",
         "① 3×3 矩阵分别呈现 (a) 样面 Zemax 仿真、(b) 均匀靶扣暗实拍与 (c) 物镜后焦面瞳面分布，同色标对比；\n"
         "② 专门加入瞳面 (c) 可防止审稿人质疑“样面均匀但照明瞳面偏心/截光”，增强 OLT/OC 实验说服力。"),
        ("FIG 6", "七波段跨通道空间一致性验证（2 光路 × 7 波段 × 3 次装调）", "预期趋势·待 42 组实验", AMBER_FG, AMBER_BG,
         "Fig6_MultiBand_Consistency_Template.png",
         "导师审图关注点（Fig. 6｜对应 Section 4.2）｜注：本页为预期趋势版式模板",
         "① (a) 直观展示 CH1–CH7 归一化分布（科勒随离轴位置漂移 vs. 复合保持稳定）；\n"
         "② (b)(c)(d) 逐波段报告空间 CV（含 3 次独立重装调原始散点）、有效样面功率 (mW) 与相对 CH4 的质心位移 Δr (µm)。"),
        ("FIG 7", "小型化包络、成本核算与显微分辨率靶标成像质量对比", "含真实实装图·待补靶标", BLUE_FG, BLUE_BG,
         "Fig7_Miniaturization_Imaging_Template.png",
         "导师审图关注点（Fig. 7｜对应 Section 4.3）｜(a) 为真实 V5.3 对接渲染，(b)–(d) 待实测回填",
         "① (a) 真实 V5.3 同轴对接校核（外包络 ≤Φ52 mm，0–40 mm 升降行程零干涉）；\n"
         "② (b)(c) 拟用 USAF 1951 / 星形靶比较中心与边缘迈克尔逊对比度，(d) 统一汇总外包络体积、轴长、成本与关键性能差值。"),
    ]
    for idx, (tag, title_cn, b_txt, b_fg, b_bg, fname, n_title, n_body) in enumerate(slides_meta, start=2):
        sl = prs.slides.add_slide(blank)
        add_header(sl, tag, title_cn, b_txt, badge_fg=b_fg, badge_bg=b_bg)
        add_image_fit(sl, os.path.join(FIG_DIR, fname), 0.35, 0.86, 12.63, 5.48)
        add_footer_note(sl, n_title, n_body, idx)

    # --- SLIDE 9: Advisor Sign-off & Next Steps ---
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "NEXT", "审图确认单：待补实验清单与需导师拍板的 3 个问题", "执行路线图", BLUE_FG, BLUE_BG)

    # Left: Readiness table-like box
    add_rect(s9, 0.45, 1.05, 6.15, 5.05, fc=WHITE, ec=BORDER, lw=1.0, rounded=True)
    add_rect(s9, 0.45, 1.05, 6.15, 0.48, fc=NAVY)
    add_textbox(s9, 0.65, 1.12, 5.75, 0.34, "一、当前数据就绪度与下一步实测排期", size=12, bold=True, color=WHITE)

    rows = [
        ("已就绪", "Fig. 1 原理对比与方程", "矢量图已成稿，可直接入稿", GREEN_FG),
        ("已就绪", "Fig. 2 结构演进与实拍诊断", "V5.3 CAD + 12/20 芯片实拍 + 效率柱状图", GREEN_FG),
        ("已就绪", "Fig. 3 现有 Zemax D8/D9", "喉口 71.247 mW / 出口 55.516 mW", GREEN_FG),
        ("待仿真", "Fig. 4 消融与 R/L 扫描", "补齐 Zemax 样面直耦/仅腔/仅棒/复合 4 组", AMBER_FG),
        ("待实测", "Fig. 5 CH4 样面与瞳面", "搭建同轴科勒支路，配对拍摄均匀靶+瞳面", AMBER_FG),
        ("待实测", "Fig. 6 七波段 42 组实验", "按 首轮对照实验记录.csv 完成 3 次独立装调", AMBER_FG),
        ("待实测", "Fig. 7 靶标成像与体积成本", "拍摄 USAF/星形靶，核算两套 BOM 与外包络", AMBER_FG),
    ]
    for i, (st, item, desc, col) in enumerate(rows):
        yy = 1.66 + i * 0.61
        add_rect(s9, 0.62, yy, 0.85, 0.40, fc=LIGHT_BG, ec=col, lw=0.8, rounded=True)
        add_textbox(s9, 0.62, yy, 0.85, 0.40, st, size=8.8, bold=True, color=col,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s9, 1.58, yy - 0.02, 2.25, 0.24, item, size=9.6, bold=True, color=DARK_TXT)
        add_textbox(s9, 1.58, yy + 0.22, 4.85, 0.24, desc, size=8.3, color=SLATE)

    # Right: 3 Decisions for Advisor
    add_rect(s9, 6.85, 1.05, 6.03, 5.05, fc=LIGHT_BG, ec=NAVY, lw=1.0, rounded=True)
    add_rect(s9, 6.85, 1.05, 6.03, 0.48, fc=RGBColor(0xC5, 0x30, 0x30))
    add_textbox(s9, 7.05, 1.12, 5.65, 0.34, "二、请导师拍板的 3 个关键问题", size=12, bold=True, color=WHITE)

    qs = [
        ("问题 1：目标期刊优先级",
         "• 主冲 Optics & Laser Technology（中科院 2 区 / JCR Q1，订阅 0 元），若退稿或需更快见刊再转投 Optics Communications（JCR Q2，订阅 0 元）？\n• 或直接首投 Optics Communications 稳妥推进？"),
        ("问题 2：科勒对照组镜组规格",
         "• 是否按“同源七波段 LED + 两枚平凸/消色差镜（集光+聚光）+ 双光阑”搭建标准同轴反射科勒支路？\n• 实验室是否有现成可用光阑与镜组焦距推荐？"),
        ("问题 3：硬件冻结版本（V5.3 vs. V5.4）",
         "• 论文主基线拟定为已完成 Zemax 仿真与 3D 渲染的 V5.3，同时在参数表中说明紧凑版 V5.4（R=12.5 mm、铝基面积 −11.8%）。\n• 后续实测样机以哪一版冻结？"),
    ]
    for i, (qt, qb) in enumerate(qs):
        yy = 1.72 + i * 1.38
        add_rect(s9, 7.08, yy, 5.56, 1.18, fc=WHITE, ec=BORDER, lw=0.8, rounded=True)
        add_textbox(s9, 7.25, yy + 0.08, 5.22, 0.30, qt, size=10.5, bold=True, color=NAVY)
        add_textbox(s9, 7.25, yy + 0.38, 5.22, 0.72, qb, size=9.0, color=DARK_TXT)

    add_footer_note(
        s9,
        "审图通过后的推进节奏",
        "审图确认 → 补跑 Zemax 样面联仿与消融扫描（Fig. 4–5a）→ 完成 42 组实验与靶标拍摄（Fig. 5b–7）→ 将实测图原位替换进本 PPT 与 LaTeX elsarticle 双栏稿件，按订阅模式（0 元）投稿。",
        9
    )

    prs.save(OUT_PPT)
    print(f"Saved PPTX: {OUT_PPT}")


if __name__ == "__main__":
    build_ppt()
