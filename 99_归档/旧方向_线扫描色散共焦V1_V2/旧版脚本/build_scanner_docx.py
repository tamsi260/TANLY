# -*- coding: utf-8 -*-
"""生成《基于光谱信息复用的三维扫描建模相机 技术方案 V1.0》(docx).

与上一版《初步方案》的区别：本方案以重庆大学 2026 届本科毕业论文
《基于光谱复用快照式结构光成像仿真设计》为参照对象，明确放弃该文的
两类定制器件（10 nm 间隔窄带光源、TiO2/SiO2 多层膜双峰滤光片），
改用商品 DLP 三色投影 + 彩色相机 Bayer 阵列 + 计算解混，
并补齐原文未涉及的解包裹、深度标定与多视角建模。
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"E:\挑战杯\光谱复用三维扫描建模相机_技术方案_V1.0.docx"

BODY_CN = "宋体"
HEAD_CN = "黑体"
EN_FONT = "Times New Roman"
BLACK = RGBColor(0, 0, 0)
GREY = RGBColor(0x59, 0x59, 0x59)


# --------------------------------------------------------------------------
# 基础工具
# --------------------------------------------------------------------------
def set_run(run, size=10.5, bold=False, cn=BODY_CN, en=EN_FONT, color=None,
            italic=False, sub=False, sup=False):
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if sub:
        run.font.subscript = True
    if sup:
        run.font.superscript = True
    run.font.name = en
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)
    if color is not None:
        run.font.color.rgb = color


def style_font(style, size, cn=HEAD_CN, en=EN_FONT, bold=True, color=BLACK):
    style.font.name = en
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = color
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)


def para(doc, text="", size=10.5, bold=False, cn=BODY_CN, align=None,
         indent=True, before=0, after=6, line=1.5, color=None, italic=False):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if text:
        r = p.add_run(text)
        set_run(r, size=size, bold=bold, cn=cn, color=color, italic=italic)
    return p


def bullet(doc, text, size=10.5, mark="·  "):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Pt(size * 2)
    pf.first_line_indent = Pt(-size * 1.0)
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.5
    r = p.add_run(mark + text)
    set_run(r, size=size)
    return p


def heading(doc, text, level):
    h = doc.add_heading(level=level)
    r = h.add_run(text)
    size = {0: 22, 1: 15, 2: 12.5, 3: 11}[level]
    set_run(r, size=size, bold=True, cn=HEAD_CN, color=BLACK)
    pf = h.paragraph_format
    pf.space_before = Pt({0: 0, 1: 16, 2: 10, 3: 8}[level])
    pf.space_after = Pt({0: 6, 1: 8, 2: 5, 3: 4}[level])
    pf.line_spacing = 1.4
    return h


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def table(doc, caption, headers, rows, widths, fsize=9, center_cols=()):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(caption)
        set_run(r, size=9, bold=True, cn=HEAD_CN)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.width = Cm(widths[i])
        p0 = c.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_before = Pt(2)
        p0.paragraph_format.space_after = Pt(2)
        p0.paragraph_format.line_spacing = 1.15
        r = p0.add_run(h)
        set_run(r, size=fsize, bold=True, cn=HEAD_CN)
        shade(c, "DCE6F1")

    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].width = Cm(widths[i])
            p0 = cells[i].paragraphs[0]
            p0.alignment = (WD_ALIGN_PARAGRAPH.CENTER if i in center_cols
                            else WD_ALIGN_PARAGRAPH.LEFT)
            p0.paragraph_format.space_before = Pt(2)
            p0.paragraph_format.space_after = Pt(2)
            p0.paragraph_format.line_spacing = 1.15
            r = p0.add_run(str(val))
            set_run(r, size=fsize)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 0.6
    return t


def fml(doc, segs, num):
    """segs: list of (text, kind) with kind in {'', 'sub', 'sup'}."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(5)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.3
    for text, kind in segs:
        r = p.add_run(text)
        set_run(r, size=10.5, italic=True,
                sub=(kind == "sub"), sup=(kind == "sup"))
    r2 = p.add_run("      （" + num + "）")
    set_run(r2, size=10)
    return p


def formula(doc, text, num):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(5)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.3
    r = p.add_run(text)
    set_run(r, size=10.5, italic=True)
    r2 = p.add_run("      （" + num + "）")
    set_run(r2, size=10)
    return p


def flow_box(doc, text, caption=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.5
    pf.left_indent = Cm(0.3)
    pf.right_indent = Cm(0.3)
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "6")
        e.set(qn("w:space"), "5")
        e.set(qn("w:color"), "909090")
        pbdr.append(e)
    pPr.insert(0, pbdr)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F5F5F5")
    pPr.insert(1, shd)
    r = p.add_run(text)
    set_run(r, size=9.5)
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(2)
        cp.paragraph_format.space_after = Pt(8)
        cr = cp.add_run(caption)
        set_run(cr, size=9, cn=HEAD_CN)


def add_page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    set_run(r, size=9)
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "1"
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    for node in (f1, it, f2, t, f3):
        r._r.append(node)


def add_header_text(section, text):
    p = section.header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run(text)
    set_run(r, size=8.5, color=GREY)


# --------------------------------------------------------------------------
# 文档骨架
# --------------------------------------------------------------------------
doc = Document()

style_font(doc.styles["Normal"], 10.5, cn=BODY_CN, en=EN_FONT, bold=False)
for lvl in (1, 2, 3):
    style_font(doc.styles["Heading %d" % lvl], {1: 15, 2: 12.5, 3: 11}[lvl])

sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.2)
sec.right_margin = Cm(2.2)
sec.top_margin = Cm(2.4)
sec.bottom_margin = Cm(2.2)
sec.different_first_page_header_footer = True
add_page_number_footer(sec)
add_header_text(sec, "光谱复用三维扫描建模相机 · 技术方案 V1.0")

# ---------------- 封面 ----------------
for _ in range(2):
    doc.add_paragraph()

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("挑战杯参赛作品 · 技术方案")
set_run(r, size=13, cn=HEAD_CN, color=GREY)

doc.add_paragraph()

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(10)
r = p.add_run("基于光谱信息复用的\n三维扫描建模相机")
set_run(r, size=26, bold=True, cn=HEAD_CN)

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(14)
r = p.add_run("不依赖定制窄带光源与多层膜滤光片的商品化实现路径")
set_run(r, size=12, cn=HEAD_CN, color=GREY)

