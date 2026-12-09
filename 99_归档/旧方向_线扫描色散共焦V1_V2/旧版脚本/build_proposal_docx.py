# -*- coding: utf-8 -*-
"""生成《基于光谱信息复用的单帧条纹结构光三维成像相机》初步方案文档 (docx)."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"E:\挑战杯\光谱复用条纹结构光三维成像相机_初步方案_V0.1.docx"

BODY_CN = "宋体"
HEAD_CN = "黑体"
EN_FONT = "Times New Roman"
BLACK = RGBColor(0, 0, 0)
GREY = RGBColor(0x59, 0x59, 0x59)


# --------------------------------------------------------------------------
# 基础工具
# --------------------------------------------------------------------------
def set_run(run, size=10.5, bold=False, cn=BODY_CN, en=EN_FONT, color=None, italic=False):
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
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


def para(doc, text="", size=10.5, bold=False, cn=BODY_CN, align=None, indent=True,
         before=0, after=6, line=1.5, color=None, italic=False):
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
            p0.alignment = WD_ALIGN_PARAGRAPH.CENTER if i in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            p0.paragraph_format.space_before = Pt(2)
            p0.paragraph_format.space_after = Pt(2)
            p0.paragraph_format.line_spacing = 1.15
            r = p0.add_run(str(val))
            set_run(r, size=fsize)
    # 表后留白
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 0.6
    return t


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
# 文档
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

# ---------------- 封面 ----------------
for _ in range(2):
    doc.add_paragraph()

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("挑战杯参赛作品 · 初步方案")
set_run(r, size=13, cn=HEAD_CN, color=GREY)

doc.add_paragraph()

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(10)
r = p.add_run("基于光谱信息复用的\n单帧条纹结构光三维成像相机")
set_run(r, size=26, bold=True, cn=HEAD_CN)

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(12)
r = p.add_run("Spectral-Multiplexed Single-Shot Fringe Projection 3D Camera")
set_run(r, size=11, italic=True, color=GREY)

for _ in range(4):
    doc.add_paragraph()

info = [
    ("文档版本", "V0.1（初稿）"),
    ("文档性质", "技术方案 · 内部讨论稿"),
    ("编制日期", "2026 年 11 月"),
    ("项目周期", "12 周（样机）+ 8～12 个月（论文）"),
    ("经费预算", "约 6 550 元（含 10% 机动约 7 200 元）"),
]
t = doc.add_table(rows=0, cols=2)
t.alignment = WD_TABLE_ALIGNMENT.CENTER
for k, v in info:
    cells = t.add_row().cells
    cells[0].width = Cm(4.0); cells[1].width = Cm(8.5)
    p0 = cells[0].paragraphs[0]; p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p0.add_run(k + "："); set_run(r, size=10, cn=HEAD_CN)
    p1 = cells[1].paragraphs[0]
    r = p1.add_run(v); set_run(r, size=10)

doc.add_page_break()

# 封面后加入页眉页脚；封面页单独置空
add_header_text(sec, "光谱复用单帧条纹结构光三维相机 · 初步方案 V0.1")
add_page_number_footer(sec)
sec.different_first_page_header_footer = True
_fp = sec.first_page_header.paragraphs[0]
_fp.text = ""
_fpf = sec.first_page_footer.paragraphs[0]
_fpf.text = ""

# ---------------- 项目简介 ----------------
heading(doc, "项目简介", 1)
para(doc, "本项目研制一台单帧工作的条纹结构光三维成像相机。与传统方案把 6～12 张条纹图按时间顺序"
          "依次投影、依次采集不同，本方案把\"光谱\"作为并行信道：投影端在红、绿、蓝三个波段同时（同一"
          "相机曝光内）投射三组不同空间频率的条纹，成像端用彩色传感器一次性记录，再通过光谱解混把三"
          "幅条纹图分离出来，继而解算包裹相位、多频外差得到绝对相位、重建三维点云。")
para(doc, "方案的关键难点不在\"用颜色编码\"本身——这一思路自 1999 年即已提出——而在于：物体的自身颜色会"
          "作为未知增益叠加在条纹调制上，使彩色表面的相位产生系统性误差。本项目提出以条纹图的局部直"
          "流项估计逐像素光谱反射率比，先解耦\"物体颜色\"与\"条纹调制\"，再解算相位；解耦过程同时输出"
          "逐像素反射率谱，使几何与光谱信息同源复用。")
para(doc, "目标定位是\"低成本 + 彩色表面鲁棒\"的单帧方案：整机物料成本控制在 8 000 元以内，单帧重建"
          "帧率不低于 30 fps，深度 RMSE 不高于 0.5 mm，彩色表面相位误差由传统方法的约 0.3 rad 降至 "
          "0.05 rad 以下。")

# ---------------- 一、项目概述 ----------------
heading(doc, "一、项目概述", 1)

heading(doc, "1.1 一句话定义", 2)
para(doc, "把条纹结构光从\"多帧时序\"推进到\"单帧光谱并行\"：用现成的彩色投影与彩色相机，一次曝光完成"
          "三维重建，并顺带获得物体表面的光谱反射率信息。")

heading(doc, "1.2 项目定位", 2)
para(doc, "需要明确的是：\"单帧并行结构光\"并非本项目的首创概念，市场上已有成熟商品在售（详见第三章）。"
          "本项目的价值在于把这条路线做到低成本、可自主修改算法，并正面解决彩色表面测量这一被普遍回"
          "避的问题。定位对比如表 1。")
table(doc, "表 1  项目定位对比",
      ["维度", "本方案", "商用并行结构光", "传统多帧 FPP"],
      [["采集帧数", "1 帧", "1 帧", "6～12 帧"],
       ["整机成本", "≤8 000 元", "数万至数十万元", "数千元"],
       ["彩色表面", "光谱解耦专项处理", "未见公开专项方案", "依赖灰度或多曝光"],
       ["光谱信息", "输出逐像素反射率谱", "无", "无"],
       ["动态能力", "准静态至中低速", "高速", "不支持"],
       ["开放性", "算法完全自主可改", "封闭", "开放"]],
      [2.6, 4.6, 5.2, 4.2])

heading(doc, "1.3 核心指标", 2)
table(doc, "表 2  核心指标（目标值）",
      ["指标", "目标值", "说明"],
      [["单帧重建帧率", "≥30 fps", "单次曝光完成一次完整重建"],
       ["深度 RMSE（单帧）", "≤0.5 mm", "标准球／量块对真值"],
       ["深度 RMSE（多帧）", "≤0.2 mm", "作为精度上界参考"],
       ["彩色表面相位误差", "≤0.05 rad", "8～10 种色卡，对比白板基准"],
       ["相对传统法改善", "≥5 倍", "同硬件仅更换算法"],
       ["点云完整率（动态）", "≥90%", "转台目标，人工标注真值"],
       ["整机物料成本", "≤8 000 元", "按 BOM 与采购发票核算"]],
      [4.4, 3.6, 8.6], center_cols=(1,))

# ---------------- 二、背景与需求 ----------------
heading(doc, "二、背景与需求", 1)

heading(doc, "2.1 条纹结构光的基本原理", 2)
para(doc, "条纹投影轮廓术通过投影正弦条纹、由相机记录被物体表面调制的条纹形变，从相位反解深度。相机"
          "第 k 幅图的光强可写为：")
formula(doc, "I_k(x, y) = A_k(x, y) · [ a + b · cos( Φ(x, y) + φ_k ) ] + n_k(x, y)", "1")
para(doc, "式中 A_k 为与物体反射率、光源强度、相机响应有关的幅值项，a、b 为直流与调制系数，Φ 为待求的"
          "相位（与深度一一对应），φ_k 为人为引入的相移量，n_k 为噪声。")

heading(doc, "2.2 时序瓶颈", 2)
para(doc, "由式（1）求 Φ 需要至少三幅已知相移的图（相移法）；而相移法给出的相位被包裹在单个条纹周期"
          "内，要恢复绝对相位还需再投影 2～3 组不同频率的条纹做多频外差。两项相加，一次完整测量通常"
          "需要 6～12 帧。")
para(doc, "这意味着：物体在采集期间必须保持静止。一旦物体运动，各帧之间条纹与表面对应关系错位，重建"
          "失败。这是条纹结构光长期只能用于静态测量的根本原因，也是工业在线检测、机器人抓取、医疗形"
          "态测量等场景的主要障碍。")

heading(doc, "2.3 提速路线的比较", 2)
table(doc, "表 3  单帧化技术路线对比",
      ["路线", "代表方法", "是否单帧", "主要局限"],
      [["时间复用", "多步相移 + 多频外差", "否（6～12 帧）", "动态失效"],
       ["空间复用", "傅里叶变换轮廓术、复合条纹", "是", "频域混叠，突变面与边缘失效"],
       ["偏振复用", "偏振编码投影", "是", "通道数少（约 2 路），器件昂贵"],
       ["光谱复用（本方案）", "RGB 三通道独立编码", "是（1 帧）", "通道串扰、物体颜色干扰"]],
      [3.4, 5.6, 3.4, 4.2], center_cols=(2,))

heading(doc, "2.4 为什么选择光谱维度", 2)
para(doc, "在可复用的物理维度中，光谱维度有三个现实优势：")
bullet(doc, "硬件零增量。工业彩色相机与 RGB 三 LED 投影光机都是成熟量产器件，不需要额外购置特殊元件，"
            "成本远低于偏振调制或高频 DMD 方案。")
bullet(doc, "通道数与相位步数天然匹配。三基色恰好对应三步相移所需的最少帧数，一次曝光即可完成一次"
            "完整相移。")
bullet(doc, "信息可二次利用。同一帧数据中，各通道的直流分量携带物体光谱反射率，可在解相位的同时输出"
            "材质光谱特征，实现\"一次采集、两类信息\"。")

# ---------------- 三、国内外现状 ----------------
heading(doc, "三、国内外现状与差异化", 1)

heading(doc, "3.1 商用产品格局", 2)
table(doc, "表 4  三维成像产品格局",
      ["层级", "代表厂商／产品", "技术路线", "价格带"],
      [["消费与机器人", "奥比中光、图漾科技、Intel RealSense", "散斑／编码结构光、iToF", "数百至数千元"],
       ["工业三维", "Photoneo、Zivid、Keyence、Cognex", "结构光，主打高速高精度", "3 万至 20 万元以上"],
       ["国产工业", "海康机器人、大恒图像、埃尔森、库柏特", "结构光 + 算法", "1 万至 10 万元"],
       ["手持扫描", "先临三维、知象光电、创想三维", "多为多帧时序结构光", "数千至数万元"]],
      [3.0, 6.6, 4.6, 3.4])
para(doc, "需要特别指出：Photoneo 的商品名称即为 \"Parallel Structured Light\"，主打卖点正是移动物体"
          "的单帧测量。这说明\"单帧并行\"在商业上已是成熟方向，而非空白地带。因此本项目不能以\"市面上"
          "没有\"作为创新依据，只能以\"更低成本 + 彩色表面专项处理 + 开放可改\"作为差异化。上表价格带"
          "为公开渠道的量级估计，具体以厂商报价为准。", size=10)

heading(doc, "3.2 学术研究现状", 2)
para(doc, "彩色编码条纹投影自 1999 年 Huang 等人提出以来已有大量文献；单帧多频复用（复合条纹、频分"
          "复用、深度学习解码）近五年研究密集。总体看，\"用颜色承载多幅条纹\"这一概念已不属于新颖点，"
          "真正仍有空间的是：通道串扰的定量建模、物体自身颜色与条纹调制的解耦、以及解耦代价（空间分"
          "辨率损失）的误差分析。")

heading(doc, "3.3 差异化定位", 2)
para(doc, "本项目据此确立三条差异化：")
bullet(doc, "成本：整机物料控制在 8 000 元以内，约为同级商用并行结构光产品的一个数量级以下。")
bullet(doc, "鲁棒性：以局部直流项解耦物体颜色，把彩色表面相位误差从约 0.3 rad 降到 0.05 rad 以下，"
            "并给出解耦引入的空间分辨率代价的定量分析。")
bullet(doc, "信息复用：在同一帧数据上同时输出三维几何与逐像素反射率谱，为材质区分提供同源依据。")

# ---------------- 四、技术方案 ----------------
heading(doc, "四、技术方案", 1)

heading(doc, "4.1 系统总体架构", 2)
flow_box(doc,
         "多波长光源 → 条纹调制 → 被测物体 → 成像镜头 → 彩色相机\n"
         "        → 光谱解混 → 反射率解耦 → 相位解算 → 多频外差 → 深度重建 → 点云 / 反射率谱",
         "图 1  系统总体架构与数据处理流程")
para(doc, "系统由投影模块、成像模块、处理单元、机械结构四部分组成。投影模块采用 RGB 三 LED 的 DLP "
          "光机，可在三个波段独立显示条纹图案；成像模块采用全局快门彩色工业相机配低畸变定焦镜头；"
          "处理单元完成标定、解混、相位解算与点云生成；机械结构保证投影与成像的相对位姿刚性。")

heading(doc, "4.2 光谱复用编码", 2)
para(doc, "三个光谱通道被视为三条并行信道，各自承载一组不同空间频率的条纹：")
table(doc, "表 5  三通道频率分配（示例）",
      ["通道", "中心波长（约）", "空间频率", "作用"],
      [["R", "620 nm", "f₁（最粗）", "决定量程，参与外差合成粗波长"],
       ["G", "530 nm", "f₂ = 1.2 f₁", "中间层，衔接粗细"],
       ["B", "460 nm", "f₃ = 1.44 f₁", "决定相位精度"]],
      [2.4, 4.2, 4.6, 5.4], center_cols=(1, 2))
para(doc, "一次相机曝光内，投影光机完成一个完整彩色帧的三个子场（子场间隔约 1.85 ms），相机积分得到"
          "三通道叠加图像；软件按通道分离并解混，得到三幅不同频率的条纹图。")
para(doc, "此处存在一个必须如实说明的约束：DLP 光机为单 DMD 加三 LED 的场序工作方式，三个子场并非严格"
          "同时，而是相隔约 1.85 ms。对静态与准静态物体，该差异无影响；对运动物体，则引入通道间错位"
          "误差——物体速度 0.1 m/s 时约 0.19 mm，1 m/s 时约 1.85 mm。因此本方案的能力边界应表述为"
          "\"单相机帧、三光谱通道并行解码，相对传统 6～12 帧方案提速 6～12 倍\"，而非\"完全同时\"。"
          "严格的同步采集需借助色散型照明结构（见 4.6 与第九章），列为本项目后续工作。", size=10)

heading(doc, "4.3 光谱解混与反射率解耦", 2)
para(doc, "这是本项目的核心算法。由式（1），通道间串扰与物体自身颜色共同作用，使三通道幅值被三个未知"
          "系数缩放，直接解相位会产生系统性误差。处理步骤如下。")

para(doc, "第一步，光谱混合矩阵标定。依次投射纯红、纯绿、纯蓝全屏图，记录相机三通道响应，得到 3×3 "
          "混合矩阵 M，使实测响应 I 与真实通道强度 s 满足 I = M · s，实际使用时取 s = M⁻¹ · I 完成解混。"
          "矩阵需在设备预热稳定后标定，并随温度变化定期复标。", indent=True)

para(doc, "第二步，局部直流项估计。对每个通道，在以像素为中心的窗口 W 内取均值，得到该点的直流分量：")
formula(doc, "Ā_k(x, y) = ( 1 / N_W ) · Σ_(u,v)∈W  I_k(u, v)", "2")
para(doc, "窗口 W 的尺寸必须大于条纹周期，否则均值中残留条纹分量；窗口越大估计越稳，但空间分辨率损失"
          "越大。这一权衡是本方法的固有代价，需在方案中明确给出并量化（见 4.6）。")

para(doc, "第三步，反射率比估计与归一化。以某一通道为参考，逐像素求反射率比并归一化：")
formula(doc, "ρ_k(x, y) = Ā_k(x, y) / Ā_ref(x, y)，   I'_k = I_k / ρ_k", "3")
para(doc, "归一化后的 I'_k 中，物体颜色的影响被消除，三通道等效为同一反射率的灰体，可直接用于相移解算。"
          "同时，ρ_k 本身即为该像素在三个波段上的反射率比，构成光谱特征向量，是\"光谱信息复用\"的第二"
          "重输出。")

para(doc, "第四步，通道可用性判定与降级。当某通道出现饱和（灰度 >250）或欠曝（灰度 <20）时，其方程"
          "失效，需按预定策略降级为双通道或单通道解算，并在点云上标记该区域为低置信度。这一机制对纯"
          "色物体、高反光金属等场景是必需的，否则会出现\"看似正常、实则错误\"的重建结果。")

heading(doc, "4.4 相位解算与多频外差", 2)
para(doc, "解耦完成后，三通道数据等价于三步相移，包裹相位按下式求得：")
formula(doc, "Φ = arctan[ √3 · ( I'_1 − I'_2 ) / ( 2 I'_0 − I'_1 − I'_2 ) ]", "4")
para(doc, "三组不同频率的包裹相位通过逐级外差合成为绝对相位。任意两级 i、j 的合成波长为：")
formula(doc, "Λ_ij = 1 / | f_i − f_j |", "5")
para(doc, "选频原则：最细频率 f₃ 决定相位精度，最粗频差 |f₁ − f₂| 决定无歧义测量范围，须保证合成波长"
          "覆盖整个测量深度区间。")

heading(doc, "4.5 标定方案", 2)
para(doc, "标定分为光谱标定与几何标定两条线，均采用\"先简后繁\"的两阶段策略，以保证在项目中期即可产出"
          "可演示的样机。")
table(doc, "表 6  标定项目与实施策略",
      ["类别", "项目", "第一阶段（先做）", "第二阶段（后补）"],
      [["光谱", "混合矩阵", "纯色全屏标定 3×3 矩阵", "加入温度补偿"],
       ["光谱", "平场与暗场", "均匀白板校正暗角", "逐通道独立平场"],
       ["光谱", "灰度非线性", "灰度阶梯测曲线并查表补偿", "逐通道 gamma 曲线"],
       ["几何", "相机内参", "棋盘格张氏标定", "逐通道独立内参（补色差）"],
       ["几何", "相位—深度", "10 个 z 位置多项式拟合", "完整双目模型（投影仪视为逆相机）"],
       ["几何", "温漂", "预热 30 min 后标定", "记录温度并建立漂移修正"]],
      [2.2, 3.6, 6.0, 4.8], center_cols=(0,))
para(doc, "相位—深度多项式模型形式简单、实施快，适合在项目前期打通全链路；完整双目模型精度更高、可"
          "推广性更好，作为后期补强。两者不冲突，前者可作为后者的初值。", size=10)

heading(doc, "4.6 系统参数设计", 2)
table(doc, "表 7  系统关键参数",
      ["参数", "取值", "说明"],
      [["工作距", "300～500 mm", "兼顾视场与精度"],
       ["基线", "100～200 mm", "与工作距联动确定三角测量角"],
       ["三角测量角", "20°～25°", "＜15° 灵敏度不足；＞35° 遮挡剧增"],
       ["视场", "约 150 × 120 mm", "配 12～16 mm 镜头"],
       ["投影分辨率", "1280 × 720", "DLP3010 光机"],
       ["相机分辨率", "1440 × 1080", "1.6 MP 全局快门彩色"],
       ["条纹周期（物面）", "1～2 mm", "保证每周期 ≥8 个相机像素"],
       ["曝光时间", "≤1/60 s 且为彩色帧周期整数倍", "保证三个子场完整积分"],
       ["理论深度分辨率", "约 20 µm", "见式（6），取 δφ ≈ 0.1 rad"],
       ["系统精度（目标）", "0.1～0.5 mm", "实际由标定误差主导"]],
      [4.0, 6.0, 6.6], center_cols=(0,))
para(doc, "深度分辨率与相位噪声的关系可近似为：")
formula(doc, "δz ≈ p · δφ / ( 4 π · tan θ )", "6")
para(doc, "式中 p 为物面条纹周期，δφ 为相位噪声，θ 为三角测量角。以 p = 1 mm、δφ = 0.1 rad、θ = 22° "
          "估算，δz ≈ 20 µm，说明理论精度远优于目标值；实际系统的误差主要由标定误差、镜头畸变与色差"
          "主导，这也是表中系统精度取 0.1～0.5 mm 的原因。")

heading(doc, "4.7 算法处理流程", 2)
steps = [
    "采集单帧彩色条纹图，读取原始 RAW 或无损格式数据（禁止使用有损压缩）。",
    "扣减环境光本底（关投影采集一帧作为本底）。",
    "平场校正与暗角补偿。",
    "按混合矩阵 M 解混，分离三个光谱通道。",
    "逐通道估计局部直流项，计算反射率比并归一化。",
    "通道可用性判定，不可用时降级并标记。",
    "三通道分别解算包裹相位。",
    "多频外差合成为绝对相位。",
    "按相位—深度模型重建三维点，生成点云。",
    "输出反射率谱特征，可选做材质分类。",
    "点云滤波、置信度标记与可视化。",
]
for i, s in enumerate(steps, 1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Pt(24)
    pf.first_line_indent = Pt(-24)
    pf.space_before = Pt(0)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.45
    r = p.add_run("步骤 %2d  " % i)
    set_run(r, size=10, bold=True, cn=HEAD_CN)
    r2 = p.add_run(s)
    set_run(r2, size=10)

# ---------------- 五、创新点 ----------------
heading(doc, "五、关键创新点", 1)
para(doc, "1. 单帧三频绝对相位重建。一次相机曝光内获得三个空间频率的包裹相位，绝对相位重建所需帧数由"
          "传统方案的 6～12 帧降至 1 帧，为动态测量提供前提。")
para(doc, "2. 基于局部直流项的光谱反射率解耦。仅利用单帧数据自身估计逐像素反射率比，将物体颜色从条纹"
          "调制中分离，彩色表面相位误差由约 0.3 rad 降至 0.05 rad 以下，且不增加任何采集帧数或硬件。")
para(doc, "3. 几何与光谱的同源复用。解耦过程天然输出逐像素三波段反射率比，与三维点云逐点对齐，为材质"
          "区分、缺陷判别提供与几何严格同源的辅助信息。")
para(doc, "4.（后续工作）色散型同步照明结构。以棱镜或光栅等色散元件使单一图案在不同波长上形成不同空间"
          "频率，从而消除场序子场的时间差，实现严格同时采集。该部分需先经仿真验证色散量是否足以支撑"
          "外差去包裹，再进入实施。", size=10)

# ---------------- 六、指标与验收 ----------------
heading(doc, "六、技术指标与验收方法", 1)
para(doc, "所有指标均需给出可复现的验证方法与独立真值来源，避免\"自证\"。")
table(doc, "表 8  指标验收方法",
      ["指标", "目标值", "验证方法", "真值来源"],
      [["单帧帧率", "≥30 fps", "连续采集 1000 帧计时", "系统时钟"],
       ["深度 RMSE（单帧）", "≤0.5 mm", "标准球面拟合残差", "检定证书"],
       ["深度 RMSE（多帧）", "≤0.2 mm", "同上", "检定证书"],
       ["平面度残差", "≤0.2 mm", "对平板点云拟合平面", "平板自身平面度"],
       ["台阶高度", "误差 ≤5%", "量块叠台阶，比对高度差", "量块标称值"],
       ["彩色相位误差", "≤0.05 rad", "8～10 种色卡，对比白板基准", "白板基准相位"],
       ["相对改善倍数", "≥5 倍", "同硬件仅更换算法", "对照实验"],
       ["点云完整率", "≥90%", "转台目标，统计有效点占比", "人工标注"],
       ["整机成本", "≤8 000 元", "BOM 与采购发票核算", "采购凭证"]],
      [3.4, 2.8, 6.6, 3.8], center_cols=(1,))

# ---------------- 七、硬件与预算 ----------------
heading(doc, "七、硬件方案与预算", 1)
para(doc, "按\"全采购、无外借\"口径编制，价格为 2026 年电商与二手平台参考价，实际以下单为准。")
table(doc, "表 9  硬件清单与预算",
      ["序", "类别", "规格", "单价", "小计"],
      [["1", "投影光机", "DLP3010（1280×720，RGB 三 LED）+ HDMI 驱动板", "1 000", "1 000"],
       ["2", "工业相机", "1440×1080，全局快门，彩色，USB3", "1 300", "1 300"],
       ["3", "镜头", "C 口 12 mm，6 MP 低畸变", "700", "700"],
       ["4", "结构件", "铝底板 500×400×12 mm + 2020 型材 + 角件", "550", "550"],
       ["5", "标定板", "陶瓷棋盘格 12×9，方格 10 mm", "350", "350"],
       ["6", "位姿台", "手动 XY 平移台 + 旋转台", "450", "450"],
       ["7", "真值件", "量块套装或 Φ25 陶瓷标准球", "400", "400"],
       ["8", "光谱模块", "色散棱镜 + 高显色白光 LED + 准直镜 + 光栅", "600", "600"],
       ["9", "对比基线", "二手深度相机（RealSense／Orbbec 级）", "900", "900"],
       ["10", "杂项", "电源、带锁 USB3 线、遮光材料、风扇、紧固件", "300", "300"],
       ["—", "合计", "约 6 550 元，含 10% 机动约 7 200 元", "—", "6 550"]],
      [1.0, 2.8, 8.2, 2.2, 2.4], center_cols=(0, 3, 4))
para(doc, "采购策略：第 1～3 项与第 10 项为首批（约 3 000 元），到货并跑通\"投条纹—解相位—出点云\""
          "链路后再采购其余项目。第 8 项为加分模块，须先完成仿真验证再下单。第 9 项用于工程对比，"
          "是申报材料中性价比最高的一笔支出。", size=10)

# ---------------- 八、实施计划 ----------------
heading(doc, "八、实施计划", 1)
plan = [
    ("第 1 周", "首批采购；同步用 Python 完成算法链仿真（合成三通道条纹→解混→相位→外差→深度）", "仿真脚本与精度上限估计"),
    ("第 2 周", "到货验收（附录 A 五步测试）；搭建光路与机械结构", "验收记录、光路照片"),
    ("第 3 周", "条纹采集；gamma 预校正；平场与暗场校正", "条纹图库、校正曲线"),
    ("第 4 周", "三步相移与解包裹；获得首张深度图", "深度图、中间结果"),
    ("第 5 周", "相位—深度标定（多项式模型）；生成首份点云", "标定参数、点云"),
    ("第 6 周", "精度实验：平面度、量块台阶、标准球", "精度报告"),
    ("第 7 周", "光谱混合矩阵标定；平场逐通道化", "3×3 矩阵、标定不确定度"),
    ("第 8 周", "反射率解耦实现；彩色表面鲁棒性对比实验", "对照实验数据（核心）"),
    ("第 9 周", "通道降级策略；动态场景实验；帧率测试", "动态点云、帧率曲线"),
    ("第 10 周", "与商用基线相机对比；一体化结构装配", "对比报告、样机"),
    ("第 11 周", "色散模块仿真与（可选）实验；补做缺失实验", "仿真结论"),
    ("第 12 周", "整理文档、演示视频、专利申请稿、竞赛材料", "全套交付物"),
]
table(doc, "表 10  12 周实施计划",
      ["周次", "工作内容", "交付物"],
      [[a, b, c] for a, b, c in plan],
      [2.2, 9.0, 5.4], center_cols=(0,))

# ---------------- 九、风险 ----------------
heading(doc, "九、风险分析与应对", 1)
table(doc, "表 11  主要风险与应对",
      ["风险", "概率", "影响", "应对措施"],
      [["投影光机不能独立控制三色或不能调焦", "中", "高", "下单前确认 HDMI 彩色输入与可调焦；否则改购迷你 LED 投影整机"],
       ["场序子场时间差导致动态误差超预期", "高", "中", "限定适用速度范围；给出误差—速度曲线；色散模块作为升级路径"],
       ["深色或纯色物体解耦失效", "中", "高", "通道可用性判定与降级；必要时多曝光合成"],
       ["标定精度不达标", "中", "高", "多项式模型升级为完整双目模型；增加标定位姿数量"],
       ["色散量不足以支撑外差", "高", "低", "先仿真后实施；不成立则降级为后续工作，不影响主线"],
       ["高反光金属表面饱和", "中", "中", "增加交叉偏振；或采用高动态范围多曝光"],
       ["项目周期超期", "中", "高", "优先保证主线（第 1～10 周），第 11 周内容可裁剪"]],
      [5.4, 1.8, 1.8, 7.6], center_cols=(1, 2))

# ---------------- 十、成果规划 ----------------
heading(doc, "十、成果规划", 1)

heading(doc, "10.1 知识产权", 2)
para(doc, "关键约束：中国专利法规定的 6 个月宽限期仅覆盖中国政府主办或承认的国际展览会首次展出、规定"
          "的学术会议首次发表、以及他人未经同意的泄露三种情形。普通期刊论文、预印本、学位论文均不在"
          "宽限期内，一旦公开即破坏新颖性。因此必须严格遵循\"先申请、后公开\"的顺序。")
para(doc, "建议采取\"一案两报\"：发明专利申请覆盖方法类创新（局部直流项解耦方法、通道可用性降级策略），"
          "实用新型专利申请覆盖结构类创新（色散型同步照明模块）。二者同日申请，实用新型约 6～10 个月"
          "可授权，发明进入实质审查后约 1.5～3 年授权，发明授权时放弃实用新型。同期登记软件著作权。")
table(doc, "表 12  知识产权时间线",
      ["阶段", "动作", "时间", "备注"],
      [["0", "科技查新（学校查新站）", "2～4 周", "确认创新点未被占，成本约 500～1 500 元"],
       ["1", "发明专利 + 实用新型同日申请", "1 个月内", "取得受理号，成本约 3 000～6 000 元"],
       ["2", "软件著作权登记", "递交后 1～2 个月", "上位机软件，成本数百元"],
       ["3", "参赛与公开展示", "第 12 周后", "此时已有受理号，公开不影响新颖性"],
       ["4", "论文投稿", "参赛后", "避免破坏新颖性"]],
      [1.4, 5.6, 3.4, 6.2], center_cols=(0, 2))

heading(doc, "10.2 论文规划", 2)
para(doc, "按\"保底 + 冲刺\"两条线推进：保底投中文核心或 EI 期刊（如《光学学报》《光学精密工程》），"
          "周期短、评审对国内学生友好；同一工作扩写后冲刺中科院二区期刊（Measurement、IEEE TIM 较为"
          "匹配，二者重视实验完整性与测量不确定度分析）。若色散模块成立并给出定量优势，可考虑 Optics "
          "and Lasers in Engineering 或 Optics Express。")
para(doc, "需清醒认识：本项目的概念层创新有限，二区能否命中的关键不在想法，而在误差模型的完整性与对比"
          "实验的严谨程度。若仅做到\"能测\"，三区或中文 EI 是现实目标。", size=10)

heading(doc, "10.3 竞赛材料", 2)
bullet(doc, "实物样机一台，可现场演示实时点云重建。")
bullet(doc, "演示视频：原理动画、实时重建、彩色物体对比、与商用基线相机同场景对比。")
bullet(doc, "技术报告：含精度实验原始数据与点云文件。")
bullet(doc, "查新报告、专利受理通知书、软件著作权证书。")

# ---------------- 十一、分工 ----------------
heading(doc, "十一、团队分工建议", 1)
table(doc, "表 13  团队分工",
      ["角色", "职责", "能力要求"],
      [["光学与硬件", "光路设计、器件选型、结构搭建、标定板与真值件管理", "几何光学、机械装配"],
       ["算法", "解混、解耦、相位、外差、点云重建", "Python/OpenCV、信号处理"],
       ["软件与集成", "采集程序、实时界面、数据管理、一键复现脚本", "C++/Python、GUI、版本管理"],
       ["实验与文档", "实验设计、数据记录、精度统计、报告与视频", "实验设计、科技写作"]],
      [3.2, 8.2, 5.2], center_cols=(0,))

# ---------------- 附录 ----------------
heading(doc, "附录 A  采购到货验收测试", 1)
para(doc, "到货当天完成以下五项，可一次性排除大部分致命问题。任何一项不通过，先解决问题再继续采购。")
tests = [
    ("A1", "色彩范围检查", "投纯白全屏，相机拍摄，检查三通道直方图是否接近 255 且无裁切。", "显卡设为全范围 RGB 0–255；关闭投影仪自动对比"),
    ("A2", "Bayer 顺序验证", "拍摄纯红纸，确认红色通道响应最强。", "若红蓝互换，修正解拜耳参数"),
    ("A3", "串扰矩阵初测", "依次投纯 R／G／B 全屏，记录三通道响应。", "得到 3×3 矩阵，检查非对角项是否过大"),
    ("A4", "灰度线性度", "投 0～255 灰度阶梯，绘制输入—输出曲线。", "非线性则做 gamma 查表补偿"),
    ("A5", "同步与闪烁", "投正弦条纹连拍 30 帧，检查通道比是否稳定。", "不稳定则检查曝光与投影场频同步"),
]
table(doc, "表 A-1  到货验收测试",
      ["编号", "项目", "做法", "判据与处置"],
      [[a, b, c, d] for a, b, c, d in tests],
      [1.4, 3.0, 6.4, 5.8], center_cols=(0,))

heading(doc, "附录 B  关键参数取值依据", 1)
para(doc, "三角测量角取 20°～25°：角度过小则深度灵敏度不足，同样的相位噪声会放大为更大的深度误差；"
          "角度过大则投影与成像的公共可见区域急剧缩小，遮挡阴影显著增加。")
para(doc, "条纹周期取 1～2 mm 且每周期不少于 8 个相机像素：低于 6 个像素时相位解算迅速退化，8～10 个"
          "像素是工程上的稳妥区间。")
para(doc, "曝光取彩色帧周期整数倍：DLP 的灰度由脉宽调制合成，曝光短于一个调制周期会引入非线性与条带。")
para(doc, "直流窗口大于条纹周期：窗口内需覆盖至少一个完整周期，否则均值中残留条纹分量，反射率比估计"
          "失真；窗口增大则以空间分辨率为代价，边缘处尤为明显。")

heading(doc, "附录 C  术语表", 1)
table(doc, "表 C-1  术语对照",
      ["术语", "含义"],
      [["FPP", "Fringe Projection Profilometry，条纹投影轮廓术"],
       ["包裹相位", "由反正切求得、被限制在单个条纹周期内的相位"],
       ["绝对相位", "经多频外差展开、与深度唯一对应的相位"],
       ["合成波长", "两频率之差对应的等效长周期，决定无歧义测量范围"],
       ["场序", "单 DMD 分时显示三色的工作方式，子场间隔约 1.85 ms"],
       ["光谱解混", "由混合矩阵反解各光谱通道真实强度的过程"],
       ["直流项", "条纹图中的均值分量，与反射率成正比、与相位无关"]],
      [3.6, 13.0], center_cols=(0,))

doc.save(OUT)

# 简单校验
d2 = Document(OUT)
heads = [p.text for p in d2.paragraphs if p.style.name.startswith("Heading")]
print("saved:", OUT)
print("size:", os.path.getsize(OUT))
print("paragraphs:", len(d2.paragraphs), "tables:", len(d2.tables))
print("headings:", len(heads))
for h in heads:
    print("  -", h)
