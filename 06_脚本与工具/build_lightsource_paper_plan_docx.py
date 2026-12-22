# -*- coding: utf-8 -*-
"""Build formal Word (.docx) blueprint for the Elsevier dual-target paper:
Primary: Optics & Laser Technology (CAS Q2 / JCR Q1, 0-fee Subscription)
Backup:  Optics Communications (JCR Q2 / CAS Q3, 0-fee Subscription)

Strictly follows <RULE[user_global]>:
- Standard A4, 20 mm margins, header + centered page-number footer
- 微软雅黑 (CN) + Segoe UI (EN/num) + Consolas (code/formulas)
- Clear H1-H4 hierarchy, academic black-and-white 3-line tables (no shading/vertical lines)
- Pure Unicode math symbols (µm, ×, ≤, ≥, ≈, Φ, °, Δ, η, σ, λ, −); ZERO raw LaTeX/Markdown
"""
import os
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG_DIR = r"E:\比赛\挑战杯\02_文献与调研\光源论文_202701\配图_v2"
OUT_DOCX = r"E:\比赛\挑战杯\02_文献与调研\光源论文_202701\03_Elsevier双刊论文框架与配图打磨方案_v2.docx"

BLACK = RGBColor(0x1A, 0x1A, 0x1A)
NAVY = RGBColor(0x1F, 0x38, 0x64)
DARK_GREY = RGBColor(0x44, 0x44, 0x44)
MID_GREY = RGBColor(0x66, 0x66, 0x66)
CN_FONT = "微软雅黑"
EN_FONT = "Segoe UI"


def set_run_font(run, cn=CN_FONT, en=EN_FONT, size=10.5, bold=False, italic=False, color=BLACK):
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:cs"), en)


def add_p_border_bottom(p, color="1F3864", sz="12", space="4"):
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single"); b.set(qn("w:sz"), sz); b.set(qn("w:space"), space); b.set(qn("w:color"), color)
    pBdr.append(b)
    pPr.append(pBdr)


def add_field(p, field_name, size=8.5, color=MID_GREY):
    for ftype, text in [("begin", None), (None, f" {field_name} "), ("separate", None), ("end", None)]:
        r = p.add_run()
        set_run_font(r, size=size, color=color)
        if ftype:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), ftype)
            r._r.append(el)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
            r._r.append(el)


def set_cell_border(cell, top=None, bottom=None, left=None, right=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge, spec in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        if spec is None:
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "none")
            tcBorders.append(el)
        else:
            val, sz, color = spec
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), val); el.set(qn("w:sz"), str(sz)); el.set(qn("w:space"), "0"); el.set(qn("w:color"), color)
            tcBorders.append(el)


def add_three_line_table(doc, headers, rows, col_widths_mm=None):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    # Header row
    for c_i, h_txt in enumerate(headers):
        cell = tbl.rows[0].cells[c_i]
        if col_widths_mm:
            cell.width = Mm(col_widths_mm[c_i])
        set_cell_border(cell, top=("single", 12, "1A1A1A"), bottom=("single", 6, "1A1A1A"))
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(3)
        r = p.add_run(h_txt)
        set_run_font(r, size=9.0, bold=True, color=BLACK)
    # Data rows
    for r_i, row_data in enumerate(rows):
        is_last = (r_i == len(rows) - 1)
        for c_i, txt in enumerate(row_data):
            cell = tbl.rows[r_i + 1].cells[c_i]
            if col_widths_mm:
                cell.width = Mm(col_widths_mm[c_i])
            set_cell_border(cell, bottom=("single", 12, "1A1A1A") if is_last else None)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2.5); p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.2
            r = p.add_run(txt)
            set_run_font(r, size=8.8, color=BLACK)
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(0); p_sp.paragraph_format.space_after = Pt(6)
    return tbl


def add_h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14); p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size=14, bold=True, color=NAVY)
    add_p_border_bottom(p, color="1F3864", sz="10", space="3")
    return p


def add_h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size=11.5, bold=True, color=BLACK)
    return p