doc.add_paragraph()
doc.add_paragraph()

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("—— 参照：重庆大学 2026 届本科毕业论文 ——")
set_run(r, size=9.5, color=GREY)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("《基于光谱复用快照式结构光成像仿真设计》")
set_run(r, size=9.5, color=GREY)

for _ in range(6):
    doc.add_paragraph()

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("版　本：V1.0　　　　　日期：2026 年 11 月")
set_run(r, size=10.5)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("预　算：约 5 950 元（核心 5 050 元）")
set_run(r, size=10.5)

doc.add_page_break()

# ---------------- 项目简介 ----------------
heading(doc, "项目简介", 1)

para(doc, "传统条纹投影三维测量要在时间轴上依次投出 6~12 帧不同相位的条纹，"
          "物体一动，各帧就对不上，这是它在动态场景下最根本的短板。把这几帧相移"
          "搬到不同的光谱通道上、让相机一次曝光全部收下，就是光谱复用快照式结构光。"
          "本项目据此做一台能直接输出带纹理网格模型的扫描相机。")

para(doc, "与作为参照的本科毕业论文相比，本方案在架构上做了两处根本性的减法："
          "一是不要那套 4 个波长间隔仅 10 nm 的定制窄带光源，二是不要那套 11 层 / "
          "31 层的 TiO₂/SiO₂ 多层膜双峰滤光片。前者的波长间隔超出了商品 LED 的"
          "物理可能，后者需要膜系设计加镀膜打样，单片周期以周计、成本以千元计，"
          "对一个学生团队而言是非技术性的门槛。")

para(doc, "去掉这两样之后，方案仍然成立，因为被保留下来的真正内核只有一句话："
          "相移可以放在光谱维并行，而通道数只要等于未知数个数就能解出相位。"
          "三通道给出三个方程，解三个未知量（直流 A、交流幅值 B、相位 Φ），恰好定解——"
          "原文用四步只是沿用了标准 N 步公式，并非必要。")

para(doc, "由此，本方案把原文中的“器件制造问题”转换成了“计算问题”：用商品 DLP 投影仪的"
          "RGB 三色 LED 替代定制光源，用相机自带的 Bayer 滤色阵列替代多层膜滤光片，"
          "通道之间的串扰不再靠膜系通带的陡峭度去压，而是靠 3×3 解混矩阵加局部直流"
          "归一化在算法里补偿。同时补齐原文完全没有涉及的三块内容：绝对相位解包裹、"
          "相位—深度标定、多视角配准与网格重建。")

flow_box(doc, "论文链：定制四波长光源 → 多层膜双峰滤光 → 4f 空间滤波 → 物体 → 光谱相机 → 解码\n"
              "本方案：DLP 三色投影（光源 + 图案 + 正弦化三合一） → 物体 → 彩色相机（含解复用） → 计算解码\n"
              "器件链条由五段压缩为三段，两处定制件归零。",
         "图 0　器件链条对比")

# ---------------- 第一章 ----------------
heading(doc, "一、设计取舍：为什么必须去掉光源和滤光片", 1)

heading(doc, "1.1　原文方案的三个硬约束", 2)

para(doc, "通读原文可以发现，它的技术路线是被器件指标“锁死”的，而这三处锁定恰好都"
          "落在学生团队最难解决的位置上。")

bullet(doc, "波长间隔 10 nm。原文取 560 / 570 / 580 / 590 nm 四个波长，"
            "两两相隔 10 nm。这个间隔的用意很清楚：让四个波长的 4f 频谱位置足够接近，"
            "可以共用同一个滤波孔径；让各通道的反射率差异足够小，串扰可控。"
            "但商品 LED 的半高宽普遍在 20~35 nm，三色中心相隔 55~160 nm，"
            "根本压不到 10 nm 的间隔上。要做到 10 nm，只能上激光器或窄带滤光片，"
            "成本、体积、合束装调都会失控。")

bullet(doc, "多层膜双峰滤光。原文用 TiO₂/SiO₂ 交替堆叠，单波长通道 11 层、"
            "双波长通道 31 层，第 11 层与第 21 层是决定双峰位置与峰间距的关键谐振层，"
            "关键层厚度在 190~215 nm 之间单调递增。这套膜系必须用 FDTD 逐层优化，"
            "再交镀膜厂打样，膜厚误差会直接导致通带重叠，进而使四步相移方程失去独立性。")

bullet(doc, "物面尺度 540 µm。原文的 4f 系统把物面横向均分成 8 个通道、每通道 67.5 µm，"
            "这实际上是一个显微量级的 4f 中继光路，而不是一台工作距 300~500 mm 的相机。"
            "把它的参数直接放大到整机尺度，4f 系统的长度会变成几十厘米，"
            "两片透镜的色差与装调误差也会同步放大。")

heading(doc, "1.2　去掉之后还剩下什么", 2)

para(doc, "原文最值钱的东西不是那套膜系，也不是那四个波长，而是它对“快照式”的重述："
          "多步相移的本质要求不是时间上依次采集，而是数学上同时获得足够数量的独立相移方程。"
          "这句话一旦成立，具体用什么波长、用什么器件去分离，就都只是实现手段。")

para(doc, "沿着这个思路往下推一步：三个通道给三个观测值，未知量是直流项 A、交流幅值 B、"
          "待求相位 Φ，正好三个。所以三个光谱通道足以解出包裹相位，第四个通道是冗余。"
          "原文之所以用四步，是因为它沿用了标准 N 步相移公式，而那套公式的推导前提是"
          "各步相移量已知且等间隔，并不要求 N=4。")

para(doc, "这一条判断直接决定了本方案的通道数：三通道，三步相移，相移量 0、2π/3、4π/3。"
          "少一个通道，意味着少一个波长、少一层膜、少一组串扰系数，"
          "对工程实现是净收益；代价是没有冗余方程，无法像四步那样用 I₁+I₃ 与 I₂+I₄ "
          "的对称性去抵消部分误差，只能靠调制度做质量图。")

heading(doc, "1.3　与原文方案的逐项对比", 2)

