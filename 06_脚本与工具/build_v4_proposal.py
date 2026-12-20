# -*- coding: utf-8 -*-
"""build_v4_proposal.py — 生成 V4 正式技术方案 Word 文档 (.docx)。

严格遵守全局文档排版规范：
- A4 页面，四边页边距 20 mm
- 规范页眉与居中页码页脚（首页不同）
- 微软雅黑（中文）+ Segoe UI（英文/数字）+ Consolas/宋体（等宽架构图）
- H1–H4 层级清晰，标准学术黑白三线表（无竖线、无内横线、无底纹）
- 所有数学符号与单位采用规范 Unicode，零原始 LaTeX/Markdown 残留
"""
import os
from docx import Document
from docx.shared import Pt, Mm, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT_DIR = r"E:\比赛\挑战杯\01_技术方案_V4"
FIG_DIR = os.path.join(OUT_DIR, "配图")
DOCX_PATH = os.path.join(
    OUT_DIR,
    "技术方案_V4_紧凑单环窄带匀光与共轭微网格主被动混合色差超景深三维显微镜.docx",
)

BLACK = RGBColor(0x1A, 0x1A, 0x1A)
NAVY = RGBColor(0x1F, 0x38, 0x64)
DARK_GREY = RGBColor(0x44, 0x44, 0x44)
MID_GREY = RGBColor(0x66, 0x66, 0x66)

CN_FONT = "微软雅黑"
EN_FONT = "Segoe UI"
MONO_CN = "宋体"
MONO_EN = "Consolas"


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
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr")
        pPr.append(pBdr)
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), sz)
    b.set(qn("w:space"), space)
    b.set(qn("w:color"), color)
    pBdr.append(b)


def add_p_border_left(p, color="1F3864", sz="18", space="8"):
    pPr = p._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr")
        pPr.append(pBdr)
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), sz)
    left.set(qn("w:space"), space)
    left.set(qn("w:color"), color)
    pBdr.append(left)


def add_field(p, field_name, size=8.5, color=MID_GREY):
    r_begin = p.add_run()
    set_run_font(r_begin, size=size, color=color)
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fld1)

    r_instr = p.add_run()
    set_run_font(r_instr, size=size, color=color)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field_name} "
    r_instr._r.append(instr)

    r_sep = p.add_run()
    set_run_font(r_sep, size=size, color=color)
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld2)

    r_val = p.add_run("1")
    set_run_font(r_val, size=size, color=color)

    r_end = p.add_run()
    set_run_font(r_end, size=size, color=color)
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld3)


def set_cell_borders(cell, top=None, bottom=None, left=None, right=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = tcBorders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            tcBorders.append(el)
        if spec is None:
            el.set(qn("w:val"), "none")
        else:
            sz, color = spec
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)