def add_body(doc, text, space_after=4, indent=False, color=BLACK, size=9.8):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.35
    if indent:
        p.paragraph_format.first_line_indent = Mm(7)
    r = p.add_run(text)
    set_run_font(r, size=size, color=color)
    return p


def add_fig(doc, png_name, width_mm, caption):
    path = os.path.join(FIG_DIR, png_name)
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6); p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(path, width=Mm(width_mm))
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_cap.paragraph_format.space_before = Pt(1); p_cap.paragraph_format.space_after = Pt(8)
    p_cap.paragraph_format.line_spacing = 1.25
    r = p_cap.add_run(caption)
    set_run_font(r, size=8.5, italic=False, color=DARK_GREY)


def build_docx():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Mm(210); sec.page_height = Mm(297)
    sec.top_margin = Mm(20); sec.bottom_margin = Mm(20)
    sec.left_margin = Mm(20); sec.right_margin = Mm(20)
    sec.different_first_page_header_footer = True

    # Header & centered page-number footer
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run_font(hp.add_run("一种小型化均匀打光方法 · Elsevier 双刊论文框架与配图打磨方案 (v2)"), size=8.2, color=MID_GREY)
    add_p_border_bottom(hp, color="CBD5E0", sz="4", space="2")

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(fp.add_run("— "), size=8.5, color=MID_GREY)
    add_field(fp, "PAGE", size=8.5, color=MID_GREY)
    set_run_font(fp.add_run(" —"), size=8.5, color=MID_GREY)

    # Title block
    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.space_before = Pt(10); p_t.paragraph_format.space_after = Pt(4)
    set_run_font(p_t.add_run("一种小型化均匀打光方法"), size=20, bold=True, color=NAVY)

    p_st = doc.add_paragraph()
    p_st.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_st.paragraph_format.space_after = Pt(6)
    set_run_font(
        p_st.add_run("Compact Compound Uniform Illumination for Multi-Band Coaxial Microscopy:\nOptical Modeling, Design Evolution, and Quantitative Comparison with Köhler Illumination"),
        size=10.5, bold=False, color=DARK_GREY,
    )

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.paragraph_format.space_after = Pt(12)
    set_run_font(
        p_meta.add_run("主冲目标：Optics & Laser Technology（中科院 2 区 / JCR Q1）   |   导师推荐备选：Optics Communications（JCR Q2）\n版本：v2（2026-12-22）   |   发表模式：Elsevier Subscription（传统订阅，0 元版面费）"),
        size=9.0, color=MID_GREY,
    )

    # Section 1: Elsevier Dual-Journal Strategy
    add_h1(doc, "一、Elsevier 双刊投稿策略与期刊对标")
    add_body(
        doc,
        "结合导师建议与中科院/JCR 最新分区核查，本方案按 Elsevier 同一排版体系（elsarticle 双栏模板、双栏图宽 ≤190 mm、单栏图宽 ≤90 mm、300 DPI、强制 Highlights 与 Graphical Abstract）同时打磨两本目标刊。两本期刊均为混合 OA，投稿或录用时勾选 Subscription（传统订阅）即可 0 元免费发表。",
        indent=True,
    )
    add_three_line_table(
        doc,
        ["对比维度", "Optics & Laser Technology (主冲)", "Optics Communications (导师推荐)", "避坑说明：Optik"],
        [
            ["出版社与排版", "Elsevier · elsarticle", "Elsevier · elsarticle", "Elsevier（不建议投）"],
            ["SCIE 收录状态", "正常在册（安全）", "正常在册（安全）", "已于 2023 年移出 SCIE"],
            ["分区（中科院 / JCR）", "中科院 2 区 / JCR Q1", "中科院 3 区 / JCR Q2", "无官方 JCR 影响因子"],
            ["参考影响因子 (IF)", "≈ 5.2", "≈ 2.7", "—"],
            ["版面费（订阅模式）", "0 元（选 Subscription）", "0 元（选 Subscription）", "—"],
            ["一审 / 总周期", "1.5–2.5 个月 / 2.5–4 个月", "1–2 个月 / 2–3 个月", "—"],
            ["收稿与审稿偏好", "重实用光学系统、硬件集成、散热与实测对比", "重光学设计机理、仿真消融与实验闭环", "Applied Optics（10页内免费）可作保底"],
        ],
        col_widths_mm=[34, 48, 48, 40],
    )

    # Section 2: Manuscript Polishing Package
    add_h1(doc, "二、SCI 英文稿件打磨方案（Highlights / 摘要 / 大纲）")

    add_h2(doc, "2.1 Elsevier 必需 Highlights（严格 ≤85 字符/条，含空格）")
    highlights = [
        "Compact 180°-opposed LED, PTFE cone, and hex rod homogenizer replaces Köhler relay.",
        "Dual-ring inner leakage (27–34% saturation) is diagnosed and removed by single-ring.",
        "Real Zemax NSC yields 77.92% D8-to-D9 transfer with flat-top hexagonal profile.",
        "Paired 42-run design compares Köhler vs. compound across 7 bands, FOV, NA and cost.",
    ]
    for i, h in enumerate(highlights, 1):
        add_body(doc, f"• ({len(h)} chars)  {h}", space_after=2, size=9.2)

    add_h2(doc, "2.2 英文 Abstract 逐句骨架")
    add_body(
        doc,
        "[Background & Pain Point] Multi-band coaxial microscopy using discrete off-axis LEDs suffers from spatial irradiance drift and localized glare when switching across spectral channels; adjusting drive current alone cannot correct spatial non-uniformity. "
        "[Proposed Method] We present a compact compound illumination module integrating 14 single-ring 180°-opposed LEDs (450–645 nm), a diffuser, a PTFE diffuse conical cavity, and a 6×50 mm hexagonal quartz light pipe. "
        "[Design Evolution] Starting from dual-ring experimental failures (CH5/CH6 saturation of 33.6%/27.6% caused by inner-ring direct leakage), the single-ring architecture suppresses direct rays and transforms the circular throat spot (D8, 71.247 mW) into a flat-top hexagonal exit (D9, 55.516 mW, 77.92% ratio). "
        "[Head-to-Head Evaluation] Using a shared 1× coaxial tube, 19.6× NA 0.44 objective, and monochrome CMOS camera under matched FOV, illumination NA, and input power, we compare the proposed module against a traditional Köhler arm via non-sequential ray tracing, ablation sweeps, 42-run multi-band experiments, footprint/cost accounting, and resolution-target contrast. "
        "[Quantitative Results — TBD after experiments] Insert measured CV reduction (pp), centroid shift Δr (µm), volume/axial-length reduction (%), and edge Michelson contrast gain.",
        indent=True, size=9.2,
    )

    add_h2(doc, "2.3 完整六章论文结构与写作逻辑")
    add_three_line_table(
        doc,
        ["章节", "核心论述要点（面向 OLT / OC 双刊）", "对应图/表", "建议篇幅"],
        [
            ["1. Introduction", "① 多波段同轴显微应用背景；② 离轴 LED 切换导致空间漂移痛点；③ 传统科勒双共轭光路在紧凑设备中的轴长与装调瓶颈；④ 评述现有积分腔/单匀光棒文献；⑤ 本文 3 项核心贡献", "引用 Fig. 1", "~900 words"],
            ["2. Principle & Evolution", "2.1 科勒双共轭 vs. 复合空角混叠方程；2.2 旧双环直通光实拍诊断 → V5.3/V5.4 单环 14×3535 结构与 7 波段光谱；2.3 Zemax NSC 建模与指标（CV, Δr, η_eff）", "Fig. 1, Fig. 2,\nFig. 3(a–b), Table 1", "~1,300 words"],
            ["3. Simulation & Ablation", "3.1 D8→D9 内部光场演化与收敛检验；3.2 四组消融（直耦 / 仅腔 / 仅棒 / 腔+棒）；3.3 灯环半径 R 与棒长 L 帕累托扫描", "Fig. 3(c–e),\nFig. 4(a–f)", "~1,100 words"],
            ["4. Experimental Validation", "4.1 CH4 样面仿真、均匀靶扣暗实拍与后焦面瞳面分布；4.2 7 波段 42 组配对实验（CV、有效功率、Δr）；4.3 体积成本与 USAF/星形靶中心/边缘对比度", "Fig. 5, Fig. 6,\nFig. 7, Table 2", "~1,400 words"],
            ["5. Discussion", "均匀性–光效–照明 NA 三角权衡；装调容差对比（科勒共轭灵敏度 vs. 机械自定位鲁棒性）；高 NA 大视场下的效率边界与宽谱 LED 避坑建议", "—", "~600 words"],
            ["6. Conclusion", "总结定量收益与多波段小型化显微推广价值（严格限定至实际测试配置与波段）", "—", "~250 words"],
        ],
        col_widths_mm=[34, 78, 34, 24],
    )

    add_h2(doc, "2.4 核心物理方程与评价指标（Unicode 规范）")
    add_three_line_table(
        doc,
        ["指标名称", "公式表达", "物理意义与统计约定"],
        [
            ["空间变异系数 CV", "CV = 100% × (σ / μ)", "在预先固定的有效视场 Ω 内对扣暗平均图计算，越小越均匀"],
            ["跨波段质心偏移 Δr", "Δr_k = || r̄_k − r̄_CH4 ||", "表征第 k 通道光斑能量重心相对基准通道 CH4 的位移（µm）"],
            ["有效耦合效率 η_eff", "η_eff = P_eff / P_in", "指定视场与接收角内的辐射功率与输入功率之比"],
            ["迈克尔逊对比度 C", "C = (I_max − I_min) / (I_max + I_min)", "在标准靶中心与边缘相同空间频率条纹处计算"],
        ],
        col_widths_mm=[38, 62, 70],
    )

    # Section 3: 7 Figures & Captions
    add_h1(doc, "三、七幅核心主图与英文 Figure Caption 初稿")
    add_body(
        doc,
        "说明：Fig. 1–3 为真实模型、真实 V5.3 CAD、12/20 芯片实拍与现有 Zemax NSC 数据成图；Fig. 4–7 涉及待补样面仿真与 42 组配对实验，当前为带有醒目 EXPECTED TREND / PENDING 标识的版式模板，用于交导师先行审定图组结构。",
        size=9.2, color=DARK_GREY,
    )

    figs = [
        ("Fig1_Principle_Comparison.png", 162,
         "Fig. 1. Schematic principle comparison between (a) traditional dual-conjugate Köhler illumination and (b) the proposed compact compound homogenizer (180°-opposed LED ring, diffuser, PTFE diffuse conical cavity, and 6×50 mm hexagonal quartz rod). Conceptual multi-band intensity distributions illustrate (c) off-axis centroid drift under discrete LED switching and (d) flat-top overlapped profiles after spatial-angular mixing. [Status: Real vector model]"),
        ("Fig2_Architecture_Evolution.png", 162,
         "Fig. 2. Hardware architecture and design evolution. (a) Real V5.3 exploded CAD assembly and (b) longitudinal cross-section (Y ≥ 0). (c) Single-ring 14×3535 LED layout with 180°-opposed channel pairs and (d) seven narrow-band spectral channels (450–645 nm). (e) Real wire-bond micrographs captured on Dec 20 diagnosing inner-ring direct leakage (CH5: 33.6% saturated; CH6: 27.6% saturated) versus symmetric outer-ring CH7. (f) Verified Monte Carlo coupling efficiency and direct-through-light ratio across layout iterations. [Status: 100% Real CAD + Micrographs + Data]"),
        ("Fig3_System_Model_Zemax.png", 162,
         "Fig. 3. (a) Paired coaxial reflection experimental and Zemax NSC simulation architecture sharing a 1× coaxial tube (50:50 BS), 19.6× NA 0.44 objective, and monochrome CMOS camera. (b) Radiometric evaluation chain and quantitative metrics. Real V5.3 Zemax NSC irradiance maps at (c) PTFE cone throat D8 (7×7 mm, 71.247 mW, peak 0.353 W/cm²) and (d) hexagonal quartz rod exit D9 (8×8 mm, 55.516 mW, peak 0.259 W/cm², D9/D8 = 77.92%). (e) Extracted real Zemax X-axis center profiles comparing D8 and D9. [Status: 100% Real Zemax NSC Data]"),
        ("Fig4_Ablation_ParamSweep_Template.png", 162,
         "Fig. 4. [EXPECTED TREND — PENDING ZEMAX SAMPLE-PLANE RUN] Sample-plane ablation study comparing (a) direct coupling, (b) PTFE cavity only, (c) hexagonal quartz rod only, and (d) compound cavity-plus-rod homogenizer under identical diffuser and FOV settings. Parametric sweeps of (e) LED ring radius R (7–16 mm) and (f) hexagonal rod length L (20–80 mm) reveal the compactness–uniformity–throughput Pareto frontier."),
        ("Fig5_Sim_Exp_Comparison_Template.png", 162,
         "Fig. 5. [EXPECTED TREND — PENDING PAIRED SIM & EXP] Paired head-to-head comparison at CH4 (520–525 nm) between traditional Köhler illumination and the proposed compound homogenizer: (a) sample-plane Zemax irradiance simulation, (b) dark-subtracted uniform-target experimental image, and (c) objective back-focal-plane pupil distribution, each accompanied by center 1D cross-section overlays."),
        ("Fig6_MultiBand_Consistency_Template.png", 162,
         "Fig. 6. [EXPECTED TREND — PENDING 42-RUN EXPERIMENT] Seven-band spatial consistency across CH1–CH7 (450–645 nm). (a) Normalized irradiance map strips comparing Köhler and compound arms. Paired results across n = 3 independent realignments for (b) spatial CV (%), (c) effective sample-plane power (mW), and (d) inter-band centroid shift Δr relative to CH4 (µm)."),
        ("Fig7_Miniaturization_Imaging_Template.png", 162,
         "Fig. 7. [HYBRID: REAL V5.3 FITMENT + PENDING TARGET EXP] (a) Real V5.3 coaxial-tube fitment render (envelope ≤Φ52 mm, 0.000 mm³ interference over 0–40 mm lift travel). (b) Resolution-target (USAF 1951 / Siemens star) center and edge zoomed-crop slots. (c) Center versus edge Michelson contrast comparison and (d) quantitative summary table of envelope volume, axial length, BOM cost, and imaging metrics."),
    ]
    for fn, w_mm, cap in figs:
        add_fig(doc, fn, w_mm, cap)

    # Section 4: Experimental Execution & Anti-Rejection Checklist
    add_h1(doc, "四、Zemax 联仿与 42 组实验防拒稿核对清单")
    add_three_line_table(
        doc,
        ["核对类别", "必须执行的操作规范（审稿人高频质疑点）", "对应产出文件"],
        [
            ["公平边界控制", "两路共享同一 1× 同轴镜筒、19.6× 物镜与 G3M662M 相机；严格匹配 FOV、照明 NA 与输入功率", "Fig. 3(a), Fig. 5"],
            ["相机采集设置", "关闭自动曝光与自动增益；先测线性区间避免饱和；每组 ≥5 帧 12-bit RAW + 匹配暗帧", "首轮对照实验记录.csv"],
            ["独立重复定义", "必须拆装/重调后采集才算独立重复（n = 3）；连续拍帧仅用于降噪", "Fig. 6(b–d)"],
            ["瞳面防漏检", "除了样面均匀靶，务必补拍物镜后焦面瞳面分布，排查“样面匀但瞳面偏心”", "Fig. 5(c)"],
            ["体积与成本口径", "按光源至共用光路入口计入支架、散热片与中继镜组外包络；BOM 用同一报价日期", "Fig. 7(d), Table 2"],
            ["投稿模式确认", "Elsevier 系统录用后勾选 Subscription（传统订阅，0 元），切勿误选 OA", "OLT / OC 投稿系统"],
        ],
        col_widths_mm=[34, 96, 40],
    )

    doc.save(OUT_DOCX)
    print(f"Saved DOCX: {OUT_DOCX}")


if __name__ == "__main__":
    build_docx()