table(doc, "表 1　本方案与参考文献方案的逐项对比",
      ["维度", "原文方案", "本方案", "带来的变化"],
      [
          ["波长数 / 间隔", "4 个，间隔 10 nm", "3 个（DLP RGB LED），间隔 55~160 nm",
           "谱分离难度降一个量级；色差与反射率差异变大"],
          ["光源", "定制窄带四路 + 合束", "商品 DLP3010 内置 RGB LED",
           "成本降至约 1/10，无需准直合束"],
          ["解复用器件", "TiO₂/SiO₂ 多层膜双峰滤光片", "相机 Bayer 滤色阵列",
           "零额外器件；串扰由“设计可控”变为“必须计算补偿”"],
          ["正弦化", "4f 系统 + 1:3 矩形波，R²=0.9988", "DLP 直投 8-bit 正弦 + gamma LUT",
           "省两片透镜与掩膜，光通量提升数倍"],
          ["相移步数", "4 步", "3 步", "方程恰定，无冗余，需另设质量判据"],
          ["解包裹", "未涉及", "双频外差 / 三载频傅里叶变换", "由“相对形貌”升级为“绝对深度”"],
          ["深度标定", "未涉及", "相位—深度多项式 + 逐像素系数", "输出带真实尺度的点云"],
          ["验证方式", "纯仿真", "实物样机 + 量化指标", "原文自认的两点不足之一"],
          ["工作距", "显微级（物面 540 µm）", "300~500 mm", "定位为可搬动的测量相机"],
      ],
      widths=[2.6, 5.0, 5.0, 4.0], center_cols=())

heading(doc, "1.4　本方案的三条主线", 2)

bullet(doc, "器件降级：把定制窄带光源换成商品 DLP 的 RGB LED，把多层膜滤光片换成相机自带"
            "的 Bayer 阵列，把 4f 正弦化换成 DLP 直接投正弦。三处替换使整机在 6 000 元"
            "以内可以落地。")
bullet(doc, "计算补偿：用 3×3 解混矩阵描述通道串扰，用局部直流归一化剥离物体反射率，"
            "把器件做不到的事情交给算法。这是本方案区别于“简单用彩色投影”的核心。")
bullet(doc, "后端补齐：解包裹、深度标定、多视角配准、网格与纹理，这四块原文均未涉及，"
            "却是一台“相机”与一份“仿真”的分界线。")

# ---------------- 第二章 ----------------
heading(doc, "二、系统总体架构", 1)

heading(doc, "2.1　组成", 2)

para(doc, "整机由五个单元构成：投影单元（DLP3010 光机与驱动板）、成像单元（工业彩色"
          "全局快门相机与定焦镜头）、同步单元（相机 IO 触发 DLP 的帧同步信号）、"
          "计算单元（主机，负责解混、相移、解包裹、标定与建模）、机械单元"
          "（铝型材底板、基线调节支架、电动转台）。")

heading(doc, "2.2　信号流", 2)

flow_box(doc, "条纹图案生成 → DLP 三色子场投影 → 物体表面调制 → 彩色相机单帧采集 → "
              "Bayer 分离三通道 → 3×3 解混 → 局部直流归一化 → 三步相移 → 包裹相位 → "
              "外差解包裹 → 相位—深度映射 → 点云 → 多视角配准 → 网格 + 纹理",
         "图 1　信号流")

para(doc, "前六级（到“包裹相位”）在单个相机帧内完成，这是“快照”二字所指的范围；"
          "从“外差解包裹”往后是后端计算，与采集速度无关，可以离线也可以实时。"
          "把这两段分清楚，是为了在答辩时能准确回答“到底快在哪里”。")

heading(doc, "2.3　两种工作模式", 2)

para(doc, "三通道只能承载一种信息组合，要么是“同一频率的三个相移”，要么是“三个不同频率"
          "各一个相位”。前者给相对相位但精度高，后者给绝对相位但分辨率低。本方案"
          "两种都实现，按场景切换。")

table(doc, "表 2　两种工作模式的对比",
      ["项目", "模式 S（单帧快照）", "模式 D（双帧高精度）"],
      [
          ["通道承载", "R/G/B 各载一个不同载频", "R/G/B 载同一频率的三个相移"],
          ["帧数", "1 帧", "2 帧（两个频率各一帧）"],
          ["帧率", "30 fps（33 ms）", "15 fps（67 ms）"],
          ["绝对相位来源", "三载频傅里叶变换 + 外差", "双频外差"],
          ["横向分辨率", "下降约 3~5 倍（载频占带宽）", "接近相机分辨率"],
          ["深度分辨率（目标）", "0.3 mm", "0.1 mm"],
          ["适用场景", "动态物体、快速预览、运动捕捉", "静态物体、精细建模、精度验证"],
          ["主要失效模式", "台阶 > p/2 处相位跳变", "运动速度 > 0.2 m/s 时帧间失配"],
      ],
      widths=[3.4, 6.6, 6.6], center_cols=())

heading(doc, "2.4　与原文架构的对应关系", 2)

para(doc, "原文的五段式（光源与编码 → 多层膜滤光 → 4f 滤波 → 物体 → 光谱相机）在本方案中"
          "被压缩成三段：DLP 把“光源、图案生成、正弦化”三件事一次做完；物体之后，"
          "彩色相机的 Bayer 阵列承担了原文中“多层膜滤光 + 光谱相机”两级的职责；"
          "原本由 4f 硬件完成的谐波抑制，改由 DLP 直接投正弦从源头上避免。")

para(doc, "这个对应关系很重要：它不是把原文的每一级都替换成一个更便宜的件，而是把原文"
          "依靠硬件串联实现的三件事，合并成两件由软件承担的事。代价是精度上限下降，"
          "收益是可实现性上升一个数量级。")

# ---------------- 第三章 ----------------
heading(doc, "三、光学与硬件设计", 1)

heading(doc, "3.1　投影单元", 2)

para(doc, "选用 DLP3010 光机（0.3 英寸 DMD，1280×720，微镜尺寸 5.4 µm，±12° 翻转），"
          "配 RGB 三色 LED。三色 LED 的典型中心波长分别为 R 620 nm、G 525 nm、B 465 nm，"
          "半高宽 20~35 nm。这三个数就是本方案的“三个光谱通道”，它们由器件决定，"
          "不需要任何选型自由度——这正是去掉定制光源的直接结果。")