def set_cell_margins(cell, top=70, bottom=70, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.find(qn("w:tcMar"))
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for edge, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = tcMar.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            tcMar.append(el)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")


def set_cell_valign(cell, val="center"):
    tcPr = cell._tc.get_or_add_tcPr()
    va = OxmlElement("w:vAlign")
    va.set(qn("w:val"), val)
    tcPr.append(va)


def set_table_borders_none(table):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    tb = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        tb.append(el)
    tblPr.append(tb)


def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def repeat_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


class V4DocBuilder:
    def __init__(self):
        self.doc = Document()
        self._setup_page()

    def _setup_page(self):
        sec = self.doc.sections[0]
        sec.page_width = Mm(210)
        sec.page_height = Mm(297)
        sec.top_margin = Mm(20)
        sec.bottom_margin = Mm(20)
        sec.left_margin = Mm(20)
        sec.right_margin = Mm(20)
        sec.header_distance = Mm(10)
        sec.footer_distance = Mm(10)
        sec.different_first_page_header_footer = True

        # 正文页眉
        hp = sec.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hp.paragraph_format.space_after = Pt(4)
        hr = hp.add_run("技术方案 V4.0  |  紧凑单环窄带匀光与共轭微网格主被动混合色差超景深三维显微镜")
        set_run_font(hr, size=8.5, color=MID_GREY)
        add_p_border_bottom(hp, color="888888", sz="4", space="2")

        # 正文页脚居中页码
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr1 = fp.add_run("第 ")
        set_run_font(fr1, size=8.5, color=MID_GREY)
        add_field(fp, "PAGE", size=8.5, color=MID_GREY)
        fr2 = fp.add_run(" 页 / 共 ")
        set_run_font(fr2, size=8.5, color=MID_GREY)
        add_field(fp, "NUMPAGES", size=8.5, color=MID_GREY)
        fr3 = fp.add_run(" 页")
        set_run_font(fr3, size=8.5, color=MID_GREY)

        # 默认 Normal 样式
        normal = self.doc.styles["Normal"]
        normal.font.name = EN_FONT
        normal.font.size = Pt(10.0)
        normal._element.rPr.rFonts.set(qn("w:eastAsia"), CN_FONT)

    def h1(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        set_run_font(r, size=14.5, bold=True, color=NAVY)
        add_p_border_bottom(p, color="1F3864", sz="10", space="3")
        return p

    def h2(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        set_run_font(r, size=12.0, bold=True, color=NAVY)
        return p

    def h3(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(7)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        set_run_font(r, size=10.5, bold=True, color=BLACK)
        return p

    def body(self, text, space_after=4.5, bold_prefix=None):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.28
        p.paragraph_format.space_after = Pt(space_after)
        if bold_prefix:
            rb = p.add_run(bold_prefix)
            set_run_font(rb, size=9.8, bold=True, color=BLACK)
        r = p.add_run(text)
        set_run_font(r, size=9.8, color=BLACK)
        return p

    def bullet(self, text, bold_prefix=None):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.32)
        p.paragraph_format.line_spacing = 1.24
        p.paragraph_format.space_after = Pt(2.8)
        dot = p.add_run("• ")
        set_run_font(dot, size=9.8, bold=True, color=NAVY)
        if bold_prefix:
            rb = p.add_run(bold_prefix)
            set_run_font(rb, size=9.8, bold=True, color=BLACK)
        r = p.add_run(text)
        set_run_font(r, size=9.8, color=BLACK)
        return p

    def callout(self, title, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.35)
        p.paragraph_format.right_indent = Cm(0.25)
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.25
        add_p_border_left(p, color="1F3864", sz="16", space="7")
        rt = p.add_run(title + "：")
        set_run_font(rt, size=9.6, bold=True, color=NAVY)
        r = p.add_run(text)
        set_run_font(r, size=9.6, color=DARK_GREY)
        return p

    def mono_block(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.4)
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        add_p_border_left(p, color="666666", sz="8", space="6")
        r = p.add_run(text)
        set_run_font(r, cn=MONO_CN, en=MONO_EN, size=8.3, color=BLACK)
        return p

    def three_line_table(self, caption, headers, rows, col_widths_cm=None, aligns=None, font_size=8.6):
        if caption:
            cp = self.doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_before = Pt(6)
            cp.paragraph_format.space_after = Pt(3)
            cp.paragraph_format.keep_with_next = True
            cr = cp.add_run(caption)
            set_run_font(cr, size=9.2, bold=True, color=BLACK)

        tbl = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_table_borders_none(tbl)

        # 表头
        hdr_row = tbl.rows[0]
        repeat_header_row(hdr_row)
        prevent_row_split(hdr_row)
        for j, h in enumerate(headers):
            c = hdr_row.cells[j]
            set_cell_borders(c, top=(12, "000000"), bottom=(6, "000000"))
            set_cell_margins(c, top=75, bottom=75, left=60, right=60)
            set_cell_valign(c, "center")
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(h)
            set_run_font(r, size=font_size, bold=True, color=BLACK)
            if col_widths_cm:
                c.width = Cm(col_widths_cm[j])

        # 数据行
        for i, row_data in enumerate(rows):
            tr = tbl.rows[i + 1]
            prevent_row_split(tr)
            is_last = (i == len(rows) - 1)
            for j, val in enumerate(row_data):
                c = tr.cells[j]
                set_cell_borders(c, bottom=(12, "000000") if is_last else None)
                set_cell_margins(c, top=58, bottom=58, left=60, right=60)
                set_cell_valign(c, "center")
                p = c.paragraphs[0]
                if aligns and j < len(aligns):
                    p.alignment = aligns[j]
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.15
                r = p.add_run(str(val))
                set_run_font(r, size=font_size, color=BLACK)
                if col_widths_cm:
                    c.width = Cm(col_widths_cm[j])

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(3)
        return tbl

    def figure(self, filename, caption, width_cm=16.0):
        path = os.path.join(FIG_DIR, filename)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing figure: {path}")
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(path, width=Cm(width_cm))

        cp = self.doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(1)
        cp.paragraph_format.space_after = Pt(6)
        cr = cp.add_run(caption)
        set_run_font(cr, size=8.6, color=DARK_GREY)

    def page_break(self):
        p = self.doc.add_paragraph()
        p.add_run().add_break(WD_BREAK.PAGE)

    def build_cover(self):
        for _ in range(4):
            self.doc.add_paragraph()

        p_tag = self.doc.add_paragraph()
        p_tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_tag = p_tag.add_run("第二十届“挑战杯”全国大学生课外学术科技作品竞赛  |  技术方案主文档")
        set_run_font(r_tag, size=10.5, bold=True, color=MID_GREY)

        p_line = self.doc.add_paragraph()
        p_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_line.paragraph_format.space_after = Pt(18)
        add_p_border_bottom(p_line, color="1F3864", sz="18", space="6")

        p_t1 = self.doc.add_paragraph()
        p_t1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_t1.paragraph_format.space_before = Pt(12)
        p_t1.paragraph_format.space_after = Pt(8)
        r_t1 = p_t1.add_run("紧凑单环窄带匀光与共轭微网格\n主被动混合色差超景深三维显微镜")
        set_run_font(r_t1, size=22.0, bold=True, color=NAVY)

        p_sub = self.doc.add_paragraph()
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sub.paragraph_format.space_after = Pt(28)
        r_sub = p_sub.add_run("技术方案 V4.0（实拍诊断闭环 · 光源改版评审 · 主被动混合定型）")
        set_run_font(r_sub, size=12.5, color=DARK_GREY)

        # 元信息三线表
        meta_rows = [
            ["文档编号", "CQU-TANLY-TECH-V4.0"],
            ["编制日期", "2026 年 12 月 20 日"],
            ["光学核心", "19.6× / NA 0.44 轴向色差物镜（199.08 µm 色焦移）+ 1× VIS–NIR 同轴镜筒"],
            ["图像传感器", "ToupTek G3M662M（Sony IMX662，2.9 µm，1920×1080 / 960×960 ROI）"],
            ["光源架构", "V4 紧凑单环窄带 180° 对置方案 + 6.0×50.0 mm 正六角石英棒防损耦合"],
            ["测深体制", "主被动混合（被动多频段 DoG + V3.1 共轭黑铬微网格双程 |OTF|² 选通）"],
            ["依据来源", "FX2000 实测光谱、2026-12-20 相机 FITS 实拍、V4A–V4E 光源改版与双专利定型稿"],
        ]
        self.three_line_table(
            caption=None,
            headers=["项目", "规格与说明"],
            rows=meta_rows,
            col_widths_cm=[3.8, 12.6],
            aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=9.2,
        )

        self.doc.add_paragraph()
        self.callout(
            "V4 核心结论摘要",
            "基于 2026-12-20 真实相机 FITS 实拍与 FX2000 光谱实测，团队定位了旧版双环灯板的三大根因："
            "（1）CH5（FWHM 92.4 nm）/ CH6（FWHM 66.7 nm）系荧光粉转换超宽光谱且含 11.8%–14.9% 蓝光漏峰，"
            "引发轴向涂抹与径向羽状光；（2）内环 R = 2.35 mm 直通石英棒导致 CH5/CH6 曝光缩短 11–13 倍并产生 19.4%–36.8% 过曝白斑；"
            "（3）CH4 断路及 16:9 满幅超出像圆。经对 V4A–V4E 改版谱系的量化评审，V4 否定过度撑大腔体（R = 16.2 mm，光效暴跌 5–6 倍）的 V4E 方案，"
            "确立“三阶段最小风险落地路线”与“2020×14 紧凑单环双层白油 FR-4（R = 6.5–8.0 mm）+ 棒尾低角度扩散片 + 共轭微网格主被动混合”终版架构。"
        )
        self.page_break()

    def build_ch1(self):
        self.h1("第 1 章  版本演进总览与 V4 顶层设计目标")
        self.body(
            "本系统面向半导体芯片键合球、微纳台阶及厚层生物涂片等高速三维显微检测场景，依托轴向色差物镜将"
            " 450–650 nm 可见光波长线性/准线性映射为 199.08 µm 连续焦面位移，在不引入任何机械 Z 向扫焦机构的前提下，"
            "通过七波段分时照明实现大景深清晰成像（EDOF）与微米至亚微米级三维形貌重建。"
        )
        self.h2("1.1 从 V3.0 → V3.1 → V4.0 的演进脉络")
        self.bullet("将相机升级为 ToupTek G3M662M（IMX662 STARVIS 2，960×960 ROI 下物方像元 0.148 µm/px），确立 1× VIS–NIR（400–1500 nm，50:50）同轴镜筒与 6.0×50.0 mm 正六角石英棒防损匀光耦合结构，并完成实用新型专利申报书定稿。", bold_prefix="V3.0 基线（被动七色明场）：")
        self.bullet("针对无纹理光滑硅片/金属焊盘被动离焦测距（DFD）失明问题，提出在同轴照明共轭面嵌入 45° 旋转低反黑铬二维正交微网格（周期 P_sample = 2.8 µm），形成双程 |OTF|² 准共焦选通；闭环仿真显示光滑台阶单帧 MAE = 1.37 µm、覆盖率 > 95%、去网格 EDOF PSNR = 36.06 dB。", bold_prefix="V3.1 升级（共轭微网格主动测深）：")
        self.bullet("全面吸纳 2026-12-20 FX2000 实测光谱、G3M662M 实拍 FITS 与视频异常诊断、V4A–V4E 单环防漏光光源改版评审以及发明专利系统方法定型成果，打通“窄带紧凑匀光光源 + 防损 6×50 光机 + 主被动混合测深 + 实拍增强重建软件”全链路工程闭环。", bold_prefix="V4.0 定型（实拍闭环与紧凑单环终版）：")

        self.three_line_table(
            caption="表 1-1  V3.0 / V3.1 / V4.0 核心技术特征与工程状态对比",
            headers=["维度", "V3.0（被动明场）", "V3.1（主动微网格）", "V4.0（本方案终版）"],
            rows=[
                ["光源拓扑", "16 颗 2020 双环（内 R=2.35 / 外 R=5.65）", "沿用 V3.0 双环基板", "三阶段演进至 14 颗 2020 紧凑单环（R=6.5–8.0 mm）"],
                ["CH5/CH6 光谱", "荧光粉宽谱 PC-Lime / PC-Amber", "理论宽带假设", "实测实锤后强制改用窄带真芯片或窄带滤光片"],
                ["扩散片位置", "无扩散片 / 仅靠六角棒", "建议微网格配套", "置于 Φ6 mm 棒尾（10°–20°），单次穿膜消万花筒"],
                ["测深机理", "被动单程明场 DFD（无纹理失效）", "双程 |OTF|² 共轭微网格", "主被动双模（Φ7.85 mm 端帽 5 s 快换）"],
                ["重建软件", "v2（支持 6/7 通道仿真与图集）", "频域解调仿真脚本", "v3_实拍版.exe（原生 FITS + 过曝屏蔽 + 平场）"],
                ["硬件验证状态", "已加工装配，完成首轮实拍", "闭环物理仿真通过", "完成实拍归因与 V4A–V4E 评审，进入最小风险迭代"],
            ],
            col_widths_cm=[2.6, 4.4, 4.4, 5.0],
            aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=8.1,
        )

    def build_ch2(self):
        self.h1("第 2 章  2026-12-20 实拍与光谱实测诊断复盘")
        self.body(
            "2026 年 12 月 20 日，团队完成了首轮整机上电实拍测试，采集了海洋光学/复享 FX2000 光谱仪数据（CH1/2/3/5/6/7，CH4 断路缺失）、"
            "两组 G3M662M 原始 FITS 图像（001 显微表面与 002 芯片金丝键合球）、4 段芯片切灯视频及 5 张羽状光屏摄。"
            "实测数据完整暴露并定位了旧版双环灯板的三大物理问题。"
        )

        self.h2("2.1 FX2000 实测光谱数据解析（超宽谱实锤）")
        self.three_line_table(
            caption="表 2-1  FX2000 实测 6 通道 LED 光谱特征与物镜轴向焦深展宽",
            headers=["通道", "峰值波长 (nm)", "质心波长 (nm)", "FWHM (nm)", "10% 宽度 (nm)", "轴向展宽 (FWHM/10%)", "诊断结论"],
            rows=[
                ["CH1", "447.8", "449.1", "17.7", "425–474 (48)", "30.5 / 78.5 µm", "窄带正常（偏短 ~10 nm）"],
                ["CH2", "467.4", "469.4", "21.2", "442–497 (55)", "30.5 / 82.3 µm", "窄带正常（偏短 ~10 nm）"],
                ["CH3", "501.2", "504.7", "28.8", "470–546 (76)", "36.3 / 92.4 µm", "窄带正常"],
                ["CH4", "—", "—", "—", "—", "—", "虚焊断路（黑帧）"],
                ["CH5", "555.5", "562.5", "92.4", "444–666 (222)", "85.6 / 216.9 µm", "荧光粉超宽带（14.9% 蓝峰）"],
                ["CH6", "584.8", "593.2", "66.7", "450–679 (229)", "50.6 / 212.9 µm", "荧光粉超宽带（11.8% 蓝峰）"],
                ["CH7", "636.4", "601.2*", "40.1", "442–677*", "20.1 µm / —", "630+660 双芯片（混入约 10% 白光）"],
            ],
            col_widths_cm=[1.3, 2.0, 2.0, 1.8, 2.6, 2.8, 3.9],
            aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                    WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=7.9,
        )
        self.body(
            "CH5（PC-Lime）与 CH6（PC-Amber）均属于蓝光芯片泵浦荧光粉转换型 LED：半高宽分别是 CH1 的 5.2 倍和 3.8 倍，"
            "10% 能量覆盖超过 220 nm，且保留 11.8%–14.9% 的 450 nm 蓝光漏峰。叠加色散物镜约 1 µm/nm 的轴向色散率，"
            "单帧曝光内焦面被轴向抹开 ±30–50 µm；在约 3% 径向横向色差作用下，全画幅边缘同一物点被沿径向连续拉伸 15–30 px，"
            "直接形成肉眼可见的放射状羽状光与整体白雾感。"
        )
        self.figure(
            "fig_v3_2_led_spectrum_analysis.png",
            "图 2-1  FX2000 实测 LED 光谱曲线与轴向/径向色差展宽分析（来源：2026-12-20 实测数据）",
            width_cm=16.2,
        )

        self.h2("2.2 功率标定与旧板内环直通光异常诊断")
        self.three_line_table(
            caption="表 2-2  旧版双环灯板物镜端 0.60 mW 标定参数与实拍异常对照",
            headers=["通道", "灯板位置", "实测压降 (V)", "标定电流 (mA)", "物镜光功率 (mW)", "实拍 002 曝光 (ms)", "实拍状态与均匀性"],
            rows=[
                ["CH1", "外环 R=5.65", "5.65", "235", "0.605", "2.10–2.28", "正常，饱和 0.0%，Qmax/min 1.18–1.31"],
                ["CH2", "外环 R=5.65", "5.89", "400", "0.601", "2.10–2.28", "正常，饱和 0.0%，Qmax/min 1.18–1.31"],
                ["CH3", "外环 R=5.65", "6.11", "550", "0.601", "2.10–2.28", "正常，饱和 0.0%，Qmax/min 1.18–1.31"],
                ["CH4", "外环 R=5.65", "6.01*", "440*", "0.597*", "黑帧", "虚焊断路（飙至 8 V，电流 0），无测试点"],
                ["CH5", "内环 R=2.35", "5.43", "43", "0.603", "0.161", "严重爆白 19.4%–36.8%，偏右 Qmax/min 1.84–2.25"],
                ["CH6", "内环 R=2.35", "5.50", "55", "0.605", "0.195", "严重爆白 19.4%–36.8%，偏左下 Qmax/min 1.90–2.10"],
                ["CH7", "外环 4 颗对称", "7.84", "290", "0.606", "—", "最锐利（饱和 1.2%），自动选为配准锚点"],
            ],
            col_widths_cm=[1.2, 2.2, 1.9, 2.0, 2.2, 2.2, 4.7],
            aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                    WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=7.9,
        )
        self.body(
            "注：CH4 表中数值为虚焊失效前实测记录。切灯实拍视频证实，虽然各通道在物镜口总功率均标定为 0.60 mW，"
            "但位于内环 R = 2.35 mm 的 CH5/CH6 处于 Φ6 mm 石英棒喉口正上方，0°–15° 小角光不经 PTFE 壁漫反射直接捅入棒内，"
            "导致芯片镜面峰值照度暴增，曝光骤短 11–13 倍仍严重过曝，且亮区随灯珠物理方位呈对角翻转，拉出 dx = -40 px 的视觉漂移。"
        )

        self.h2("2.3 相机画幅与曝光设置问题")
        self.bullet("实拍开启了 1920×1080（或 2×2 Binning 后的 960×540）16:9 满幅，超出物镜 Φ0.2 mm 有效像圆（对应直径约 1352 px / 缩放后 676 px），导致边缘暗角与外圈色差拉丝。", bold_prefix="画幅超限：")
        self.bullet("ToupSky 开启自动曝光且目标灰度高达 220（接近 255 饱和上限），放大了高反金属焊盘与宽谱拖尾眩光；同时按“物镜总功率一致”而非“相机中心白板中位灰度一致”标定各路电流。", bold_prefix="曝光标定失配：")

    def build_ch3(self):
        self.h1("第 3 章  V4 多波长同轴匀光光源系统升级方案")
        self.h2("3.1 单环防漏光改版谱系（V4A–V4E）客观评审")
        self.body(
            "2026-12-20 晚间，团队另一设计分支先后迭代了 V4A（Φ48 mm 紧凑单环样机，2020×12 + 3535/SMB1N-550H×2，R = 9.2 mm）"
            "及 V4B–V4E（Φ56–58.4 mm 削平单面 0 过孔铝基板，3535×14 颗，R = 16.2 mm，保留 PH2.0-8P 原线序与 15 组镜筒干涉校核）。"
            "V4A 与 V4E 对“单环 180° 对置消灭内环直通光”的病因诊断完全正确，但 V4E 为迁就 3535 大封装与单面铝基 0 过孔走线，"
            "过度撑大 PTFE 腔体（入口内径 Φ15.4 mm → Φ38.0 mm，面积扩大 6.1 倍），导致光学通量出现难以接受的断崖下跌。"
        )

        self.three_line_table(
            caption="表 3-1  旧双环 / V4A / V4E / V4 推荐紧凑单环关键指标量化对比",
            headers=["评价维度", "旧双环（内/外环）", "V4A 单环样机", "V4E 单面铝基板", "V4 推荐紧凑单环（定型）"],
            rows=[
                ["灯珠与基板", "2020×16 双环 FR-4", "2020×12+550H×2", "3535×14 单面铝基", "2020×14 双层白油 FR-4"],
                ["灯环半径 R (mm)", "内 2.35 / 外 5.65", "9.2", "16.2", "6.5–8.0（紧凑单环）"],
                ["PTFE 腔入口内径", "Φ15.4 mm", "Φ27.0 mm", "Φ38.0 mm（面积×6.1）", "Φ20–22 mm"],
                ["直达占发射比*", "13.08% / 7.00%", "2.19%", "0.87%", "< 2.0%（消除直通光）"],
                ["总到孔效率*", "40.41% / 35.31%", "13.39%", "7.13%（暴跌 5×）", "22%–28%（估算目标）"],
                ["15° 内有效通量*", "5.94% / 1.56%", "0.67%", "0.34%（暴跌 17×）", "均衡提升 3–4×（vs V4E）"],
                ["漫反射 7 帧耗时**", "~0.34 s（47.9 ms/帧）", "~0.88 s（折算）", "2.0–3.5 s（超标）", "≤ 0.2–0.5 s（配合 ROI）"],
                ["头部外径 / 净距", "Φ48 mm / 5.6 mm", "Φ51 mm", "Φ58.4 mm 削边 / 2.1 mm", "Φ40–44 mm / 充裕"],
                ["工艺与维护", "已装机（缺测试点）", "无钢网、改短线焊", "0.215 mm 净距吃紧", "≥0.30 mm 线距 + 中点测试点"],
            ],
            col_widths_cm=[2.8, 3.2, 2.9, 3.4, 4.1],
            aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                    WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
            font_size=7.9,
        )
        self.body(
            "* 注：射线估算基准为 10 万个朗伯点源、PTFE 壁面反射率 0.95、板面白油反射率 0.78（数据来源：光线估算_无扩散片.csv、喉口估算.csv）。"
            "** 注：漫反射耗时以 001 原生 1920×1080 实拍旧板 CH3 = 47.9 ms 为基准折算（V4E 评审 PDF 中的 8.8 ms 折算基于 960×540 Binning + 高反硅片 002，不可用于漫反射评估）。"
        )

        self.callout(
            "V4E 方案的 5 项主要工程风险（不建议直接整套投板 + CNC）",
            "（1）腔体扩 6.1 倍致到孔率从 35.3% 跌至 7.13%，漫反射曝光飙至 260–450 ms/帧；（2）V4E 所选 CH5（550–555 nm，Vf = 2.6–2.8 V）"
            "与旧板荧光粉 PC-Lime（2.72 V）高度吻合，未先上 FX2000 测谱仍存在宽谱翻车风险；（3）Φ39.1 mm 扩散膜置于腔顶导致反复穿膜损耗，"
            "且无法消除六角棒远场万花筒角结构；（4）单面 0 过孔铝基异网净距压至 0.215 mm，且 CH6/CH7 改为 2 串（4.4–4.8 V）在 12 V 线性驱动下"
            "令 Board2 MOS 管常亮功耗升至 3.6–4.3 W；（5）未纠正相机 960×960 ROI 与白板中位灰度曝光标定。"
        )

        self.figure(
            "fig_v4_lightsource_evolution.png",
            "图 3-1  旧双环、V4A、V4E 与 V4 推荐紧凑单环方案的到孔光效及漫反射 7 帧采集耗时对比",
            width_cm=16.2,
        )
        self.figure(
            "V4A_装配与剖切.png",
            "图 3-2  V4A 单环样机装配与剖切参考（R = 9.2 mm，保留 6×50 六角棒与原镜筒接口）",
            width_cm=11.6,
        )
        self.figure(
            "V4E_装配与剖切.png",
            "图 3-3  V4E 单面 3535 铝基板装配与剖切参考（Φ58.4 mm 削平边避让主镜筒，仅留 2.10 mm 净距）",
            width_cm=11.6,
        )

        self.h2("3.2 V4 三阶段最小风险落地路线")
        self.bullet("ToupSky 切至中心 960×960 ROI（或 480×480 Binning），关闭自动曝光或将目标降至 130–150，按“中心白板灰度一致、芯片不过曝”逐路重设电流/曝光；在现有 6×50 石英棒出光端临时夹持 10°–20° 全息扩散片，零成本验证单侧爆白压平与万花筒消除效果。", bold_prefix="阶段 A（10 分钟，0 成本验证）：")
        self.bullet("仅采购 CH5（550–555 nm）与 CH6（推荐 Lumileds LUXEON C 2020 原厂窄带琥珀 L1C1-AMB1，590 nm）裸灯珠各 2 颗，50–100 mA 下上 FX2000 实测 FWHM 与蓝光漏峰。若棒尾加扩散片后均匀性达标，则只需在旧板上补焊修复 CH4、原焊盘替换窄带 CH6 并解决 CH5 窄带化，无需重做 CNC。", bold_prefix="阶段 B（数十元，光谱排雷与极简修复）：")
        self.bullet("若确认必须彻底根除内环几何差异，采用 2020×14 颗紧凑单环（R = 6.5–8.0 mm）+ 普通双层白油沉金 FR-4（7 路分时平均热耗仅 ~1.5–2 W，背面开窗 + 密集热过孔 + 导热硅胶垫压紧散热盖）+ Φ20–22 mm PTFE 腔 + Φ40–44 mm 紧凑散热盖。线宽/线距轻松 ≥ 0.30 mm，预留每路中点测试点，保持原 PH2.0-8P 线序。", bold_prefix="阶段 C（V4 终版紧凑单环定型）：")

        self.h2("3.3 恒流驱动与固件安全约束")
        self.body(
            "控制与驱动端继续沿用 STM32F103C8T6 + MCP4725（12-bit DAC）+ 74HC4051 八选一模拟开关 + 运放/NMOS 纯直流恒流沉架构，"
            "彻底杜绝 PWM 频闪与 G3M662M 卷帘快门横纹。必须严格落实两项安全约束："
            "（1）样机调试固件一律采用 V4A 验证编译的 100 mA 峰值 / 60 mA 等效平均限流配置（DAC_CODE_MAX = 62，0.5 Ω 采样电阻下约 99.9 mA），"
            "严禁直接沿用旧源码 1000 mA 默认值；（2）若 CH6/CH7 改为 2 串降压结构，须将 Board2 供电从 12 V 下调至 8.5–9.0 V，防止线性 MOS 管过热击穿。"
        )

    def build_ch4(self):
        self.h1("第 4 章  光学核心、防损匀光耦合结构与共轭微网格架构")
        self.h2("4.1 光学核心与相机基准参数")
        self.bullet("放大倍率 19.6×、数值孔径 NA 0.44、工作波段 450–650 nm、轴向色焦移 199.08 µm（-130 µm @ 450 nm，0 @ 550 nm，+69 µm @ 650 nm）、工作距 1.783–1.982 mm、半视场 100 µm、径向横向色差约 3%、RMS 光斑半径 0.11–0.39 µm。", bold_prefix="定制色散物镜：")
        self.bullet("1× VIS–NIR（400–1500 nm，50:50 分束），总长 246.4 mm，中段方体 45×45×84 mm（6×M4 深 6），底部 M26×36T（配 M26→M17 转接环），竖直同轴照明支管偏距 49.9 mm，上阶梯 Φ14.2×7.4 mm + 下盲孔 Φ8.0×30.0 mm（总深 37.4 mm），内置聚光镜，顶部 C 口带防旋顶丝。", bold_prefix="1× 同轴镜筒：")
        self.bullet("Sony IMX662 STARVIS 2 黑白卷帘快门，像元 2.9 µm，1920×1080（12-bit），峰值 QE > 91%，读噪 0.47 e⁻，USB 3.0 接口（无硬件触发口，采用软件帧同步）；设计 960×960 ROI 下物方像元 0.148 µm/px。", bold_prefix="ToupTek G3M662M 相机：")

        self.h2("4.2 6.0×50.0 mm 正六角石英棒防损匀光耦合结构")
        self.body(
            "正六边形截面满足无重叠二维平面镜像密铺，在圆形镜筒插孔内具有高达 82.7% 的面积填充率（较正方形提升 29.9%）。"
            "选用现货 6.00 (0/-0.05) × 50.00 (±0.10) mm 全抛光正六角熔融石英棒（外接圆 Φ6.93 mm，长径比 8.33，角度 120°0′ ± 0°5′）。"
            "经 OpenCASCADE 对 21 组三维布尔求交核验，与原厂 1× 同轴镜筒及内部零件全部 0.00000 mm³ 零干涉。"
        )
        self.three_line_table(
            caption="表 4-1  6.0×50.0 mm 定型版光机结构关键部位实测安全净距（21 组布尔碰撞全 0.00000 mm³）",
            headers=["检查部位", "实测空间包络", "最小安全净距 (mm)", "核验结论"],
            rows=[
                ["顶部散热盖 (Φ48) ↔ 主镜筒圆筒 (Φ40.6)", "X = 25.90 vs X = 20.30", "5.60", "充裕，可容隔热板与风道"],
                ["托盘下沿 (Φ48) ↔ 主镜筒方体 (45×45)", "X = 25.90 vs X = 22.50", "3.40", "零干涉"],
                ["下外抱箍裙套 (Φ36) ↔ 主镜筒方体", "X = 31.90 vs X = 22.50", "9.40", "极其宽敞"],
                ["六角石英棒 (Φ6.93) ↔ 镜筒插孔 (Φ8.00)", "(8.00 - 6.93) / 2", "0.53", "单边空气隙保护全内反射"],
                ["六角棒底端 ↔ 镜筒 37.4 mm 孔底", "Z = -36.80 vs Z = -37.40", "0.60", "防顶伤内置聚光镜"],
                ["02 下裙套 (12 mm) ↔ 镜筒原装顶丝", "下沿停在 -12.0 mm", "3.60", "避开原装顶丝孔"],
            ],
            col_widths_cm=[5.6, 4.2, 2.8, 3.8],
            aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=8.2,
        )
        self.body(
            "机械防损巧思：上下两道抱棒硅胶 O 型圈（外径 9 × 内径 6 × 线径 1.5 mm）仅在正六边形 6 条棱角顶点形成柔性定心接触，"
            "在 6 个光学抛光平面外自然保留 6 处月牙形全内反射保护空气隙，从物理上避免常规金属套筒或涂胶导致的漏光与擦伤。"
            "基于同类光腔架构的 Ansys Zemax 100 万光线追迹表明，棒底总传输率达 87.9%（2.00 lm → 1.758 lm），空间平顶均匀度达 95%–97%。"
        )
        self.figure(
            "图1_全剖面装配结构示意图_V2.png",
            "图 4-1  多波长同轴防损匀光耦合装置全剖面装配结构示意图（6.0×50.0 mm 定型版，国知局专利附图规范）",
            width_cm=11.0,
        )
        self.figure(
            "图4_抱棒O型圈棱角接触与全内反射空气隙剖视图.png",
            "图 4-2  B-B 横截面放大图：硅胶 O 型圈棱角点接触（302）与 6 处月牙形全内反射空气隙（301）",
            width_cm=9.8,
        )

        self.h2("4.3 共轭微网格主被动混合测深模块（V3.1 集成）")
        self.body(
            "针对纯光滑硅片、金属焊盘等无纹理区域被动 DFD 失效的行业痛点，V4 无缝集成 V3.1 共轭微网格主动测深模块。"
            "同一颗 19.6× 色散物镜下行充当投影镜头、上行充当成像镜头，将低反黑铬二维正交网格投影至样品表面再反射回 CMOS，"
            "形成双程 |OTF|² 准共焦轴向选通效应；搭配与非线性色散斜率匹配的 19–48 nm 梯级宽带照明，可填平极窄单色光（1–4 nm）产生的"
            " 13–18 µm 测深死区并抑制离焦旁瓣假峰。"
        )
        self.three_line_table(
            caption="表 4-2  低反黑铬二维正交微网格片与快换端帽关键规格（零改动现有 6×50 CNC 件）",
            headers=["零件", "关键规格参数", "采购 / 加工备注"],
            rows=[
                ["黑铬微网格片（1 片）", "Φ7.20±0.05 mm × 厚 0.50 mm（或 5×5 mm 方片）；低反黑铬 OD ≥ 3.0，反射率 < 10%；占空比 50:50；样品周期 P_sample = 2.8 µm", "严禁买透明相位衍射光栅！周期 P_mask = 2.8 µm × M_ill，需首日 5 分钟实测 M_ill 后下单"],
                ["等厚空白石英片（1 片）", "Φ7.20±0.05 mm × 厚 0.50 mm，K9 或 JGS1 双抛", "与网格片装入另一只端帽，5 s 切换纯明场被动模式"],
                ["棒尾低角度扩散膜", "Φ7.20 mm 圆片，全角 6°–10°（无网格时可用 10°–20°），透过率 ≥ 85%", "抹平六角棒远场角结构，单次穿膜"],
                ["弹性端帽（2 只）", "黑色 POM/PEEK（或高精 SLA 树脂），外径 Φ7.85 mm，总高 6.00 mm，上部 Φ6.95 抱棒孔切 3 条 0.6×3.5 mm 槽，底通光 Φ6.20 mm", "滑配入镜筒 Φ8.00 mm 孔，旋转使网格呈 45° 夹角以避开水平/竖直芯片边缘"],
            ],
            col_widths_cm=[3.2, 7.6, 5.6],
            aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=8.0,
        )
        self.figure(
            "fig_v3_1_optical_principle.png",
            "图 4-3  V3.1 共轭微网格双程色差选通光路与单次 7 帧频域双支路解耦原理",
            width_cm=15.8,
        )
        self.figure(
            "fig_v3_1_feasibility_sim.png",
            "图 4-4  光滑无纹理台阶闭环物理仿真结果（P_sample = 2.8 µm，45° 网格，MAE = 1.37 µm，PSNR = 36.06 dB）",
            width_cm=15.8,
        )

    def build_ch5(self):
        self.h1("第 5 章  V4 算法流水线与实拍重建验证")
        self.h2("5.1 双模式统一重建架构")
        self.body(
            "V4 重建软件已打包为独立可执行程序（七色超景深3D重建_v3_实拍版.exe），原生支持 ToupTek G3M662M 输出的 .fit/.fits 原始矩阵、"
            "6 通道（缺 CH4 自动适配）与 7 通道智能识别，并在 GUI 中预留“实拍增强模式”与“共轭微网格主动测深模式”双开关："
        )
        self.mono_block(
            "输入: 6/7 通道 .fit/.png 图像 + FX2000 实测光谱 S_k(λ) + zemax_axial_curve.csv\n"
            "  ├─ [预处理] 暗场/寄生鬼影扣除 → 黑帧剔除 → 饱和过曝掩膜屏蔽 → 大尺度平场匀光\n"
            "  ├─ [支路 1: 被动实拍增强模式 (v3_实拍版.exe)]\n"
            "  │    平滑 Tenengrad 自动锁定最锐利锚点(CH7) → 掩膜高通配准(修 dy/-40px) →\n"
            "  │    Donoho 2D Haar 噪声底估计 → 波长相关衍射匹配 DoG → Neumann 红黑 SOR 补全\n"
            "  ├─ [支路 2: 主动微网格模式 (V3.1)]\n"
            "  │    2D FFT 定位 45° 载频峰 → 复频域 7 通道中值共模边缘抑制 → 先提包络再做 3% 配准\n"
            "  │    → 双程 |OTF|² 字典反演深度 + 陷波剥离载频还原无网格图\n"
            "  └─ [融合输出] 引导滤波细化权重 → 5 层拉普拉斯金字塔 EDOF → PLY/TIF/PNG/CSV"
        )

        self.h2("5.2 基准量化回归与 2026-12-20 真实 FITS 实拍合成")
        self.three_line_table(
            caption="表 5-1  V4 算法 5 组基准量化回归与 2 组真实相机 FITS 实拍合成结果",
            headers=["测试集", "通道配置", "优化前 (旧 v2)", "优化后 (V4 / V3.1 管线)", "关键改进说明"],
            rows=[
                ["demo_6ch（仿真台阶）", "6 通道", "MAE 25.81 µm / PSNR 14.53 dB", "MAE 10.66 µm / PSNR 20.41 dB", "误差降 58.7%，清晰度 +5.9 dB"],
                ["demo_7ch（仿真台阶）", "7 通道", "MAE 26.12 µm / PSNR 14.39 dB", "MAE 9.02 µm / PSNR 20.56 dB", "误差降 65.5%，清晰度 +6.2 dB"],
                ["chip_6ch（芯片显微）", "6 通道", "MAE 1.51 µm / 覆盖 56.2%", "MAE 1.37 µm / 覆盖 96.0%", "覆盖率提升 +39.8 个百分点"],
                ["cell_6ch（细胞 n=4）", "6 通道", "texMAE 5.58 / valid 9.24 µm", "texMAE 5.20 / valid 7.09 µm", "生物厚样本稳定性显著提升"],
                ["cell_7ch（细胞 n=4）", "7 通道", "texMAE 3.34 / valid 4.79 µm", "texMAE 2.51 / valid 3.71 µm", "全通道重建精度最优"],
                ["002 芯片键合球（实拍）", "CH1/2/3/5/6/7", "过曝渗漏、错位 40 px", "有效覆盖 53.7%，金丝/基板同清", "屏蔽 CH5/CH6 过曝 33.6%/27.6%"],
                ["001 显微表面（实拍）", "CH3/5/6/7", "含黑帧与 CH3 雾底", "有效覆盖 96.1%，划痕锐利对齐", "自动剔除未点亮 1.fit/2.fit"],
            ],
            col_widths_cm=[3.4, 2.0, 3.6, 3.9, 3.5],
            aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                    WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=7.9,
        )
        self.figure(
            "002_芯片键合球_6通道合成_summary.png",
            "图 5-1  2026-12-20 真实相机 002 芯片金丝键合球 6 通道合成总览（有效覆盖率 53.7%，0.2959 µm/px）",
            width_cm=16.0,
        )
        self.figure(
            "001_显微表面_4通道合成_summary.png",
            "图 5-2  2026-12-20 真实相机 001 显微表面 4 有效通道合成总览（有效覆盖率 96.1%，0.1480 µm/px）",
            width_cm=16.0,
        )

    def build_ch6(self):
        self.h1("第 6 章  系统标定规范、分阶段实施与风险门禁")
        self.h2("6.1 V4 升级版六项物理标定规范")
        self.bullet("关闭全部 LED 采集暗场帧，扣除相机偏置与热像素暗电流。", bold_prefix="（1）暗场标定：")
        self.bullet("开启 LED、物镜下放置黑绒吸光阱（空载）采集静态鬼影帧，扣除 50:50 分束立方与物镜内表面的 1%–2% 寄生背向反射。", bold_prefix="（2）空载寄生鬼影标定（V4 新增）：")
        self.bullet("使用 FX2000 实测全部 7 路 LED 真实光谱曲线 S_k(λ)，直接导入重建程序作为积分 PSF 模板。", bold_prefix="（3）真实光谱字典标定（V4 新增）：")
        self.bullet("以中心 960×960 ROI 内白板中位灰度达到 130–150（12-bit 折算）为准逐路确定电流与曝光，替代原纯物镜口 0.60 mW 功率标定。", bold_prefix="（4）白板中位灰度曝光均衡（V4 新增）：")
        self.bullet("沿 Z 向步进采集标准靶标，标定各通道实际焦面位移曲线与约 3% 径向横向色差放大率参数。", bold_prefix="（5）轴向色焦移与横向倍率标定：")
        self.bullet("在 V3.1 主动模式下采集平面镜 Z 扫描调制度字典 T_k(z) 及各通道实测载频峰值 f_0,k。", bold_prefix="（6）共轭微网格调制度字典标定：")

        self.h2("6.2 M1–M4 分阶段工程实施与 Go/No-Go 门禁")
        self.three_line_table(
            caption="表 6-1  V4 最小风险分阶段实施与定量准出判据",
            headers=["阶段", "核心任务", "增量预算", "定量准出判据（Go/No-Go）"],
            rows=[
                ["M1（立即）", "ToupSky 切 960×960 ROI + 固定曝光 + 棒尾临时贴 10°–20° 扩散片", "0–30 元", "旧板 CH1/2/3/7 四象限 Qmax/min ≤ 1.25，万花筒显著消失"],
                ["M2（首周）", "采购 CH5/CH6 裸灯珠上 FX2000 验谱；修复 CH4 或评估 V4 紧凑单环投板", "50–150 元", "CH5/CH6 实测 FWHM ≤ 35 nm 且无明显 450 nm 蓝光漏峰"],
                ["M3（2–3 周）", "按实测 M_ill 定制黑铬微网格片 + 2 只 Φ7.85 mm 弹性端帽；视需打样紧凑单环 FR-4", "290–500 元", "光滑硅片台阶覆盖率 ≥ 90%，单帧 MAE ≤ 2.0 µm，去网格 PSNR ≥ 34 dB"],
                ["M4（竞赛/论文）", "采集标准台阶、芯片、生物涂片，完成白光干涉仪（WLI）真值对标", "100–300 元", "形成完整误差统计表与 3D 对比图，支撑挑战杯答辩与论文投稿"],
            ],
            col_widths_cm=[2.2, 6.2, 2.2, 5.8],
            aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=8.0,
        )

        self.h2("6.3 工程避坑清单（高风险红线）")
        self.bullet("严禁购买 50×50 mm 透明相位型“教学衍射透射光栅”替代振幅型低反黑铬分划板，否则在非相干 LED 下无明暗对比条纹且无法塞入 Φ8.0 mm 孔。", bold_prefix="避坑 1（光学器件）：")
        self.bullet("CH5（550–555 nm）在未完成单颗 FX2000 实测光谱验收前，严禁直接整批投板或 CNC 加工新腔体。", bold_prefix="避坑 2（光谱排雷）：")
        self.bullet("烧录测试必须使用 100 mA 峰值 / 60 mA 平均限流配置并先接假负载核验；CH6/CH7 改两串时 Board2 供电须同步降至 8.5–9.0 V。", bold_prefix="避坑 3（电气安全）：")
        self.bullet("装配时六角棒底端必须保留 0.60 mm 安全间隙（不可顶死 37.4 mm 孔底内置聚光镜），上压盖严禁将轴向力传递至裸露焊盘或 LED 胶体。", bold_prefix="避坑 4（机械防损）：")

    def build_ch7(self):
        self.h1("第 7 章  知识产权布局与学术论文/竞赛成果规划")
        self.h2("7.1 双专利协同保护矩阵")
        self.three_line_table(
            caption="表 7-1  项目核心知识产权保护布局一览",
            headers=["专利类型", "名称", "核心保护点 / 技术特征", "当前状态"],
            rows=[
                ["实用新型", "多波长同轴防损匀光耦合装置", "1 项上位独立权项 + 9 项梯度从属权项；锁定正六角棒 O 型圈棱角点接触与月牙形全内反射空气隙、PTFE 半锥角 18°–28°、长径比 7–14、安全悬空 0.5–1.2 mm；摘要精确 288 字", "6×50 定型版申报书及 4 幅纯黑白国知局附图已完稿"],
                ["发明专利", "基于轴向色差光谱复用的无机械扫描超景深三维显微成像系统及方法", "保护非线性色散斜率匹配的梯级带宽划分、共轭微网格双程 |OTF|² 选通、复频域共模抑制及段内积分 PSF 协同反演方法", "技术交底书已完稿，建议与实用新型协同推进"],
            ],
            col_widths_cm=[2.0, 4.2, 6.8, 3.4],
            aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
            font_size=8.0,
        )

        self.h2("7.2 中科院二区及以上论文与“挑战杯”答辩闭环")
        self.bullet("依托“色散匹配梯级宽带照明填平双程准共焦测深死区 + 45° 共轭微网格免标定无痕解耦”核心物理故事，补充研合/VLSI 标准台阶、倾斜 USAF-1951 分辨率板、真实 MEMS 芯片与厚层生物涂片实拍，并赴校内分析测试中心获取白光干涉仪（WLI）或激光共焦显微镜同区域真值对比，目标期刊为 Optics and Lasers in Engineering、IEEE TIM 或 Biomedical Optics Express。", bold_prefix="学术论文路线：")
        self.bullet("答辩现场可利用 Φ7.85 mm 快换端帽演示“5 秒切换纯明场高清 EDOF 与光滑晶圆主动 3D 测形”，同步展示 FX2000 实测诊断与 V4 迭代过程，体现扎实的工程闭环能力与原创技术壁垒。", bold_prefix="挑战杯竞赛亮点：")

    def build(self):
        self.build_cover()
        self.build_ch1()
        self.build_ch2()
        self.build_ch3()
        self.build_ch4()
        self.build_ch5()
        self.build_ch6()
        self.build_ch7()
        self.doc.save(DOCX_PATH)
        print(f"Saved: {DOCX_PATH}")


if __name__ == "__main__":
    V4DocBuilder().build()