para(doc, "关键在于 DLP3010 EVM 的 pattern 序列模式支持在一个显示帧内装载最多三个图案，"
          "分别对应 R、G、B 三个 LED 子场。60 Hz 帧率下每帧 16.67 ms，三个子场各占 5.56 ms；"
          "扣除 DMD 图案装载（约 200 µs）与 LED 电流建立（约 100 µs），"
          "每个子场的有效曝光可设 4.0~4.5 ms。")

para(doc, "需要在这里明确一个容易含糊的事实：三个子场仍然是分时点亮的，子场之间有约"
          "5.5 ms 的间隔，并不是严格意义上的同时。所以本方案的能力边界应表述为"
          "“单相机帧、三光谱通道并行解码”，而不是“完全同时”。这个间隔带来的运动误差"
          "在第九章的风险表里有量化。")

para(doc, "正弦条纹由 DLP 直接投射，不需要 4f 系统。8-bit 灰度正弦经 gamma 查找表线性化后，"
          "条纹波形的非线性残差可控制在 1% 以内，与原文 4f 方案实测的 R²=0.9988 属于同一量级，"
          "但省掉了两片透镜、一块掩膜和随之而来的装调。")

heading(doc, "3.2　成像单元", 2)

para(doc, "相机的硬性要求有六条：全局快门（卷帘快门会让三个子场在时间上错开，直接破坏"
          "相移关系）、Bayer 彩色（这是我们的解复用器）、手动曝光与增益、可关闭 gamma / "
          "降噪 / 锐化 / 自动白平衡、能输出 Bayer 原始数据、USB3 或 GigE 接口。")

para(doc, "推荐 120 万~500 万像素、像元 3~5 µm 的机型。若有 10-bit 或 12-bit RAW 可选优先选，"
          "8-bit 也能用，但需要靠 gamma 标定与饱和回避把有效动态范围压到 60 dB 左右。")

para(doc, "镜头选 12 mm 或 16 mm 定焦、C 口、畸变小于 1%。这里有一个必须提前预判的问题："
          "镜头色差。原文把四个波长压在 10 nm 以内，很大程度上就是为了让四个通道的焦面"
          "几乎重合；本方案三色相隔 55~160 nm，蓝通道与红通道的焦面会明显分开，"
          "表现为视场边缘三通道的相位出现与位置相关的偏置。这一点不能靠“换个好镜头”"
          "解决，而要在标定阶段吸收掉，见 5.3 节。")

heading(doc, "3.3　几何布置", 2)

para(doc, "基线 b = 120 mm，工作距 L₀ = 400 mm，三角测量角 θ = arctan(b/L₀) ≈ 16.7°，"
          "取整到 20° 附近。视场由镜头焦距与靶面尺寸决定，12 mm 镜头配 1/2.3 英寸靶面"
          "（宽 5.6 mm）时约 187 mm，16 mm 镜头时约 140 mm，按 150×120 mm 的视场目标取后者。")

para(doc, "物面条纹周期取 1~2 mm，并要求每个周期覆盖不少于 8 个相机像素，"
          "以保证三步相移的采样充分性。深度灵敏度由下式估算：")

formula(doc, "δz ≈ p·δφ / (4π·tanθ)", "1")

para(doc, "取 p = 1 mm、δφ = 0.1 rad、θ = 20°，得 δz ≈ 22 µm。这是理论极限，"
          "实际精度主要由标定误差与解混残差决定，工程目标定为模式 D 下 0.1 mm、"
          "模式 S 下 0.3 mm。")

heading(doc, "3.4　为什么不再需要 4f 系统", 2)

para(doc, "原文引入 4f 系统的唯一目的是把 1:3 占空比的矩形波滤成正弦波：矩形波的傅里叶"
          "展开含 3f₀、5f₀ 等高次谐波，这些谐波是条纹边缘出现锐利跳变（吉布斯现象）的根源，"
          "会使相位解算产生系统误差。4f 系统在频谱面放一块只让 ±1 阶通过的掩膜，"
          "从物理上把高次谐波截断。")

para(doc, "但 DLP 本身就能投正弦。既然光源侧可以直接给出连续灰度，就不必先造一个坏的"
          "矩形波再用光学系统去修。这一处替换不只是省钱，还提升了光通量："
          "4f 掩膜只放行 ±1 阶，理论上能量利用率约为 (2/π)² ≈ 40%，"
          "实际还要再打折扣；直投正弦则几乎全部能量都落在基频上。")

table(doc, "表 3　4f 正弦化与直投正弦的对比",
      ["项目", "4f 系统 + 矩形波（原文）", "DLP 直投正弦（本方案）"],
      [
          ["额外光学件", "两片 f=10 mm 透镜 + 频谱掩膜", "无"],
          ["光路长度", "约 4f = 40 mm（按原文参数）", "0"],
          ["光通量利用率", "约 40%（仅 ±1 阶）", "接近 100%（能量集中在基频）"],
          ["正弦度", "R² = 0.9988（仿真）", "非线性残差 < 1%（经 gamma LUT）"],
          ["装调敏感项", "透镜间距、共轴、掩膜位置", "仅 gamma 曲线"],
          ["适用物面尺度", "受 4f 长度限制，偏显微", "由投影镜头视场决定，可到米级"],
      ],
      widths=[3.2, 6.4, 7.0], center_cols=())

# ---------------- 第四章 ----------------
heading(doc, "四、光谱解复用（核心）", 1)

heading(doc, "4.1　观测模型", 2)

para(doc, "相机第 c 个通道（c ∈ {R, G, B}）在第 k 个子场（k = 1,2,3）曝光期间收到的光强为：")

fml(doc, [("I", ""), ("c", "sub"),
          ("(x, y) = ∑", ""), ("k", "sub"),
          (" M", ""), ("ck", "sub"),
          (" · R(x, y, λ", ""), ("k", "sub"),
          (") · [ a", ""), ("k", "sub"), (" + b", ""), ("k", "sub"),
          (" cos(Φ(x, y) + φ", ""), ("k", "sub"), (") ] + n", ""), ("c", "sub")],
    "2")

para(doc, "其中 M_ck = ∫ S_k(λ)·T_c(λ) dλ 是第 k 个 LED 光谱 S_k 与第 c 个 Bayer 通道响应 T_c "
          "的重叠积分，即串扰系数；R(x,y,λ_k) 是物体在波长 λ_k 处的反射率；Φ 是待求相位；"
          "φ_k 是我们设定的相移量（0、2π/3、4π/3）；n_c 是噪声。")

para(doc, "式（2）里同时藏着两个麻烦。第一个是 M 不是对角阵——绿通道对红、蓝都有响应，"
          "这是 Bayer 阵列的固有属性，无法通过选型消除。第二个是 R 未知且逐像素变化，"
          "红色物体在蓝通道几乎不返光，直接导致该通道信噪比崩塌。原文用 10 nm 窄带把"
          "这两个麻烦都压到很小，本方案没有这个条件，必须在算法里分别处理。")

heading(doc, "4.2　解混矩阵标定", 2)

para(doc, "先处理第一个麻烦。把标准白板置于均匀照明下，分别只点亮 R、G、B 三个 LED，"
          "各采集一幅图像，取中心区域均值，即得 3×3 矩阵 M 的九个元素。求逆得解混矩阵 "
          "D = M⁻¹，用它把相机三通道读数还原成三个波长的光强估计。")

para(doc, "这一步的可用性取决于 M 的条件数。典型 Bayer 相机在 465 / 525 / 620 nm 三色下的"
          "条件数在 3~8 之间，条件数越大，解混对噪声的放大越严重。实测若条件数超过 10，"
          "说明该机型的滤色片光谱过于宽，应换机型，而不是硬着头皮求逆。"
          "本方案的做法是：条件数 ≤ 8 走直接求逆，> 8 则改走 4.3 节的归一化路径。")

heading(doc, "4.3　局部直流归一化：剥离反射率", 2)

para(doc, "第二个麻烦是反射率 R 未知。这是光谱复用方案最本质的困难，也是原文用窄带光源"
          "回避掉的那个问题——它让四个波长足够接近，从而 R(λ₁) ≈ R(λ₂) ≈ R(λ₃) ≈ R(λ₄)，"
          "反射率退化成每像素一个标量，可以从方程里约掉。本方案三色相隔 55~160 nm，"
          "这个近似不再成立，必须显式处理。")

para(doc, "处理办法基于一个几何事实：条纹周期（物面 1~2 mm）远小于物体反射率的变化尺度。"
          "也就是说，在一个覆盖两个以上条纹周期的窗口内，R 近似为常数，而 cos 项在窗口内"
          "的均值为零。对每个通道在 N×N 窗口内取均值：")

fml(doc, [("Ā", ""), ("c", "sub"), ("(x, y) = mean", ""), ("N×N", "sub"),
          ("[ I", ""), ("c", "sub"), (" ] ≈ ∑", ""), ("k", "sub"),
          (" M", ""), ("ck", "sub"), (" R", ""), ("k", "sub"), (" a", ""), ("k", "sub")],
    "3")

para(doc, "式（3）把相位项消掉了，剩下的是三个通道各自的直流电平。定义归一化因子 ρ_c = Ā_c / Ā_ref"
          "（取绿通道为参考），用 I'_c = I_c / ρ_c 修正后再解混，则各通道的直流项被拉到同一水平，"
          "反射率差异在这一步被约掉。")

para(doc, "这里有两个必须交代清楚的代价。第一，窗口尺寸 N 必须大于两个条纹周期，"
          "这意味着归一化因子的空间分辨率低于相位本身，在物体边缘处 ρ 会跨过边缘被平均，"
          "造成相位拖尾。第二，窗口内的“反射率常数”假设在强纹理表面上不成立，"
          "残留误差正比于该窗口内反射率谱的起伏幅度。")

para(doc, "针对第一点，本方案用引导滤波把 ρ 场按彩色图像的亮度边缘做边缘保持平滑，"
          "并在相位质量图中把跨边缘像素标记为低置信。针对第二点，只能如实承认："
          "在彩色纹理剧烈的表面上，本方案的相位误差会明显高于灰度表面，这是去掉窄带光源"
          "必须付出的代价。")

heading(doc, "4.4　三步相移", 2)

para(doc, "解混并归一化之后，三个子场给出三个相移为 0、2π/3、4π/3 的强度 I'₀、I'₁、I'₂，"
          "包裹相位按下式解出：")

fml(doc, [("Φ", ""), ("w", "sub"), (" = arctan[ √3 (I'", ""), ("1", "sub"),
          (" − I'", ""), ("2", "sub"), (") / (2I'", ""), ("0", "sub"),
          (" − I'", ""), ("1", "sub"), (" − I'", ""), ("2", "sub"), (") ]", "")],
    "4")

para(doc, "对应的调制度为 B = (2/3)·√[(I'₁ − I'₂)² + (2I'₀ − I'₁ − I'₂)²/3]，"
          "它不参与相位计算，但有两个用处：一是作为相位质量图，低调制度区域判定为阴影、"
          "深色或失焦；二是作为后续点云滤波的阈值依据。原文同样定义了这个量，"
          "但只用于描述，本方案把它接到点云生成流程里。")

heading(doc, "4.5　通道可用性判定与降级", 2)

para(doc, "三通道方案没有冗余方程，任何一路失效都会直接毁掉相位。因此需要一套逐像素的"
          "通道体检与降级机制：先判定每一路是否可信，可信的通道不足三路时，按预设策略降级，"
          "而不是输出一个看起来正常、实际错误的相位。")

table(doc, "表 4　通道可用性判定与降级策略",
      ["情形", "判据", "处理", "精度影响"],
      [
          ["过曝", "任一通道 > 250（8-bit）", "降低曝光重采；若不可重采则该像素标记无效",
           "该区域空洞"],
          ["欠曝", "任一通道 < 20", "提高曝光重采；或将该通道权重置零",
           "降级为双通道"],
          ["蓝通道弱响应", "蓝通道调制度 < 0.05", "用相邻像素的直流项插值补 A，双方程解 B 与 Φ",
           "误差约放大 2 倍"],
          ["双通道同时失效", "两路调制度均 < 0.03", "标记为无效像素，由邻域插值补洞",
           "仅保留几何轮廓"],
          ["三通道全失效", "全低于阈值", "输出空洞", "由网格重建阶段补面"],
      ],
      widths=[3.0, 4.2, 6.0, 3.4], center_cols=())

para(doc, "需要强调的是，双通道降级在数学上并不严格——两个方程解三个未知量，"
          "必须借用邻域假设。所以降级输出的相位应被标记为低置信，"
          "在点云里以不同颜色呈现，而不是与正常像素混在一起。")

# ---------------- 第五章 ----------------
heading(doc, "五、相位解包裹与深度恢复", 1)

heading(doc, "5.1　双频外差（模式 D）", 2)

para(doc, "单频包裹相位只在 2π 范围内唯一，对应深度范围只有一个条纹周期。原文的仿真"
          "止步于单频包裹相位与“视差图”，没有解包裹，因此它给出的是相对形貌而非绝对深度。"
          "本方案必须补上这一环，否则点云没有尺度，也就谈不上“建模”。")

para(doc, "模式 D 用两个频率各采一帧。设物面周期 p₁ = 2 mm、p₂ = 2.5 mm，"
          "则外差等效周期为：")

formula(doc, "p_eq = p₁·p₂ / (p₂ − p₁)", "5")

para(doc, "代入得 p_eq = 10 mm，是原周期的 4~5 倍，足以覆盖 100 mm 量程下的大部分台阶。"
          "两级相位的级次关系为 k = round[ (Φ_w2 − Φ_w1)·p_eq/p₁ / 2π ]，"
          "再用 k 把 Φ_w1 展开成绝对相位。两帧间隔 16.7 ms，物体速度低于 0.2 m/s 时，"
          "帧间位移小于 3.3 mm，仍在可接受范围内。")

heading(doc, "5.2　三载频傅里叶变换（模式 S）", 2)

para(doc, "模式 S 要在单帧内拿到绝对相位，就不能靠相移，只能靠载频。三个通道各承载一个"
          "不同的空间频率，每个通道用傅里叶变换轮廓术独立解相位：对单通道图像做二维 FFT，"
          "在频域中选取 +1 阶基频瓣做带通，逆变换后取辐角即得该通道的包裹相位。")

para(doc, "三路包裹相位对应三个频率，用与 5.1 相同的外差逻辑组合，即可在单帧内得到绝对相位。"
          "代价是明确的：载频占用带宽，等效横向分辨率下降 3~5 倍；频域带通要求条纹在"
          "局部近似平稳，遇到深度台阶大于 p/2 时会出现相位跳变；对表面反射率的突变也敏感。"
          "因此模式 S 定位为预览与动态捕捉，精细建模仍走模式 D。")

heading(doc, "5.3　相位—深度标定", 2)

para(doc, "标定分两步走。第一步是工程上最快能出结果的相位—深度多项式：用平移台带动"
          "标准平板在 10 个深度位置（间隔 2 mm）逐次采集，对每个像素拟合：")

formula(doc, "z(u, v) = a₀(u, v) + a₁(u, v)·Φ + a₂(u, v)·Φ²", "6")

para(doc, "逐像素系数的好处是，它把镜头的畸变、色差、投影非线性、装配偏差全部吸收进"
          "a₀、a₁、a₂ 三个场里，不需要单独建模。3.2 节担心的蓝红焦面不重合问题，"
          "表现就是 Φ 的一个与 (u,v) 相关的常数偏置，正好被 a₀(u,v) 吃掉。"
          "这也是本方案愿意接受“不够物理”的多项式模型的原因。")

para(doc, "第二步，在时间允许时切换到完整双目模型：分别标定相机内参、投影仪内参"
          "（把投影仪当作逆向相机，用棋盘格相位法标定）、以及两者之间的外参，"
          "再用三角测量公式逐点求深。双目模型的泛化更好、外推更稳，但标定周期长，"
          "且对机械稳定性要求高，作为 V2 的工作。")

heading(doc, "5.4　两种模式的取舍", 2)

para(doc, "把第四、五章的内容合起来看，两种模式的差别不在算法复杂度，而在“把哪个维度"
          "用掉”。模式 S 把三个通道用在三个频率上，换来单帧绝对相位，牺牲分辨率；"
          "模式 D 把三个通道用在三个相移上，换来高精度，牺牲一帧时间。"
          "两者共用同一套解混、同一套标定、同一套点云流水线，切换只改投影图案与解码分支，"
          "这也是本方案在软件上可以做得比较轻的原因。")

# ---------------- 第六章 ----------------
heading(doc, "六、三维建模流水线", 1)

heading(doc, "6.1　点云生成与预处理", 2)

para(doc, "由绝对相位 Φ 经式（6）得深度 z(u,v)，再用相机内参反投影得到 (X, Y, Z)。"
          "预处理三步：按调制度 B 阈值剔除低置信点；半径滤波去除孤立噪点；"
          "统计离群点去除（邻域平均距离超过 2 倍标准差的点）。"
          "这一步能去掉大部分由解混残差引起的飞点。")

heading(doc, "6.2　多视角配准", 2)

para(doc, "单视角只能看到物体的一面，要“建模”必须绕一圈。用电动转台按 15° 一步转 24 个"
          "视角，每个视角采一组。配准分两级：初值直接由转台角度给出旋转矩阵（转台已标定"
          "旋转轴），精配准用点到面 ICP，迭代 50 次。因为有可靠的初值，ICP 不会陷入"
          "局部极小，这也是转台相对手持扫描的核心优势。")

heading(doc, "6.3　网格重建与纹理", 2)

para(doc, "配准后的点云用 TSDF 体素融合（体素 0.3 mm）成截断符号距离场，再用 Marching Cubes "
          "提取等值面，随后做二次误差度量简化（目标面片数 20 万）与孔洞修补。"
          "纹理直接用同一帧的彩色图像反投影到网格顶点，接缝处做多视角加权融合，"
          "避免拼缝处的亮度跳变。")

para(doc, "这里有一个本方案独有的便利：彩色图像本来就是采集链路的一部分，不需要额外的"
          "纹理相机，也不存在纹理与几何的时间对齐问题。这一点在答辩时值得强调——"
          "很多结构光方案要另配一台 RGB 相机做纹理，本方案天然自带。")

heading(doc, "6.4　输出与软件栈", 2)

para(doc, "输出三种格式：PLY（点云，保留置信度字段）、OBJ / STL（网格）、GLB（带纹理网格）。"
          "软件栈为 Python + OpenCV + Open3D + NumPy，采集端调相机厂商 SDK，"
          "算法端全部自研可改。选择 Python 而非 C++ 的理由是迭代速度："
          "在 12 周的周期内，改算法的频率远高于改采集，Python 的调试成本更低；"
          "实时性不足的部分（解混与相移）用 NumPy 向量化即可达到 30 fps。")

# ---------------- 第七章 ----------------
heading(doc, "七、关键指标与验收", 1)

table(doc, "表 5　整机关键指标",
      ["指标", "目标值", "说明"],
      [
          ["视场", "150 × 120 mm @ 400 mm", "16 mm 镜头，1/2.3 英寸靶面"],
          ["深度量程", "100 mm", "由外差等效周期与标定范围共同决定"],
          ["深度分辨率", "0.1 mm（模式 D）/ 0.3 mm（模式 S）", "理论极限约 22 µm，实际受标定与解混限制"],
          ["单帧时间", "33 ms（模式 S）/ 67 ms（模式 D）", "不含后端计算"],
          ["点云密度", "0.2 mm", "物面 150 mm / 720 列投影"],
          ["彩色纹理", "支持", "复用采集图像，无需额外相机"],
          ["360° 建模时间", "< 60 s", "24 视角，含配准与网格重建"],
          ["整机尺寸", "< 250 × 120 × 90 mm", "不含主机与转台"],
          ["供电 / 接口", "12 V / 20 W，USB 3.0", "投影与相机共用一路电源"],
      ],
      widths=[3.4, 6.0, 7.2], center_cols=())

para(doc, "验收方法尽量不花钱：标准平板的平面度残差 RMS 应 ≤ 0.2 mm；量块台阶的"
          "台阶高度误差 ≤ 0.15 mm；Φ25 标准球的球面拟合残差 ≤ 0.2 mm；"
          "8~10 种色卡的相位误差应落在同一量级（这是检验解混是否真的有效的最直接证据）；"
          "转台一圈的点云完整率应 ≥ 90%。")

# ---------------- 第八章 ----------------
heading(doc, "八、硬件清单与预算", 1)

table(doc, "表 6　硬件清单与预算",
      ["序号", "项目", "规格要点", "金额（元）"],
      [
          ["1", "DLP3010 光机 + 驱动", "0.3 英寸 DMD，1280×720，RGB 三色 LED，支持 pattern 序列", "1000"],
          ["2", "工业彩色相机", "全局快门，Bayer，≥120 万像素，USB3，可关 ISP", "1300"],
          ["3", "定焦镜头", "16 mm，C 口，畸变 < 1%，1/2.3 英寸像面", "700"],
          ["4", "铝型材 + 光学底板", "300×200 mm 底板，基线可调支架", "550"],
          ["5", "陶瓷棋盘格标定板", "9×12，方格 5 mm，含角点精度报告", "350"],
          ["6", "电动转台", "最小步进 ≤ 1°，承重 ≥ 2 kg，带角度反馈", "450"],
          ["7", "量块 / 标准球", "0.5~10 mm 量块组，Φ25 标准球", "400"],
          ["8", "杂项", "线缆、12 V 电源、遮光罩、哑光黑绒布", "300"],
          ["9", "对比基线设备", "二手 RealSense 或 Orbbec（仅用于对比实验）", "900"],
          ["—", "合计", "核心 8 项 5 050 元，全部 5 950 元", "5950"],
      ],
      widths=[1.2, 5.0, 7.0, 3.4], center_cols=(0, 3))

para(doc, "与上一版《初步方案》相比，本清单去掉了色散棱镜与白光 LED 一套（600 元），"
          "增加了电动转台（450 元），总额基本持平。第 9 项只在要做对比实验时购买，"
          "若经费紧张可以砍掉，用公开数据集替代。")

para(doc, "分两批采购：第一批买 1、2、3、8（共 3 350 元），先把“投影—采集—解混—相移”"
          "这条链路跑通，能出第一张包裹相位图；第二批在链路验证通过后再买 4、5、6、7，"
          "进入标定与建模阶段。这样即使中途出问题，损失也止步于第一批。")

# ---------------- 第九章 ----------------
heading(doc, "九、实施计划", 1)

table(doc, "表 7　14 周实施计划",
      ["周次", "任务", "交付物"],
      [
          ["W1–W2", "采购、到货验收、相机与投影仪联调", "能同步采集到三色条纹图"],
          ["W3", "光路搭建、基线标定、视场标定", "几何布置图与视场实测"],
          ["W4", "条纹生成与 gamma 标定", "线性化的正弦条纹，非线性 < 1%"],
          ["W5", "3×3 解混矩阵标定、条件数评估", "解混矩阵与条件数报告"],
          ["W6", "局部直流归一化、三步相移", "第一张包裹相位图"],
          ["W7", "双频采集与外差解包裹", "绝对相位图"],
          ["W8", "相位—深度多项式标定", "逐像素系数场"],
          ["W9", "精度实验：平面、台阶、标准球", "精度报告（RMS、台阶误差、球残差）"],
          ["W10", "彩色鲁棒性：色卡对比、通道降级", "色卡误差表与降级策略验证"],
          ["W11", "转台控制、多视角采集与配准", "拼接后的完整点云"],
          ["W12", "网格重建、纹理映射、软件封装", "一键出模型的软件原型"],
          ["W13", "对比实验：与商用结构光、与原文仿真结果对比", "对比数据与图表"],
          ["W14", "文档、演示视频、专利申请稿", "完整参赛材料"],
      ],
      widths=[2.0, 8.0, 6.6], center_cols=(0,))

# ---------------- 第十章 ----------------
heading(doc, "十、风险与对策", 1)

table(doc, "表 8　主要风险与对策",
      ["风险", "概率", "影响", "对策"],
      [
          ["Bayer 串扰导致解混矩阵条件数过大", "中", "高",
           "选型阶段实测条件数；> 8 时改用归一化路径而非直接求逆；必要时降级双通道"],
          ["镜头色差使三通道相位在边缘错位", "高", "中",
           "由逐像素多项式系数 a₀(u,v) 吸收；边缘区域在质量图中降权；必要时换消色差镜头"],
          ["彩色纹理表面反射率谱起伏大", "高", "中",
           "如实限制适用范围；对强纹理表面增加一次灰度模式采集做几何校正"],
          ["DLP 子场分时（约 5.5 ms）带来运动误差", "确定", "中",
           "1 m/s 时约 5.5 mm 误差，故限定适用速度 < 0.2 m/s；高速场景标注为不适用"],
          ["深色 / 高反物体信噪比不足", "中", "中",
           "HDR 多曝光融合；高反区域用偏振片抑制镜面反射"],
          ["深度不连续处归一化窗口跨边缘", "高", "中",
           "引导滤波保边；跨边缘像素标记低置信；点云中用颜色区分"],
          ["8-bit 量化与 gamma 残差", "中", "低",
           "gamma LUT 标定；曝光取使峰值落在 200~240 区间；饱和像素单列标记"],
          ["解包裹在外差等效周期外失效", "中", "高",
           "限制量程；增加第三频率做三级外差；用双目模型做交叉校验"],
      ],
      widths=[4.2, 1.6, 1.6, 9.2], center_cols=(1, 2))

# ---------------- 第十一章 ----------------
heading(doc, "十一、创新点与成果规划", 1)

heading(doc, "11.1　创新点", 2)

para(doc, "第一，用商品 DLP 三色投影与相机自带 Bayer 阵列实现光谱复用快照，"
          "彻底去掉定制窄带光源与多层膜滤光片，把这类方案从“需要镀膜打样”降级为"
          "“可以在一周内搭起来”。这一条是工程可行性层面的创新，也是最容易被评委"
          "理解和检验的。")

para(doc, "第二，局部直流归一化的反射率解耦方法。它针对的是三色间隔大、反射率不可约"
          "这一具体困难，用窗口均值剥离反射率、用引导滤波保住边缘、用调制度做置信度，"
          "构成一套完整可复现的处理链。这是本方案最有专利价值的部分。")

para(doc, "第三，通道可用性判定与降级策略。三通道无冗余，任何一路失效都会毁掉相位，"
          "因此“何时可以降级、降级后如何标记”本身就是一项工程贡献，而非补丁。")

para(doc, "第四，三载频单帧傅里叶变换得到绝对相位。把三个通道用在三个频率而非三个相移上，"
          "在单帧内完成绝对相位恢复，是对模式 D 的速度补充。")

heading(doc, "11.2　成果规划", 2)

para(doc, "硬件：一台可现场演示的样机，能在 60 s 内扫描一个 Φ100 mm 的物体并输出带纹理"
          "的 GLB 模型。软件：一套采集—解算—建模的桌面程序，登记软件著作权。"
          "知识产权：以“局部直流归一化的反射率解耦方法”与“通道降级策略”为核心撰写"
          "发明专利申请，注意必须在挑战杯公开展示与论文投稿之前提交，"
          "中国专利法 6 个月的宽限期不覆盖竞赛展示。论文：以中文 EI 期刊（《光学学报》"
          "或《光学精密工程》）保底，按实验完整度考虑冲刺 Measurement 或 IEEE TIM。")

doc.add_page_break()

# ---------------- 附录 ----------------
heading(doc, "附录 A　关键公式汇总", 1)

table(doc, "表 A-1　全文公式索引",
      ["编号", "公式", "用途"],
      [
          ["（1）", "δz ≈ p·δφ / (4π·tanθ)", "深度灵敏度估算"],
          ["（2）", "I_c = ∑_k M_ck · R(λ_k) · [a_k + b_k cos(Φ + φ_k)] + n_c", "观测模型"],
          ["（3）", "Ā_c = mean_N×N[I_c] ≈ ∑_k M_ck R_k a_k", "局部直流估计"],
          ["（4）", "Φ_w = arctan[√3(I'₁−I'₂)/(2I'₀−I'₁−I'₂)]", "三步相移解包裹相位"],
          ["（5）", "p_eq = p₁p₂/(p₂−p₁)", "双频外差等效周期"],
          ["（6）", "z(u,v) = a₀ + a₁Φ + a₂Φ²", "相位—深度标定"],
      ],
      widths=[1.6, 9.4, 5.6], center_cols=(0,))

heading(doc, "附录 B　与参考文献方案的差异清单", 1)

para(doc, "以下十条差异按“改动幅度”由大到小排列，可作为答辩时的对照清单。")

items = [
    "取消定制窄带光源，改用 DLP 内置 RGB LED，通道数由 4 降为 3。",
    "取消 TiO₂/SiO₂ 多层膜滤光片，改用相机 Bayer 阵列 + 3×3 计算解混。",
    "取消 4f 空间滤波系统，改用 DLP 直投正弦条纹。",
    "相移步数由 4 步改为 3 步，方程由超定改为恰定。",
    "新增绝对相位解包裹（双频外差 / 三载频傅里叶变换），原文未涉及。",
    "新增相位—深度标定（逐像素多项式），原文未涉及。",
    "新增多视角配准、TSDF 融合、网格与纹理，原文止于点云。",
    "物面尺度由 540 µm 放大到 150 mm，定位由显微 4f 中继改为可搬动相机。",
    "验证方式由纯仿真改为实物样机 + 量化精度指标。",
    "新增通道可用性判定与降级策略，应对三通道无冗余的固有弱点。",
]
for i, t in enumerate(items, 1):
    bullet(doc, "（%d）%s" % (i, t))

heading(doc, "附录 C　术语表", 1)

table(doc, "表 C-1　术语表",
      ["术语", "含义"],
      [
          ["FPP", "Fringe Projection Profilometry，条纹投影轮廓术"],
          ["Bayer 阵列", "彩色相机感光面上的 R/G/B 滤色片马赛克，本方案用作解复用器"],
          ["解混矩阵 M", "3×3，描述三个 LED 光谱与三个 Bayer 通道响应的重叠积分"],
          ["局部直流归一化", "用窗口均值估计反射率并把各通道直流拉平的预处理"],
          ["包裹相位 Φ_w", "取值在 (−π, π] 的相位，含未知的 2π 级次"],
          ["外差", "两个不同频率的相位相减，得到等效周期更长的相位"],
          ["调制度 B", "条纹对比度的度量，用作相位质量图与点云滤波阈值"],
          ["TSDF", "Truncated Signed Distance Field，截断符号距离场，用于多视角融合"],
      ],
      widths=[4.0, 12.6], center_cols=())

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(18)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("— 全文完 —")
set_run(r, size=9, color=GREY, cn=HEAD_CN)

# --------------------------------------------------------------------------
# 保存
# --------------------------------------------------------------------------
doc.save(OUT)

# 自检
from docx import Document as D2
d = D2(OUT)
n_par = len(d.paragraphs)
n_tab = len(d.tables)
n_head = sum(1 for p in d.paragraphs if p.style.name.startswith("Heading"))
size = os.path.getsize(OUT)
print("OK", OUT)
print("bytes", size, "paragraphs", n_par, "tables", n_tab, "headings", n_head)
