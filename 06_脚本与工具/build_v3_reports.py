# -*- coding: utf-8 -*-
"""build_v3_reports.py — 生成 V3 三份专业报告 (docx).

输出:
  01_docs_v3/技术方案_V3_七色分时色差超景深显微镜.docx
  01_docs_v3/整机组装方案与采购清单_V3.docx
  01_docs_v3/项目重新对齐与最终定型纪要_V3.docx
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUTDIR = r"E:\比赛\挑战杯\01_技术方案_V3"
FIG = r"E:\比赛\挑战杯\01_技术方案_V3\配图"

NAVY = RGBColor(0x1F, 0x38, 0x64)
BLUE = RGBColor(0x2E, 0x5F, 0xA3)
GOLD = RGBColor(0xB0, 0x8A, 0x3E)
GREY = RGBColor(0x59, 0x5F, 0x69)
MIDGREY = RGBColor(0x8A, 0x90, 0x99)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

CN = "微软雅黑"
HEAD = "微软雅黑"
EN = "Segoe UI"
MONO = "Consolas"
PW = 16.4


def _fonts(run, cn=CN, en=EN):
    rPr = run._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.insert(0, rf)
    rf.set(qn("w:ascii"), en)
    rf.set(qn("w:hAnsi"), en)
    rf.set(qn("w:eastAsia"), cn)


def run(p, text, size=10.5, bold=False, color=None, cn=CN, italic=False, spacing=None):
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if color is not None:
        r.font.color.rgb = color
    _fonts(r, cn)
    if spacing is not None:
        rPr = r._element.get_or_add_rPr()
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:val"), str(int(spacing * 20)))
        rPr.append(sp)
    return r


def rich(p, text, size=10.5, color=None, cn=CN):
    """支持 **粗体** 与 `代码` 的行内文本."""
    import re
    pos = 0
    for m in re.finditer(r"(\*\*[^*]+\*\*)|(`[^`]+`)", text):
        if m.start() > pos:
            run(p, text[pos:m.start()], size, color=color, cn=cn)
        tok = m.group(0)
        if tok.startswith("**"):
            run(p, tok[2:-2], size, bold=True, color=color, cn=cn)
        else:
            run(p, tok[1:-1], size - 0.5, color=RGBColor(0xA3, 0x15, 0x15), cn=MONO)
        pos = m.end()
    if pos < len(text):
        run(p, text[pos:], size, color=color, cn=cn)


def shade_par(p, fill):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def border_par(p, edges=("bottom",), color="1F3864", sz=6, space=2):
    pPr = p._p.get_or_add_pPr()
    pbdr = pPr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        pPr.append(pbdr)
    for e in edges:
        el = OxmlElement("w:" + e)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), str(space))
        el.set(qn("w:color"), color)
        pbdr.append(el)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_valign(cell, val="center"):
    tcPr = cell._tc.get_or_add_tcPr()
    v = OxmlElement("w:vAlign")
    v.set(qn("w:val"), val)
    tcPr.append(v)


def table_borders(table, color="C9D3E0"):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def no_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)


def set_widths(table, widths):
    tblPr = table._tbl.tblPr
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths) * 567)))
    tw.set(qn("w:type"), "dxa")
    tblPr.append(tw)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    for gc, w in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * 567)))
    for row in table.rows:
        for c, w in zip(row.cells, widths):
            c.width = Cm(w)


class Report:
    def __init__(self, title, subtitle, code, version, org, date):
        self.title = title
        self.subtitle = subtitle
        self.code = code
        self.version = version
        self.org = org
        self.date = date
        self.doc = Document()
        self._setup()

    # ------------------------------------------------------------------
    def _setup(self):
        doc = self.doc
        st = doc.styles["Normal"]
        st.font.name = EN
        st.font.size = Pt(10.5)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), CN)
        st.paragraph_format.line_spacing = 1.55
        st.paragraph_format.space_after = Pt(5)

        for lvl, size, before, after in ((1, 16, 18, 8), (2, 13, 12, 5), (3, 11.5, 8, 4)):
            s = doc.styles["Heading %d" % lvl]
            s.font.name = EN
            s.font.size = Pt(size)
            s.font.bold = True
            s.font.color.rgb = NAVY
            s.element.rPr.rFonts.set(qn("w:eastAsia"), HEAD)
            s.paragraph_format.space_before = Pt(before)
            s.paragraph_format.space_after = Pt(after)
            s.paragraph_format.keep_with_next = True
            s.paragraph_format.line_spacing = 1.25

        for name in ("TOC 1", "TOC 2"):
            try:
                s = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
                s.font.name = EN
                s.font.size = Pt(10.5 if name == "TOC 1" else 10)
                s.font.bold = (name == "TOC 1")
                s.element.rPr.rFonts.set(qn("w:eastAsia"), CN)
                s.paragraph_format.space_before = Pt(4 if name == "TOC 1" else 1)
                s.paragraph_format.space_after = Pt(2)
                s.paragraph_format.line_spacing = 1.35
            except Exception:
                pass

        sec = doc.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2.3)
        sec.top_margin, sec.bottom_margin = Cm(2.4), Cm(2.1)
        sec.different_first_page_header_footer = True
        sec.header_distance = Cm(1.3)
        sec.footer_distance = Cm(1.2)

        # 页眉
        hp = sec.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run(hp, "%s　·　%s" % (self.title, self.version), 8, color=MIDGREY)
        border_par(hp, ("bottom",), "C9D3E0", 4)

        # 页脚: 第 X 页 / 共 Y 页
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run(fp, "第 ", 8.5, color=GREY)
        self._field(fp, "PAGE")
        run(fp, " 页 / 共 ", 8.5, color=GREY)
        self._field(fp, "NUMPAGES")
        run(fp, " 页", 8.5, color=GREY)

        # 目录自动更新
        settings = doc.settings.element
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)

    def _field(self, p, instr):
        r1 = p.add_run(); r1.font.size = Pt(8.5); r1.font.color.rgb = GREY
        f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " %s " % instr
        f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
        t = OxmlElement("w:t"); t.text = "1"
        f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
        for x in (f1, it, f2, t, f3):
            r1._r.append(x)

    # ------------------------------------------------------------------
    def cover(self):
        doc = self.doc
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(2)
        run(p, "第二十届“挑战杯”全国大学生课外学术科技作品竞赛", 9.5, color=GREY)

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(26)
        border_par(p, ("bottom",), "1F3864", 18, 6)

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(40)
        p.paragraph_format.space_after = Pt(4)
        run(p, "技 术 报 告", 11, color=GOLD, spacing=2.5)

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        run(p, self.title, 27, bold=True, color=NAVY, cn=HEAD)

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(4)
        run(p, self.subtitle, 13, color=GREY)

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(40)
        border_par(p, ("bottom",), "B08A3E", 8, 4)

        # 元信息表
        meta = [("文档编号", self.code), ("文档版本", self.version),
                ("编制单位", self.org), ("编制日期", self.date)]
        t = doc.add_table(rows=0, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.LEFT
        no_borders(t)
        for k, v in meta:
            cells = t.add_row().cells
            cells[0].width = Cm(3.4)
            cells[1].width = Cm(10.0)
            p0 = cells[0].paragraphs[0]
            run(p0, k, 9.5, color=MIDGREY)
            p1 = cells[1].paragraphs[0]
            run(p1, v, 9.5, color=GREY)
        set_widths(t, [3.4, 10.0])

        for _ in range(4):
            doc.add_paragraph()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        border_par(p, ("top",), "C9D3E0", 4, 6)
        run(p, "　", 6)
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        run(p, self.org + "　·　" + self.date, 10, color=GREY)
        doc.add_page_break()

    # ------------------------------------------------------------------
    def h1(self, text):
        h = self.doc.add_heading(level=1)
        run(h, text, 16, bold=True, color=NAVY, cn=HEAD)
        border_par(h, ("bottom",), "1F3864", 6, 4)
        return h

    def h2(self, text):
        h = self.doc.add_heading(level=2)
        run(h, text, 13, bold=True, color=NAVY, cn=HEAD)
        return h

    def h3(self, text):
        h = self.doc.add_heading(level=3)
        run(h, text, 11.5, bold=True, color=BLUE, cn=HEAD)
        return h

    def p(self, text, size=10.5, indent=True, before=0, after=5, color=None, align=None):
        p = self.doc.add_paragraph()
        p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        if indent:
            pf.first_line_indent = Pt(size * 2)
        rich(p, text, size, color=color)
        return p

    def bullets(self, items, ordered=False, size=10.5):
        for i, it in enumerate(items, 1):
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Pt(21)
            pf.first_line_indent = Pt(-14)
            pf.space_before = Pt(0)
            pf.space_after = Pt(2)
            pf.line_spacing = 1.5
            if ordered:
                run(p, "%d. " % i, size, bold=True, color=NAVY)
            else:
                run(p, "· ", size, bold=True, color=NAVY)
            rich(p, it, size)

    def table(self, caption, headers, rows, widths=None, size=8.5, align=None,
              note=None, zebra=True):
        if caption:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            run(p, caption, 9, bold=True, color=NAVY, cn=HEAD)
        n = len(headers)
        if align and len(align) < n:
            align = (align * n)[:n]
        t = self.doc.add_table(rows=1, cols=n)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        table_borders(t)
        hdr = t.rows[0]
        trPr = hdr._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        trPr.append(OxmlElement("w:cantSplit"))
        for i, h in enumerate(headers):
            c = hdr.cells[i]
            shade_cell(c, "1F3864")
            cell_valign(c)
            p0 = c.paragraphs[0]
            p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p0.paragraph_format.space_before = Pt(1)
            p0.paragraph_format.space_after = Pt(1)
            p0.paragraph_format.line_spacing = 1.15
            p0.paragraph_format.keep_with_next = True
            run(p0, h, size, bold=True, color=WHITE, cn=HEAD)
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            t.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for i, val in enumerate(row):
                c = cells[i]
                cell_valign(c)
                if zebra and ri % 2 == 1:
                    shade_cell(c, "F2F5FA")
                p0 = c.paragraphs[0]
                p0.alignment = (WD_ALIGN_PARAGRAPH.CENTER if (align and align[i] == "c")
                                else (WD_ALIGN_PARAGRAPH.RIGHT if (align and align[i] == "r")
                                      else WD_ALIGN_PARAGRAPH.LEFT))
                p0.paragraph_format.space_before = Pt(1)
                p0.paragraph_format.space_after = Pt(1)
                p0.paragraph_format.line_spacing = 1.2
                rich(p0, str(val), size)
        if widths is None:
            widths = [PW / n] * n
        set_widths(t, widths)
        if note:
            p = self.doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
            run(p, note, 8.5, color=GREY, cn=CN)
        else:
            sp = self.doc.add_paragraph()
            sp.paragraph_format.space_before = Pt(0)
            sp.paragraph_format.space_after = Pt(0)
            sp.paragraph_format.line_spacing = 0.5

    def figure(self, path, caption, width=15.2):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(path, width=Cm(width))
        cp = self.doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(2)
        cp.paragraph_format.space_after = Pt(10)
        run(cp, caption, 9, color=GREY, cn=HEAD)

    def callout(self, label, lines, fill="EAF1FB", bar="1F3864"):
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        cell = t.rows[0].cells[0]
        shade_cell(cell, fill)
        tcPr = cell._tc.get_or_add_tcPr()
        borders = OxmlElement("w:tcBorders")
        for edge, sz, col in (("left", 24, bar), ("top", 4, "DCE3EC"),
                              ("bottom", 4, "DCE3EC"), ("right", 4, "DCE3EC")):
            el = OxmlElement("w:" + edge)
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), col)
            borders.append(el)
        tcPr.append(borders)
        p0 = cell.paragraphs[0]
        p0.paragraph_format.space_before = Pt(3)
        p0.paragraph_format.space_after = Pt(3)
        p0.paragraph_format.line_spacing = 1.4
        run(p0, label + "　", 9, bold=True, color=NAVY, cn=HEAD)
        rich(p0, lines[0], 9)
        for ln in lines[1:]:
            pp = cell.add_paragraph()
            pp.paragraph_format.space_before = Pt(1)
            pp.paragraph_format.space_after = Pt(1)
            pp.paragraph_format.line_spacing = 1.4
            rich(pp, ln, 9)
        set_widths(t, [PW])
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = 0.5

    def toc(self):
        self.doc.add_page_break()
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(8)
        run(p, "目　录", 15, bold=True, color=NAVY, cn=HEAD)
        border_par(p, ("bottom",), "1F3864", 6, 4)
        p = self.doc.add_paragraph()
        r = p.add_run()
        f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
        f1.set(qn("w:dirty"), "true")
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve")
        it.text = ' TOC \\o "1-2" \\h \\z \\u '
        f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
        t = OxmlElement("w:t"); t.text = "（目录将在打开文档时自动更新）"
        f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
        for x in (f1, it, f2, t, f3):
            r._r.append(x)
        self.doc.add_page_break()

    def landscape_figure(self, path, caption, width=25.0):
        from docx.enum.section import WD_SECTION, WD_ORIENT
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
        sec.left_margin = sec.right_margin = Cm(1.6)
        sec.top_margin = sec.bottom_margin = Cm(1.4)
        sec.different_first_page_header_footer = False
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4)
        p.add_run().add_picture(path, width=Cm(width))
        cp = self.doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run(cp, caption, 9, color=GREY, cn=HEAD)
        sec2 = self.doc.add_section(WD_SECTION.NEW_PAGE)
        sec2.orientation = WD_ORIENT.PORTRAIT
        sec2.page_width, sec2.page_height = Cm(21.0), Cm(29.7)
        sec2.left_margin = sec2.right_margin = Cm(2.3)
        sec2.top_margin, sec2.bottom_margin = Cm(2.4), Cm(2.1)
        sec2.different_first_page_header_footer = False

    def section_title(self, text, size=15):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(10)
        run(p, text, size, bold=True, color=NAVY, cn=HEAD)
        border_par(p, ("bottom",), "1F3864", 6, 4)
        return p

    def pagebreak(self):
        self.doc.add_page_break()

    def save(self, path):
        self.doc.core_properties.title = self.title
        self.doc.core_properties.subject = self.subtitle
        self.doc.core_properties.author = "挑战杯项目组"
        self.doc.save(path)
        print("saved", path)

# ===========================================================================
# 报告一：技术方案
# ===========================================================================
def report_tech():
    r = Report(
        title="七色分时照明 · 色差编码超景深显微镜",
        subtitle="技术方案（V3.0 重新对齐版）",
        code="CCM-V3-TR-001", version="V3.0",
        org="重庆大学", date="2026 年 12 月")
    r.cover()

    # ---------------- 文档控制 ----------------
    r.section_title("文档控制")
    r.table("表 0-1　文档基本信息",
            ["项目", "内容", "项目", "内容"],
            [["文档编号", "CCM-V3-TR-001", "文档版本", "V3.0"],
             ["文档名称", "七色分时照明 · 色差编码超景深显微镜技术方案", "密级", "内部"],
             ["编制单位", "重庆大学挑战杯项目组", "编制日期", "2026 年 12 月"],
             ["适用范围", "项目组设计、装调、标定与答辩评审", "替代版本", "V2.0（作废）"]],
            widths=[2.6, 5.4, 2.4, 6.0], size=8.5)
    r.table("表 0-2　修订记录",
            ["版本", "日期", "主要变更", "状态"],
            [["V1.0", "2026-11", "线扫描色散共焦（狭缝 + 光栅）；以光谱峰值定深", "作废"],
             ["V2.0", "2026-12", "双相机同轴预览 + 傅里叶与 CNN 反演工程定型", "作废"],
             ["V3.0", "2026-12", "改为 7 色 LED 分时照明 + 色差编码超景深；成品 Z 轴零运动", "现行"]],
            widths=[1.6, 2.2, 10.6, 2.0], size=8.5)
    r.p("本报告是 V3 方向的完整技术方案。V1/V2 的狭缝 + 光栅线扫描路线已整体归档，"
        "其结论仅在必要处作为对照引用，不再作为实施依据。")

    # ---------------- 摘要 ----------------
    r.pagebreak()
    r.h1("摘要")
    r.p("本方案以现有 19.6×/0.44 定制色散物镜的 199 µm 受控轴向色差为编码资源："
        "把 199 µm 等分为 7 个约 28 µm 的深度段，用 7 个窄带 LED 分时照明，"
        "每个通道只让某一段高度清晰。每个通道的光谱宽度刚好覆盖该段焦移，"
        "因此一张单色图在自身段内相当于完成了一次“无机械运动的对焦扫描”；"
        "配合实测点扩散函数（PSF）反卷积、清晰度评价与相邻通道离焦测距（DFD），"
        "一次采集即可输出全清晰图（EDOF）、深度图与三维形貌。")
    r.p("与 V1/V2 的“狭缝 + 光栅 + 一维扫描”路线相比，V3 去掉了狭缝、光栅与电动扫描台，"
        "视场从一条线恢复为完整的 Φ0.2 mm 面阵，成品 Z 轴与 X/Y 均无电动运动，"
        "整机更接近一台可搬动的超景深显微镜，而不是一台线扫描轮廓仪。")
    r.p("方案的核心判据是“通道带宽与焦移间隔匹配”，而不是“线宽越窄越好”。"
        "若线宽过窄，每层只有约 3.5 µm 清晰，层与层之间会留下约 25 µm 的模糊空档；"
        "若线宽过宽，则轴向分辨率下降。按此判据反推，得到 7 个通道的波长范围为 "
        "450–469 nm 至 602–650 nm，蓝端窄、红端宽，首尾相接、互不重叠。")
    r.p("主要风险集中在深度分辨率（依赖样品纹理与 DFD 模型）、反卷积噪声与镜面样品三类。"
        "报告给出“仿真先行、正则化反卷积、样品选择与置信度标记”的对应策略，"
        "并把第一版指标保守定为深度分辨率 ≤5 µm，目标 2–3 µm。")
    r.table("表 0-3　整机目标指标",
            ["项目", "目标值", "说明"],
            [["景深", "约 199 µm（扩展约 57 倍）", "7 通道首尾相接，覆盖全部色焦移"],
             ["视场", "Φ0.2 mm（像圆 1352 px；有效 ROI 960×960，物方 142×142 µm）", "物镜衍射受限视场内接方形开窗"],
             ["横向分辨率", "约 0.8–1 µm（物方像素 0.148 µm/px）", "全波段满足奈奎斯特采样"],
             ["深度分辨率", "第一版 ≤5 µm，目标 2–3 µm", "依赖 DFD 与表面纹理"],
             ["单次采集", "≤0.2 s（7 帧）", "开启 960×960 硬件 ROI，软件顺序切灯 + 卷帘防护"],
             ["处理耗时", "≤1 s（960×960×7）", "C++/OpenMP：传统基线；笔记本 GPU/ONNX 推理更快"]],
            widths=[2.8, 6.4, 7.2])
    r.toc()

    # ---------------- 1 ----------------
    r.h1("一、项目背景与设计约束")
    r.h2("1.1　需求与痛点")
    r.p("高倍显微成像的景深与分辨率是一对矛盾。本项目所用物镜在 550 nm 的单波长景深只有 "
        "λ/NA² ≈ 2.8 µm，加上像元项合计约 3.5 µm；而样品表面的高度起伏往往在几十到几百微米，"
        "传统做法是让 Z 轴逐层步进、每层拍一张、事后融合，即所谓“焦栈”。")
    r.p("焦栈路线有三个固有代价：一是慢，几十到上百层需要秒级到分钟级；二是有运动，"
        "Z 台的回程间隙与振动会引入层间错位；三是成品不允许 Z 轴运动——这是本项目的硬约束。"
        "因此必须找到一种“不移动 Z 轴也能把不同深度分开”的物理机制。")
    r.h2("1.2　硬件基线")
    r.p("方案完全建立在三件已有硬件上，不新增任何定制光学件。其参数如下表。")
    r.table("表 1-1　已有硬件基线",
            ["器件", "关键参数", "对方案的约束"],
            [["定制色散物镜", "19.6×，NA 0.44，450–650 nm，色焦移 199.08 µm，"
              "WD 1.783–1.982 mm，半视场 100 µm", "提供 199 µm 编码行程；视场仅 Φ0.2 mm"],
             ["1× 同轴镜筒", "400–1500 nm 宽带 50:50 分束，总长 246.4 mm，中段 45×45×84 mm（6×M4 深 6），"
              "平行折角支管（偏心 49.9 mm，Φ14.2×7.4 + Φ8.0×30.0 mm，内置聚光镜带顶丝），下端 M26×36T，上端 C 口（带旋转顶丝）",
              "省去外购分束立方与聚光镜；7 色匀光棒垂直顶插到底即可，零悬臂弯矩"],
             ["G3M662M 相机", "Sony IMX662 STARVIS 2 背照式单色卷帘快门，1920×1080，2.9 µm，12-bit，峰值 QE >91%，读出噪声低至 0.47 e⁻，标准 C 口",
              "单色分时采集；开 960×960 硬件 ROI（0.148 µm/px），全波段满足奈奎斯特采样"],
             ["实验室 Z 台", "纳米级电动位移台，仅标定与采真值时借用", "成品不携带"]],
            widths=[3.0, 8.4, 5.0])
    r.h2("1.3　设计目标与边界")
    r.p("设计目标可以概括为一句话：在不移动 Z 轴的前提下，用一次 7 帧采集同时得到"
        "全清晰图与可定量的深度图。由此派生出的边界条件如下。")
    r.table("表 1-2　设计边界",
            ["边界", "数值", "来源"],
            [["深度量程", "199 µm", "物镜色焦移，不可扩展（除非换物镜）"],
             ["横向视场", "Φ0.2 mm", "物镜衍射受限半视场 100 µm"],
             ["横向分辨率", "约 0.76 µm", "0.61λ/NA，λ=550 nm"],
             ["单波长景深", "约 3.5 µm", "λ/NA² + 像元项"],
             ["通道数", "7", "由 199 µm / 28 µm 与光源可实现性共同决定"],
             ["成品运动", "Z、X/Y 均无电动", "比赛约束"]],
            widths=[3.4, 4.2, 8.8])

    # ---------------- 2 ----------------
    r.h1("二、工作原理")
    r.h2("2.1　色差编码：把深度翻译成波长")
    r.p("物镜的焦面随波长单调移动：450 nm 聚焦在 −130 µm，550 nm 在 0，650 nm 在 +69 µm，"
        "全程 199.08 µm。局部色散率并非常数：蓝端约 1.8 µm/nm，红端约 0.6 µm/nm，"
        "首尾相差约 3 倍。这条非线性曲线是全部通道划分的依据，也是“蓝窄红宽”的由来。")
    r.h2("2.2　七通道分段")
    r.p("把 199 µm 等分为 7 段，每段约 28 µm；按色焦移曲线反查每段对应的波长范围，"
        "得到 7 个通道。蓝端色散率大，28 µm 只对应约 19 nm 带宽；红端色散率小，"
        "同样的 28 µm 需要约 48 nm 带宽。七段首尾相接，恰好覆盖全部量程。")
    r.figure(os.path.join(FIG, "fig_v3_bands.png"),
             "图 2-1　七通道波段—深度映射（蓝窄红宽，首尾相接覆盖 199 µm）")
    r.h2("2.3　单段内的“自带焦扫”")
    r.p("单个通道并非“只在一个深度清晰”。它的光谱宽度覆盖了约 28 µm 的焦移，"
        "在这 28 µm 内，不同深度分别由带内不同波长对焦，因此一张单色图实际包含了一段"
        "连续的离焦信息。用标定得到的点扩散函数对每个深度做反卷积，就能把这一段"
        "恢复成一张局部全清晰图——这就是“自带焦扫”的含义。")
    r.callout("关键判据", [
        "每层清晰厚度约 3.5 µm，若通道带宽只覆盖 3.5 µm，则层与层之间会留下约 25 µm 的模糊空档；",
        "通道带宽必须覆盖整段 28 µm，让“反卷积”而不是“层间插值”来填补段内细节。"])
    r.h2("2.4　深度提取与融合")
    r.p("段内用反卷积恢复细节，段间用离焦测距（DFD）定深度：同一物点在相邻两个通道中"
        "的模糊程度不同，其比值随深度单调变化，据此可解出连续深度。最后把 7 段的结果"
        "按置信度融合，得到全清晰图与深度图。深度图的空间分辨率受纹理限制，"
        "因此第一版指标保守取 ≤5 µm。")
    r.h2("2.5　与旧方向的技术路线对比")
    r.table("表 2-1　V2 线扫描与 V3 七色分时的对比",
            ["维度", "V2 线扫描色散共焦", "V3 七色分时色差编码"],
            [["光学体制", "狭缝 + 透射光栅 + 成像光谱仪", "7 色 LED 分时 + 面阵成像"],
             ["视场", "一条线，靠一维扫描成面", "完整 Φ0.2 mm 面阵，单次成图"],
             ["Z 轴", "标定与扫描均需电动台", "成品 Z 轴零运动"],
             ["数据形态", "669 线 × 约 1090 光谱通道", "7 帧 × 960×960"],
             ["深度来源", "光谱峰值定心", "反卷积 + DFD + CNN"],
             ["采集时间", "约 17 s（全视场）", "≤0.2 s（7 帧）"],
             ["系统复杂度", "高（狭缝/光栅/扫描台）", "中（光源与电控为主）"]],
            widths=[2.6, 6.8, 7.0])

    # ---------------- 3 ----------------
    r.h1("三、光学系统设计")
    r.h2("3.1　色散物镜")
    r.p("物镜是整机唯一不可替代的编码器件。Zemax 2024 R1 的设计结果如下：全波段点列图 RMS "
        "0.11–0.39 µm，均小于艾里半径，即每个单波长都接近衍射极限；MTF 接近衍射极限；"
        "全视场横向色差约 3%（视场边缘 450 nm 像高 0.100 mm、650 nm 0.103 mm）。")
    r.table("表 3-1　色散物镜关键参数",
            ["项目", "数值", "对系统的影响"],
            [["波段", "450–650 nm", "光源须连续覆盖"],
             ["放大倍率 / NA", "19.6× / 0.44", "衍射分辨率约 0.76 µm"],
             ["样品端半视场", "100 µm（Φ0.2 mm）", "像圆约 3.92 mm（1352 px），960×960 ROI 内接于有效像圆"],
             ["色焦移", "199.08 µm", "决定量程"],
             ["局部色散率", "蓝端约 1.8、红端约 0.6 µm/nm", "通道带宽须蓝窄红宽"],
             ["单波长景深", "λ/NA² ≈ 2.8 µm，加像元项约 3.5 µm", "景深扩展约 57 倍"],
             ["横向色差", "约 3%", "通道图像需统一放大率"],
             ["点列图 RMS", "0.11–0.39 µm", "接近衍射极限"],
             ["工作距", "1.783–1.982 mm", "机械须留调焦余量并防撞"]],
            widths=[3.0, 6.8, 6.6])
    r.h2("3.2　同轴镜筒与接口")
    r.p("镜筒定型为 1× 精密光学近红外/可见光同轴镜筒（支持波段 400–1500 nm，50:50 宽带分束），"
        "完整覆盖 450–650 nm 无截止衰减；总长 246.4 mm（不含 4 mm C 口外螺纹为 242.4 mm）。"
        "下端为 M26×36T（M26×0.706）物镜螺纹；上端为标准 C 口（外径 Φ25.40 mm，法兰距 17.526 mm，侧面自带旋转锁紧顶丝，"
        "装好 G3M662M 后可调平 CMOS 与 XY 台方向再锁死）；中段为 45×45×84 mm 方体（四角 R5 圆角），"
        "正面带 6 个 M4 深 6 mm 盲孔（横向 27 mm，纵向 15 + 27 + 27 + 15 mm），直接用 L 型铝板刚性锁紧。"
        "同轴照明支管与主镜筒平行且开口竖直朝上（轴心偏心 49.9 mm，端面至 45° 折角中心 89.7 mm），"
        "入口为 Φ14.2×7.4 mm 外沉孔 + Φ8.0×30.0 mm 内插孔（总插深 37.4 mm），**孔底已内置同轴聚光镜且外壁自带锁紧顶丝**："
        "匀光棒出光端面齐平做到 30 mm 插入底端即可对准照明焦面，无需另配准直镜；照明轴心距主镜筒方体右侧壁净距 27.4 mm，"
        "顶部 LED 模组与散热器外径控制在 ≤Φ50 mm 内即可零干涉垂直顶插。")
    r.figure(os.path.join(FIG, "fig_v3_optics.png"),
             "图 3-1　共轴落射光路链：照明与探测共用同一物镜，分束镜内置在镜筒中", width=13.0)
    r.h2("3.3　七通道波段划分")
    r.table("表 3-2　七通道波段与高度段划分",
            ["通道", "波段/nm", "中心/nm", "带宽/nm", "负责高度段/µm", "推荐实现"],
            [["1", "450–469", "459", "19", "−129 ~ −100", "455 nm 宝石蓝 LED（自身约 20 nm）"],
             ["2", "469–489", "479", "20", "−100 ~ −72", "475 nm 蓝光 LED + 带通片"],
             ["3", "489–511", "500", "23", "−72 ~ −43", "505 nm 青光 LED + 带通片"],
             ["4", "511–537", "524", "25", "−43 ~ −15", "525 nm 绿光 LED + 带通片"],
             ["5", "537–566", "551", "30", "−15 ~ +13", "PC-Lime（黄绿）LED + 带通片"],
             ["6", "566–602", "583", "36", "+13 ~ +42", "PC-Amber（琥珀）LED + 带通片"],
             ["7", "602–650", "624", "48", "+42 ~ +70", "615 + 635 nm 双 LED 合并，或 PC-Amber + 长通"]],
            widths=[1.2, 2.6, 2.2, 2.0, 3.2, 5.2], size=8, align="cccccc")
    r.h2("3.4　光源设计四原则")
    r.bullets([
        "**线宽与焦移间隔匹配**，而不是越窄越好。窄线宽会留下层间空档，宽线宽会牺牲轴向分辨率。",
        "**边界由滤光片决定**，LED 只负责提供光功率。相邻通道首尾相接、互不重叠。",
        "**光谱整形**：为使每段内各深度的权重相等，通道内光谱密度应与 dz/dλ 成正比"
        "（蓝端更陡）。第一版先用滤光片近似，后续按实测 PSF 修正。",
        "**空间匀化必须做**：7 颗 LED 在点阵上的位置不同，直接照明会让不同颜色以不同角度"
        "进入物镜，离焦时图像随颜色横向漂移。必须经匀光棒/积分腔 + 毛玻璃，再按科勒照明"
        "送入物镜入瞳。"], ordered=False)
    r.h2("3.5　驱动与同步")
    r.p("采用 STM32 + 7 路恒流 PWM 驱动，串口接收上位机指令，微秒级切换。恒流而非限流电阻，"
        "是保证 7 个通道亮度一致、可单独标定的前提。针对 G3M662M（IMX662）的卷帘快门特性，"
        "本方案采用“软件顺序切灯 + 帧读出等待/首帧丢弃防护”策略：每次切灯稳定后等待完整帧读出"
        "或丢弃 1 帧过渡帧再取洁净帧，无需额外硬件触发线即可彻底消除上下行跨色带串扰。")

    # ---------------- 4 ----------------
    r.h1("四、机械与电气集成")
    r.h2("4.1　立式结构")
    r.p("整机采用立式布局：底板 + 高刚性立柱（总高 ≥400 mm，适配 246.4 mm 长镜筒）+ 手动 Z 粗调 + 手动 XY 平移台 + 样品；"
        "镜筒经中段 45×45×84 mm 方体正面 6 个 M4 深 6 mm 螺孔（横向 27 mm，纵向 27 + 27 mm）由 L 型铝转接板锁在立柱滑块上，物镜朝下，工作距仅 1.78–1.98 mm。"
        "Z 台只在换样时把表面摇进 199 µm 窗口，随后锁死，拍摄期间不动。"
        "物镜前片距样品极近，必须在 Z 台旁加机械限位螺钉，防止调焦时顶碎前片。")
    r.table("表 4-1　关键接口链",
            ["环节", "接口/尺寸", "注意事项"],
            [["物镜—镜筒", "M26×36T（M26×0.706），下端外径 Φ39.6 mm", "若物镜为 RMS 则加 M26→RMS 转接环"],
             ["镜筒—相机", "标准 C 口，法兰距 17.526 mm（带旋转锁紧顶丝）", "G3M662M 标准 C 口直连，调平 CMOS 方向后锁顶丝"],
             ["镜筒—立柱", "中段 6×M4 深 6 mm（横向 27，纵向 15+27+27+15）", "配 6×Φ4.5 通孔 L 型铝板，M4 螺钉旋入深度 ≤5 mm"],
             ["照明—镜筒", "Φ14.2×7.4 + Φ8.0×30.0 mm 阶梯口（内置聚光镜、带顶丝）", "套筒 Φ7.95×30 mm 垂直插到底，LED 外径 ≤Φ50 mm"],
             ["相机—主机", "USB 3.0（≤3 m，屏蔽）", "直连现有笔记本电脑 USB 3.0 口（必要时配独立供电 Hub 防掉帧）"]],
            widths=[2.8, 6.4, 7.2])
    r.h2("4.2　电气与散热")
    r.p("7 颗 LED 贴在铝基板上，背部涂导热硅脂并加散热片；必要时用 5 V 静音风扇，"
        "风扇装在光源侧而非镜筒侧，避免气流引起振动。12 V 恒流源独立供电并与主机共地，"
        "屏蔽线做理线固定，避免 PWM 开关干扰相机。")

    # ---------------- 5 ----------------
    r.h1("五、标定体系")
    r.p("色差编码系统的精度一半来自光学、一半来自标定。标定只在实验室完成，"
        "使用借用的纳米级 Z 台；成品出厂后只需偶尔复核暗场与平场。")
    r.table("表 5-1　五项标定",
            ["步骤", "内容", "产物"],
            [["1 暗场/平场", "每通道采暗帧与均匀白板帧", "逐像素暗电流、平场增益"],
             ["2 通道焦面 z(λ)", "平面镜或纹理板，纳米 Z 台以 0.2–0.5 µm 步距扫 220 µm，"
              "记录每通道清晰度曲线", "每通道清晰度响应 S_i(z)、实际负责高度段"],
             ["3 三维 PSF", "针孔或亚微米微粒，0.2–0.5 µm 步距扫描，记录 PSF(x,y,z)",
              "每通道积分 PSF（反卷积）+ 随 z 变化的 PSF 族（测深）"],
             ["4 横向色差/配准", "网格标定板，每通道一张", "每通道放大率、平移、旋转"],
             ["5 深度换算验证", "量块研合台阶或已知高度样品", "深度误差统计"]],
            widths=[2.8, 8.2, 5.4])
    r.p("全部结果写入一个标定文件（.ccal）。标定文件与相机、镜筒、物镜一一绑定，"
        "更换任一器件都必须重新标定。")

    # ---------------- 6 ----------------
    r.h1("六、数据处理流水线")
    r.h2("6.1　采集")
    r.p("通道 1–7 依次点亮，采用软件顺序切灯配合帧读出等待/首帧丢弃防护以适配 IMX662 卷帘快门；"
        "每通道可多帧平均以提高信噪比。开启 960×960 硬件 ROI 后，7 帧采集预计 0.15–0.20 s。")
    r.h2("6.2　物理预处理")
    r.p("扣暗场、除平场、按通道亮度系数归一化，并按标定矩阵消除约 3% 的横向色差，"
        "得到严格对齐的 7×960×960 图像栈。这一步把几何先验“锁死”，后面无论用哪种"
        "算法都不再改动几何。")
    r.h2("6.3　引擎 A：物理引导轻量 CNN")
    r.p("网络为轻量多尺度双分支 U-Net（2–5 M 参数，含输入残差连接以抑制伪造纹理）。"
        "训练真值来自纳米 Z 台扫出的密集机械焦栈，与固定 Z 位置拍得的 7 色图像栈严格配对；"
        "辅以实测 PSF 仿真增强。成品端导出 ONNX，经 ONNX Runtime（CUDA / DirectML / CPU）"
        "在现有笔记本电脑上运行，数十毫秒级输出无振铃全清晰图、连续深度图与置信度图。")
    r.h2("6.4　引擎 B：传统反卷积 + DFD 基线")
    r.p("逐通道正则化 Wiener/RL 反卷积 + 局部清晰度评价 + 相邻通道离焦测距 + 拉普拉斯金字塔融合。"
        "无需训练即可运行，既作为 CNN 失效时的兜底，也作为答辩时同屏对比的基线。")
    r.h2("6.5　输出与测量")
    r.p("输出全清晰图、伪彩深度图、三维网格；提供截面轮廓、台阶高度、平面调平、区域统计；"
        "导出 PNG / TIFF / CSV / PLY。")

    # ---------------- 7 ----------------
    r.h1("七、指标预估与验证计划")
    r.table("表 7-1　指标预估",
            ["项目", "目标", "说明"],
            [["景深", "约 199 µm（约 57×）", "7 通道首尾相接"],
             ["横向分辨率", "约 0.8–1 µm", "反卷积后略低于衍射极限"],
             ["深度分辨率", "第一版 ≤5 µm，目标 2–3 µm", "依赖 DFD 与表面纹理"],
             ["单次采集", "≤0.2 s（7 帧）", "开启 ROI"],
             ["处理耗时", "≤1 s（960×960×7）", "C++ + OpenMP / FFT"]],
            widths=[3.0, 6.4, 7.0])
    r.p("验证顺序建议为：数字孪生仿真 → 光源打样实测光谱 → 光机装调 → 五项标定 → "
        "精度实验（量块台阶、平面、纹理样品）→ 与商用设备或干涉仪比对。"
        "仿真阶段就要回答一个问题：匹配线宽 + 反卷积 + DFD 能否达到 5 µm；若不能，"
        "先改算法或光源，而不是先上硬件。")

    # ---------------- 8 ----------------
    r.h1("八、风险与对策")
    r.table("表 8-1　主要风险",
            ["风险", "影响", "对策"],
            [["反卷积放大噪声", "全清晰图出现噪点与振铃", "多帧平均；正则化反卷积；调低 LED 电流"],
             ["深度分辨率不达预期", "台阶测量误差偏大", "先仿真评估；必要时增加通道数"],
             ["镜面样品倾角大", "反射光进不了物镜，出现无信号区", "置信度图标记；演示选漫反射样品"],
             ["LED 位置差异导致照明不均", "离焦时颜色间横向漂移", "匀光棒 + 科勒照明；标定补偿残余漂移"],
             ["镜筒与物镜不匹配", "倍率与像质变化", "装调首日刻线尺实测倍率"],
             ["透明样品多层", "出现多个清晰位置", "第一版只做不透明样品，透明层作为扩展"]],
            widths=[4.6, 5.6, 6.2])

    # ---------------- 9 ----------------
    r.h1("九、软件架构")
    r.p("软件采用跨平台 C++/Qt6，现阶段统一运行于团队现有笔记本电脑（Windows），负责采集、标定与现场推理"
        "（重度训练在实验室 RTX 台式机完成，两端共用同一套数据格式与标定文件；后续如需脱离笔记本独立集成，可无缝迁移至嵌入式主机）。")
    r.table("表 9-1　模块划分",
            ["模块", "职责"],
            [["hal", "相机（ToupCam SDK）、LED 控制器（串口）、标定 Z 台抽象 + 仿真驱动"],
             ["acquisition", "7 通道顺序切灯时序（含卷帘快门读出等待/首帧丢弃）、多帧平均、960×960 ROI 与曝光管理"],
             ["calibration", "暗场/平场、z(λ)、三维 PSF、横向色差配准向导与 .ccal 读写"],
             ["processing", "物理预处理 + ONNX Runtime（CUDA/CPU）CNN + 传统反卷积/DFD 基线"],
             ["measurement", "调平、截面、台阶高度、区域统计、导出"],
             ["ui", "实时预览、7 通道浏览、传统 vs CNN 同屏对比、2D/3D 视图与测量工具"],
             ["sim", "数字孪生：用 Zemax 数据与合成样品生成 7 通道仿真图，无硬件即可验证算法"]],
            widths=[3.2, 13.2])

    # ---------------- 10 ----------------
    r.h1("十、实施计划")
    r.table("表 10-1　六阶段实施",
            ["阶段", "内容", "交付物", "周期"],
            [["S1 仿真", "数字孪生，验证匹配线宽 + 反卷积 + DFD 的可行性", "仿真报告与参数表", "2 周"],
             ["S2 光源", "LED 与滤光片采购、打样、实测各通道光谱", "7 通道光谱实测", "2 周"],
             ["S3 光机", "立式结构、落射照明、相机 ROI、倍率实测", "可采集的整机", "2 周"],
             ["S4 标定", "五项标定，生成 .ccal", "标定文件与残差报告", "2 周"],
             ["S5 软件", "采集 + 处理 + 测量 + 界面联调", "可演示软件", "3 周"],
             ["S6 验证", "精度实验、演示样品、对比数据", "指标报告与演示脚本", "2 周"]],
            widths=[2.2, 7.2, 5.0, 2.0], align="cccl")

    # ---------------- 11 ----------------
    r.h1("十一、待确认事项")
    r.bullets([
        "实测 G3M662M 在 960×960 ROI 下的帧读出耗时与软件切灯过渡帧丢弃间隔，锁定最稳健的 7 色采集帧率。",
        "演示样品类型（决定反卷积参数与测深算法重点）：量块台阶、MEMS 沟槽、硬币微文字等。",
        "7 颗 LED 与滤光片的实际光谱，需在 S2 阶段实测后回填表 3-2（并按选定的 2020/3535 或 14 颗双环对称方案完成铝基板打样）。"], ordered=True)

    # ---------------- 附录 ----------------
    r.pagebreak()
    r.h1("附录 A　术语表")
    r.table("表 A-1　术语",
            ["术语", "含义"],
            [["EDOF", "Extended Depth of Field，全清晰（扩展景深）图像"],
             ["PSF", "Point Spread Function，点扩散函数"],
             ["DFD", "Depth from Defocus，离焦测距"],
             ["色焦移", "波长变化引起的焦面位移，本机 199.08 µm"],
             ["通道", "一个窄带 LED 及其滤光片组成的照明/成像波段"],
             ["段", "一个通道负责的约 28 µm 高度区间"],
             ["ROI", "Region of Interest，相机开窗，本机 960×960（物方 142×142 µm）"]],
            widths=[3.0, 13.4])
    r.h1("附录 B　关键参数速查")
    r.table("表 B-1　速查",
            ["参数", "数值"],
            [["物镜", "19.6× / NA 0.44 / 450–650 nm"],
             ["色焦移", "199.08 µm（450 nm −130 µm，650 nm +69 µm）"],
             ["景深", "约 3.5 µm（含像元项），扩展约 57 倍"],
             ["视场", "Φ0.2 mm，像圆约 3.92 mm / 1352 px；960×960 ROI（0.148 µm/px）"],
             ["镜筒", "1× 近红外/可见光（400–1500 nm，50:50），总长 246.4 mm，下端 M26，中段 6×M4深6，竖直折角 Φ8×30 内置聚光镜"],
             ["相机", "ToupTek G3M662M（IMX662 卷帘快门，1920×1080，2.9 µm，12-bit，标准 C 口）"],
             ["通道", "7 段，带宽 19–48 nm，中心 459–624 nm"],
             ["采集/处理", "≤0.2 s / ≤1 s"]],
            widths=[4.0, 12.4])

    r.save(os.path.join(OUTDIR, "技术方案_V3_七色分时色差超景深显微镜.docx"))

# ===========================================================================
# 报告二：定型纪要
# ===========================================================================
def report_minutes():
    r = Report(
        title="项目重新对齐与最终定型纪要",
        subtitle="V3 方向定型 · 决策记录",
        code="CCM-V3-MR-001", version="V3.0",
        org="重庆大学", date="2026 年 12 月 3 日")
    r.cover()

    r.section_title("会议信息")
    r.table("表 1　会议基本信息",
            ["项目", "内容", "项目", "内容"],
            [["会议名称", "项目方向纠偏与 V3 定型评审会", "纪要编号", "CCM-V3-MR-001"],
             ["会议时间", "2026 年 12 月 3 日", "会议地点", "重庆大学 · 项目实验室"],
             ["主持人", "项目负责人", "记录人", "技术组"],
             ["参会人员", "光学组、软件组、硬件组、竞赛统筹", "会议性质", "决策会"]],
            widths=[2.6, 5.4, 2.4, 6.0], size=8.5)
    r.p("本纪要记录本次会议对项目技术路线的纠偏结论、硬件与算力核实结果、"
        "光机电与算法原则，以及由此形成的决议事项。纪要与《技术方案 V3》配套使用，"
        "两者不一致时以本纪要的决议条款为准。")

    r.h1("一、议题与背景")
    r.p("项目此前沿 V1/V2 的“狭缝 + 透射光栅线扫描色散共焦”路线推进，已完成光学设计、"
        "软件架构与图文报告。评审中发现该路线存在三个与竞赛目标不匹配的问题：")
    r.bullets([
        "**成品形态不符**：线扫描需要一维电动扫描台，成品无法做到“Z 轴零运动”，"
        "与“集成化超景深显微镜”的定位有偏差。",
        "**视场与效率**：视场只有一条线，全视场成图需 669 线、约 17 s，演示效果偏“轮廓仪”。",
        "**复杂度高**：狭缝、光栅、成像光谱仪的装调链路长，学生团队在比赛周期内风险偏大。"], ordered=True)
    r.p("会议逐条核对了已有硬件（定制色散物镜、1× 同轴镜筒、G3M662M 相机）与可用算力，"
        "确认“宽视场、面阵、Z 轴零运动”的七色分时路线在现有硬件上可行，"
        "遂决定转向 V3。")

    r.h1("二、方向纠偏结论")
    r.table("表 2　旧方向与 V3 定型方向的逐项对比",
            ["维度", "旧方向（已归档）", "V3 最终定型方向"],
            [["光学体制", "狭缝 + 透射光栅线扫描色散共焦", "**宽视场 7 色 LED 分时照明 · 色差编码超景深成像**（无狭缝、无光栅）"],
             ["Z 轴约束", "标定用 0.1 µm 电动台竖装，成品含 Y 向扫描", "**成品 Z 轴与 X/Y 均无电动扫描**；手动粗调入窗后锁死"],
             ["照明机制", "单颗连续白光 COB LED", "**7 波段分时频闪 LED**，带宽按“蓝窄红宽”等分 199 µm"],
             ["软件算法", "光谱定心 + 传统点云拟合", "**C++/Qt6 + 物理预处理 + 轻量双分支 CNN**（传统反卷积/DFD 保留为基线）"],
             ["数据形态", "669 线 × 约 1090 光谱通道", "7 帧 × 960×960 图像栈（0.148 µm/px）"],
             ["交付形态", "线扫描轮廓仪", "可搬动的超景深显微镜（全清晰图 + 深度图 + 三维）"]],
            widths=[2.4, 6.6, 7.4])

    r.h1("三、硬件与算力核实")
    r.h2("3.1　光学与成像硬件")
    r.table("表 3　已核实硬件",
            ["器件", "核实结果"],
            [["定制色散物镜", "450–650 nm，19.6×，NA 0.44，色焦移 199.08 µm，WD 1.783–1.982 mm，"
              "半视场 100 µm，点列 RMS 0.11–0.39 µm，横向色差约 3%"],
             ["1× 同轴镜筒", "400–1500 nm 宽带 50:50 分束，总长 246.4 mm，下端 M26×36T，中段 45×45×84 mm（6×M4 深 6，横向 27 / 纵向 27+27），"
              "C 口 17.526 mm（带旋转顶丝），竖直平行折角支管（偏心 49.9 mm，Φ14.2×7.4 + Φ8.0×30.0 mm，内置聚光镜带顶丝）"],
             ["主相机", "ToupTek G3M662M：IMX662 STARVIS 2 单色卷帘快门，1920×1080，2.9 µm，12-bit，"
              "峰值 QE >91%，标准 C 口，可开 960×960 硬件 ROI（0.148 µm/px）"],
             ["标定平台", "实验室纳米级 Z 台，仅标定与采真值时借用，成品不携带"]],
            widths=[3.4, 13.0])
    r.h2("3.2　开发与训练算力")
    r.table("表 4　本机算力（实测）",
            ["项目", "配置"],
            [["CPU", "AMD Ryzen 7 9700X（8 核 16 线程）"],
             ["内存", "32 GB（系统实测 31.2 GB）"],
             ["GPU", "NVIDIA GeForce RTX 4070 Ti SUPER（16 GB 显存）"],
             ["现有环境", "Python 3.14.5（numpy、scipy、onnxruntime）"],
             ["待配置", "Python 3.12（PyTorch CUDA + OpenCV）、VS2022 + CMake + Qt6"]],
            widths=[3.4, 13.0])
    r.p("结论：训练侧算力充足，可在实验室台式机完成 10,000 组仿真预训练与 100–200 个真值视野的微调；"
        "现阶段现场采集与推理直接复用团队现有笔记本电脑，暂不另行采购嵌入式主机。")

    r.h1("四、光机电核心原则")
    r.bullets([
        "**线宽与焦移间隔匹配**，不是线宽越窄越好。蓝端约 19–23 nm、红端约 30–48 nm，"
        "7 颗 LED 通过滤光片划定互不重叠的边界（见《技术方案 V3》第 3 节）。",
        "**空间匀化必选**。7 颗 LED 优先选用 2020/1616 紧凑封装排在 Φ7 mm 内直耦（若用 3535 须加锥形缩束腔），"
        "经 Φ8 mm 匀光棒 + 600 目毛玻璃垂直插入镜筒折角支管 Φ8×30 mm 阶梯口，避免离焦时的波长间横向漂移。",
        "**驱动与防撞**。STM32 + 7 路恒流 PWM 保证切灯亮度一致；物镜工作距仅约 1.8 mm，"
        "手动 Z 台旁必须加机械防撞限位螺钉。"], ordered=True)

    r.h1("五、计算平台与 CNN 工作流")
    r.p("经综合评估成本、装调周期与生态兼容性，现阶段采用“实验室 RTX 台式机标定训练 + 团队现有笔记本电脑现场采集推理”的统一 Windows 工作流（后续如进入独立小型化整机阶段，可平滑迁移至嵌入式主机）。")
    r.table("表 5　两阶段工作流",
            ["阶段", "平台", "任务", "产物"],
            [["阶段 1", "Windows 训练 PC（9700X + RTX 4070 Ti SUPER）",
              "接纳米 Z 台、G3M662M 与 7 色光源；完成传统标定与 AI 反向标定；采真值并训练",
              "calibration.ccal + edof_depth_net.onnx"],
             ["阶段 2", "团队现有笔记本电脑（USB 3.0 直连）",
              "连接 G3M662M 相机与 STM32；运行 C++/Qt6 + ONNX Runtime（CUDA/CPU）推理与 3D 展示",
              "数十毫秒级输出全清晰图、深度图与三维"]],
            widths=[1.8, 6.0, 5.6, 3.0], size=8.5)
    r.bullets([
        "**数据集**：先用公开纹理 + Zemax 色焦移正向仿真 10,000 组做预训练；"
        "再用纳米 Z 台对 20–30 种常见样品（芯片/PCB、量块、磨砂金属、硬币、纤维等）"
        "自动扫采 100–200 个真值视野做微调，消除域偏移。",
        "**分工**：暗场、平场、倍率与 3% 横向色差由传统物理标定严格锁死；"
        "全视场空间变化 PSF 与通道残差由可微成像反向标定反演。",
        "**双引擎**：界面保留“传统反卷积/DFD 基线 vs 物理引导 CNN”一键切换，"
        "兼顾可靠性与答辩说服力。"], ordered=True)

    r.h1("六、决议事项")
    r.table("表 6　决议与分工",
            ["编号", "决议", "责任", "时限"],
            [["R1", "项目技术路线正式切换为 V3 七色分时色差编码；V1/V2 全部归档，不再投入", "项目负责人", "即时"],
             ["R2", "按《技术方案 V3》表 3-2 采购 7 波段 LED 与滤光片，先打样实测光谱", "光学组", "2 周"],
             ["R3", "按《整机组装方案与采购清单 V3》分模块下单，优先 A/B 两组", "硬件组", "1 周"],
             ["R4", "完成 1× 镜筒、G3M662M 相机、物镜的法兰距与倍率实测（刻线尺 100 µm ≈ 675.9 px）", "光学组", "1 周"],
             ["R5", "搭建数字孪生与 7 通道仿真，验证反卷积 + DFD 能否达到 5 µm", "软件组", "2 周"],
             ["R6", "在 Windows 端配置 PyTorch CUDA 训练环境，完成首版 .onnx 导出", "软件组", "3 周"],
             ["R7", "确定演示样品（量块台阶 / MEMS / 硬币）与现场演示脚本", "竞赛统筹", "3 周"]],
            widths=[1.4, 10.6, 2.6, 1.8], size=8.5)

    r.h1("七、下一步工作")
    r.bullets([
        "**硬件侧**：按采购清单下单；到货后先做首日通电自检（见组装方案第 6 章）。",
        "**软件侧**：在现有 9700X + RTX 4070 Ti SUPER 上先搭仿真器与 C++/Qt6 骨架，"
        "硬件未到即可验证成像与测深。",
        "**文档侧**：技术方案、组装方案与本纪要三份文件同步更新，版本号随变更递增。"], ordered=True)

    r.h1("八、附件与文档索引")
    r.table("表 7　配套文档",
            ["编号", "文档", "说明"],
            [["CCM-V3-TR-001", "七色分时照明 · 色差编码超景深显微镜 技术方案（V3.0）", "原理、光路、标定、算法与指标"],
             ["CCM-V3-AS-001", "整机组装方案与硬件/后端采购清单（V3.0）", "装调步骤、BOM 与预算"],
             ["CCM-V3-MR-001", "项目重新对齐与最终定型纪要（V3.0）", "本文件"]],
            widths=[3.2, 8.6, 4.6], size=8.5)

    r.h1("签署")
    r.table(None,
            ["角色", "签字", "日期"],
            [["编制", "", ""], ["审核", "", ""], ["批准", "", ""]],
            widths=[3.0, 9.4, 4.0], size=9, zebra=False)
    r.p("本纪要自签署之日起生效，作为 V3 阶段设计、采购与验收的依据。", indent=False,
        color=GREY)

    r.save(os.path.join(OUTDIR, "项目重新对齐与最终定型纪要_V3.docx"))

# ===========================================================================
# 报告三：整机组装与采购
# ===========================================================================
def report_assembly():
    r = Report(
        title="整机组装方案与硬件 / 后端采购清单",
        subtitle="七色分时色差超景深显微镜 · V3.0 实施版",
        code="CCM-V3-AS-001", version="V3.0",
        org="重庆大学", date="2026 年 12 月")
    r.cover()

    r.section_title("文档控制")
    r.table("表 0-1　文档信息",
            ["项目", "内容", "项目", "内容"],
            [["文档编号", "CCM-V3-AS-001", "版本", "V3.0"],
             ["适用范围", "基于已有物镜、镜筒与相机的整机装调与采购", "替代版本", "V2.0（作废）"],
             ["配套文件", "技术方案 V3（CCM-V3-TR-001）", "预算口径", "不含已有三大件与借用 Z 台"]],
            widths=[2.4, 6.0, 2.4, 5.6], size=8.5)
    r.p("本文件回答三个问题：整机怎么装、一体化外壳怎么做、要买什么。装调部分按“先主链、后光源、再电控、"
        "最后标定”的顺序给出六步，每步都带可检验的判据；外壳部分给出 **V2.1 零外设紧凑集成屏一体机** 的完整结构、"
        "热风道与 CAD 分件方案（外包络 252×367×463 mm，集成 10\" 纯高清非触控屏、前延轨迹球/触控板操控台与 88 mm 竖置 Mac mini + 220V 后舱）；"
        "采购部分按 A/B/C/D/E 五个模块给出型号要点与避坑说明，汇总为初期 3D 打印验证版 4,585–7,135 元（不含 Mac）/ 8,200–11,700 元（含 Mac mini M4 完全体）的分阶段预算。")

    r.h1("一、已有硬件核对")
    r.p("装调前先盘点，避免“装到一半发现接口不对”。四件已有硬件的核对结果如下。")
    r.table("表 1-1　已有硬件核对",
            ["序号", "器件", "已确认核心参数", "装调关键注意项"],
            [["1", "定制色散物镜", "19.6× / NA 0.44，450–650 nm，色焦移 199.08 µm，"
              "WD 1.783–1.982 mm，半视场 100 µm", "工作距仅约 1.8 mm，必须加物理限位防撞；先确认螺纹是 M26×36T 还是 RMS"],
             ["2", "1× 精密同轴镜筒", "400–1500 nm 宽带 50:50 分束，总长 246.4 mm，下端 M26×36T，上端 C 口（带旋转顶丝），"
              "中段 45×45×84 mm（6×M4 深 6），竖直折角支管（偏心 49.9 mm，Φ14.2×7.4 + Φ8.0×30.0 mm，内置聚光镜带顶丝）",
              "内置分束镜与聚光镜，匀光棒齐平插到底（30 mm）用原装顶丝锁紧；M4 固定螺钉旋入 ≤5 mm；LED 外径 ≤Φ50 mm"],
             ["3", "G3M662M 相机", "IMX662 STARVIS 2 单色卷帘快门，1920×1080，2.9 µm，12-bit，USB 3.0，标准 C 口",
              "标准 C 口直连 1× 镜筒（法兰距 17.526 mm），无需接圈；软件顺序切灯配帧读出等待防卷帘串色"],
             ["4", "实验室纳米级 Z 台", "纳米级分辨电动位移台，仅标定阶段借用",
              "成品不携带；标定后撤走，恢复手动载物台"]],
            widths=[1.1, 3.0, 6.6, 5.7], size=8, align="c")

    r.h1("二、整机拓扑")
    r.p("整机为立式布局：光学主链自下而上为“底板 → 手动 Z 粗调 → 手动 XY → 样品 → 物镜 → "
        "镜筒 → 相机”；7 色 LED 经匀光棒垂直顶插入镜筒平行折角支管的 Φ8×30 mm 阶梯口，经 45° 折角进入内置 50:50 分束镜；"
        "电控与计算独立成右路，相机经 USB 3.0 接入团队现有笔记本电脑，STM32 经 USB-串口受控，"
        "12 V 电源单独供电。")
    r.landscape_figure(os.path.join(FIG, "fig_v3_system.png"),
                       "图 2-1　整机系统拓扑：光机主链（左）与电控/计算/显示（右）", width=23.5)
    r.bullets([
        "**Z 轴零运动**：手动 Z 台只在换样时把表面摇进 199 µm 窗口，随后锁死；拍摄期间不动。",
        "**照明竖直顶插零悬臂**：镜筒内置 50:50 分束镜与平行折角支管（偏心 49.9 mm），7 色光垂直插入 Φ8×30 mm 阶梯口，"
        "无水平悬臂弯矩，且与探测光天然共轴、无阴影。",
        "**电控与光机分离**：恒流驱动与电源放在底板一侧，避免发热与振动传到镜筒。",
        "**计算在右路**：相机 USB 3.0 接入现有笔记本电脑；STM32 只负责切灯，不参与图像链路。"], ordered=False)

    r.h1("三、分步装调流程")
    r.p("六步必须按顺序执行，前一步的判据不通过不要进入下一步，否则返工成本会成倍增加。")

    r.h2("Step 1　立柱与主支架固定")
    r.p("目标：把高刚性立式调焦立柱与底板固定，保证 246.4 mm 长镜筒垂直、底面水平。")
    r.bullets([
        "将高刚性立柱（总高 ≥400–450 mm）锁紧在 300×300 mm 光学底板上，立柱垂直度误差 <0.5°。",
        "加工或选购带 6 个 Φ4.5 mm 通孔（横向 27 mm，纵向 15+27+27+15 mm）的 L 型铝转接板，用 M4 螺钉锁紧镜筒正面 6×M4 深 6 mm 盲孔（螺钉旋入深度严禁超过 5 mm）。",
        "把同轴镜筒垂直锁在立柱升降滑块上，镜筒轴线与底板法线平行。"], ordered=True)
    r.p("**判据**：立柱与底板紧固后，用手轻推镜筒无晃动；水平仪气泡居中。")

    r.h2("Step 2　光学主链装配与法兰距校验")
    r.p("目标：物镜、镜筒、相机三段对接，焦面与倍率正确。")
    r.bullets([
        "物镜端：按实际螺纹直接旋入镜筒 M26×36T，或先拧 7 mm 厚 M26→RMS 转接环再装物镜。",
        "相机端：G3M662M 标准 C 口直接旋紧至 1× 镜筒 C 口（法兰距 17.526 mm 严格匹配，无需 CS→C 接圈）。",
        "倍率核验：物镜下放 10 µm 刻线尺，白光照明，读相邻 10 条刻线（100 µm）在 CMOS 上的像素数。",
        "理论值：100 × 19.6 / 2.9 ≈ 675.9 px；实测偏差应在 ±3% 以内。"], ordered=True)
    r.p("**判据**：刻线清晰、无重影；实测倍率落在 656–696 px / 100 µm。")

    r.h2("Step 3　7 色 LED 匀光与 Φ8×30 mm 竖直折角口对接")
    r.callout("关键", [
        "严禁把 7 颗 LED 点阵直接对着 Φ8 mm 孔裸照：芯片在空间上相隔数毫米，"
        "不同颜色会以不同斜角进入物镜入瞳，样品稍有离焦，图像就会产生随波长变化的横向错位伪影。"])
    r.bullets([
        "把 7 颗 LED（优先 2020/1616 封装，正六边形外接圆 ≤Φ7.2 mm 直耦；若选 3535 封装外接圆约 Φ12 mm，须加锥形缩束腔）贴在 Φ24 mm 亚光黑铝基板上，7 路正负极独立引出 14 焊盘。",
        "紧贴一根 Φ8 mm 级石英/K9 六角或方形匀光棒（插入段外径 ≤Φ7.8 mm），出射端贴薄扩散片/600 目毛玻璃并齐平置于 30 mm 插入底端，直接对准镜筒内置聚光镜。",
        "用定制阶梯铝套筒（插入段 Φ7.95×30.0 mm + 限位台阶 Φ14.0×7.0 mm，上部散热模组外径 ≤Φ50 mm 避让主镜筒）垂直插到底后，拧紧支管侧壁原装顶丝锁紧。"], ordered=True)
    r.p("**判据**：分别点亮 455 nm 与 625 nm，在略微离焦时观察刻线十字中心，"
        "横向跳动应 <1 px；若超过，加长匀光棒或加厚毛玻璃。")

    r.h2("Step 4　样品台装配与防撞限位")
    r.p("目标：样品能精确找视野、能摇进工作窗口，且不会撞到物镜。")
    r.bullets([
        "底板上固定手动 XY 微分头平移台（找视野）+ 带手轮锁紧的手动 Z 粗调升降台。",
        "Z 台只用于把样品表面摇进 1.8–2.0 mm 工作窗口，找准后锁死手轮。",
        "在 Z 台旁拧一颗机械限位螺钉，最高顶到物镜前片还剩约 1.65 mm 处即物理卡停。"], ordered=True)
    r.p("**判据**：手动摇到最高点时，限位螺钉先于物镜接触样品；全程无“咔”的碰撞声。")

    r.h2("Step 5　实验室标定与训练数据采集")
    r.p("目标：完成五项标定，采到“Z 不动 7 色输入 ↔ 纳米 Z 台真值”的配对数据集。")
    r.bullets([
        "拆下手动载物台，把纳米级 Z 台放到物镜正下方，接入 Windows 电脑（确保位移台与相机驱动兼容）。",
        "依次完成平场、z(λ) 清晰度曲线、三维 PSF 字典、横向色差网格标定。",
        "采多组配对数据集；在实验室 RTX 电脑上训练，导出 .ccal 与 edof_depth_net.onnx。",
        "将 .ccal 与 .onnx 部署至现场主控笔记本电脑，撤走纳米 Z 台，恢复手动载物台，即成完整可演示系统。"], ordered=True)
    r.p("**判据**：标定残差报告齐备；同一物点在 7 个通道中的清晰度峰位单调、可复现。")

    r.h2("Step 6　电气布线与散热")
    r.bullets([
        "LED 铝基板背部涂导热硅脂，粘铝合金散热片；必要时加 5 V 静音风扇。",
        "风扇装在光源侧散热片上，不要对着镜筒吹，避免气流引起振动。",
        "相机与 STM32 经屏蔽 USB 3.0 线接入笔记本电脑（端口不足或供电偏弱时配独立供电 USB 3.0 扩展坞）。",
        "12 V 恒流电源独立供电并共地；屏蔽线做理线固定。"], ordered=True)
    r.p("**判据**：连续采集 1000 帧无掉帧；开灯 30 min 后镜筒温升 <3 ℃。")

    r.h1("四、V2.1 零外设紧凑一体化外壳设计方案")
    r.p("为使成品在答辩现场具备商用台式精密仪器的外观完整性，并解决展馆 50 Hz 杂散光干扰、镜筒热漂移与多根飞线问题，"
        "整机外壳采用 **“内骨外衣机械解耦 + 三舱分治 + 10\" 集成主屏 + 前延免驱操控台 + 88 mm 竖置 Mac mini 后舱”** 架构，"
        "彻底去除冗余灯饰，初期支持外包工业级 SLA/SLS 塑料 3D 打印快速打样，后期可平滑切换钣金折弯与 CNC 铝合金加工。")

    r.h2("4.1　整机瘦身指标与核心解耦原则")
    r.bullets([
        "**内骨外衣完全解耦**：内部 220×220×12 mm 紧凑铝底板 + 405 mm 立柱 + L 板 + 1× 同轴镜筒构成唯一刚性光学基准；"
        "全部外壳分件仅锁固于底板外扩裙边框，与立柱、镜筒、相机和 LED 保持 ≥5.4–16.3 mm 悬空间隙，拆罩维护或开关暗室门均不触碰光路，确保 `.ccal` 标定长期有效。",
        "**极致小型化包络**：底板由 300×300 mm 压缩为 220×220 mm，后舱改用 Mac mini M4/M6 竖置贴背布局（深度从 150 mm 砍至 88 mm），"
        "整机外包络收紧至 **252(宽) × 367(深) × 463(高) mm**（含 51 mm 前延操控台，占地仅 925 cm²，较初版方案缩减 37.3%）。",
        "**专为 macOS 优化的零外设交互**：因 macOS 原生不支持外接电容触控屏，前脸 15° 微倾无缝嵌入 **10\" 纯高清非触控 IPS 屏**（无反光、不留指纹、实时四分屏显示原图/EDOF/深度/3D）；"
        "底座前延 51 mm 微倾 12° 一体操控台内嵌 **Φ22 光学轨迹球 + 工业迷你触控板 + 4 颗实体功能键 + 铝阻尼飞梭**（全 USB-HID 免驱直连 Mac），插一根 220 V 电源线即可零外设独立运行。",
        "**双向独立强排热风道**：上舱 LED 散热片与主镜筒间设 2 mm 隔热板，顶部外壳硅胶减振安装 45 mm 5 V 抽风扇垂直排热；"
        "立柱后缘与后舱之间保留 **14 mm 空气隔热夹层**，后舱内部集成 220 V IEC C14 输入与安全分电盒、30 mm 超薄 12 V/6 A 开关电源、竖置 Mac mini（底部 16 mm 进出风导流）及背板双 70 mm 静音强排风扇，彻底杜绝热风回流光机导致镜筒温升超 3 ℃。",
        "**暗室遮光与防撞标定兼顾**：前下暗室舱内壁粘贴光学植绒吸光纸，配磁吸 L 型迷宫遮光前门与下沿毛刷避让槽（与操控台错位留 2.0 mm 防刮隙）；"
        "内置微动门控暖白换样灯（开门自动亮起看清 1.90 mm 工作距，关门采集瞬间物理断电）；前门净开口 204×130 mm，实验室标定可直接换入纳米电动 Z 台。"], ordered=False)

    r.landscape_figure(os.path.join(FIG, "fig_v3_enclosure_views.png"),
                       "图 4-1　V2.1 零外设紧凑集成屏一体机工程三视图与双向独立热风道剖面示意图", width=25.0)
    r.landscape_figure(os.path.join(FIG, "fig_v3_enclosure_render_sheet.png"),
                       "图 4-2　V2.1 外壳三视角 1:1 精确 CAD 3D 渲染（合盖主视图 / 掀罩看光路 / 后背板看 88 mm 竖置 Mac 舱）", width=25.0)

    r.h2("4.2　8 大可制造 CAD 分件与间隙校验")
    r.p("全套外壳均按均厚（3.5–4 mm）平直折弯面与对接止口设计，已同步输出二进制 STL（3D 打印直出）、"
        "ISO 10303-21 AP214 B-Rep STEP 实体（Fusion 360 / SolidWorks / 嘉立创钣金 CNC 直开）"
        "与 Fusion 360 原生参数化建模脚本（位于 `03_硬件资料/04_整机外壳与3D模型/`）。")
    r.table("表 4-1　V2.1 外壳分件清单与工艺路线",
            ["编号", "分件名称", "外包络/mm", "初期验证工艺", "后期精装工艺", "关键功能要点"],
            [["01", "底座裙边围框", "252×310×24", "外包 SLA 树脂", "1.5 mm 钣金喷塑", "外壳唯一安装基座；两侧隐藏搬运扣手"],
             ["02", "88 mm 紧凑后舱主箱", "244×88×266", "外包 SLA/尼龙", "1.5 mm 钣金喷塑", "竖置 Mac 导轨 + 220V 隔板 + 侧进风百叶"],
             ["02b", "后舱快拆维护背板", "244×12×266", "外包 SLA/亚克力", "1.5 mm 钣金喷塑", "220V 品字座 / Mac 窗 / 备用 USB3 / 双 70 风扇"],
             ["03", "上舱后半主脊柱壳", "244×108×432", "外包 SLA 珍珠白", "钣金喷塑/尼龙", "内置 2 mm LED-镜筒隔热板与对接止口"],
             ["04", "上舱前半快拆罩", "244×106×296", "外包 SLA 珍珠白", "钣金喷塑/SLA", "15° 10\" 纯高清屏框、顶抽风扇位，10s 掀开"],
             ["05", "暗室样品舱主框架", "244×150×138", "3 mm 哑光黑亚克力", "黑化钣金+植绒", "内贴植绒消光；204×130 mm 标定大开口"],
             ["06", "磁吸暗室遮光前门", "212×18×128", "3 mm 哑光黑亚克力", "黑亚克力/铝框", "L 型防漏光迷宫 + 毛刷槽 + 2 mm 控台避让隙"],
             ["07", "前延微倾一体操控台", "248×51×25", "外包 SLA 树脂", "CNC 阳极氧化铝", "微倾 12°；集成轨迹球 + 触控板 + 4 键 + 飞梭"]],
            widths=[1.0, 3.0, 2.5, 2.8, 2.7, 4.4], size=7.8, align="cccccc")

    r.table("表 4-2　V2.1 自动化几何与零干涉间隙校验（全部通过）",
            ["校验项", "设计实测值", "工程判据与说明"],
            [["主镜筒右缘 ↔ LED Φ44 散热片净距", "5.40 mm", "含 2 mm 隔热挡板，零机械干涉"],
             ["405 mm 立柱后缘 ↔ 后舱前隔热壁", "14.00 mm", "独立空气隔热夹层，阻断 Mac/220V 导热"],
             ["定制色散物镜工作距（WD）", "1.90 mm", "精准落于 1.783–1.982 mm 焦窗内"],
             ["G3M662M 相机顶面 ↔ 上罩顶盖", "12.50 mm", "充裕容纳顶部弯头 USB 3.0 屏蔽线"],
             ["15° 集成 10\" 屏背面 ↔ 相机/镜筒", "16.34 mm", "充裕容纳 HDMI/供电排线，全程零接触"],
             ["磁吸暗室门底沿 ↔ 前延操控台顶面", "2.00 mm", "高低错位，开门操作与标定零刮擦"]],
            widths=[5.6, 2.6, 8.2], size=8.2, align="lcl")

    r.h1("五、采购清单")
    r.p("按模块分为 A（计算/连接）、B（照明/电控）、C（光机结构）、D（标定/演示）、E（V2.1 外壳与零外设交互）五组。"
        "价格为 2026 年 12 月参考区间，下单前需二次询价。")

    r.h2("A　后端计算、推理与连接附件")
    r.table("表 5-1　A 组：主控算力与连接附件",
            ["序号", "器材", "推荐规格", "数量", "参考单价", "说明"],
            [["A1", "主控计算机（阶段 1 / 2）", "初期复用团队现有笔记本；完全体内置 Mac mini M4/M6（127×127×50 mm，16G）", "1 台", "0（复用）/\n3,600–4,000", "后舱已预留 88 mm 竖置专用风道舱与 220V 内部供电"],
             ["A2", "独立供电 USB 3.0 扩展坞", "USB-C/USB-A 10 Gbps 转 4×USB-A 3.2，**必须带外接供电口**", "1 个", "150", "收束相机、STM32 与操控台 HID 输入，防供电不足掉帧"],
             ["A3", "高柔屏蔽 USB 3.0 线", "带磁环双屏蔽，0.5–1.5 m（弯头优先）", "2 根", "45/根", "机内短走线防 960×960 采集丢帧与 PWM 干扰"],
             ["A4", "训练 PC", "团队现有 RTX Windows 电脑（9700X + RTX 4070 Ti SUPER）", "复用", "0", "仅标定、采真值与 CNN 训练"]],
            widths=[1.0, 2.6, 5.6, 1.1, 2.1, 4.0], size=7.8, align="cccccc")

    r.h2("B　7 色分时照明与电控")
    r.table("表 5-2　B 组：照明与电控",
            ["序号", "器材", "规格建议", "数量", "参考单价", "说明"],
            [["B1", "7 波段大功率 LED", "2020/1616 陶瓷封装优先（如 LUXEON CZ/C）：455、475、505、525、PC-Lime、PC-Amber、620+635 nm（3535 须配缩束腔）", "各 5 颗", "合计约 200", "CH7 建议 620+635 nm 双珠串联展宽光谱"],
             ["B2", "7 色合束铝基板", "Φ24–28 mm 亚光黑阻焊圆板，1+6 对称阵，7 路独立 14 焊盘（嘉立创打样 5 片）", "1 批", "约 50", "Buck 恒流驱动严禁画共阳/共阴"],
             ["B3", "带通滤光片组", "460/20、480/20、500/25、525/25、550/30、585/35、625/45 nm；初版至少配 550 与 585 两片", "2–7 片", "150–250/片", "贴于对应灯珠上方并加黑色微遮光格栅"],
             ["B4", "Φ8 匀光棒 + 毛玻璃", "熔石英/K9 六角或方棒（等效外径 ≤7.8 mm，长 50–80 mm）+ Φ8 毛玻璃", "各 2 个", "约 180", "必须采购，消除离焦横向漂移"],
             ["B5", "Φ8 竖直插接阶梯套筒", "阳极氧化黑铝：下插段 Φ7.95×30 mm + 限位台阶 Φ14.0×7 mm，上部外径 ≤Φ50 mm", "1 套", "约 150", "精准匹配 STEP 阶梯孔并避让主镜筒"],
             ["B6", "单片机主控板", "STM32F103C8T6/F401 核心板 + CH340/CP2102", "2 套", "约 40", "微秒级切灯、PWM 调光兼操控台 USB-HID 按键模拟"],
             ["B7", "7 路恒流驱动", "PT4115/AL8860/CN5711 模块，PWM 调光，单路 700 mA–1 A", "7 路", "约 80", "严禁电阻限流或 IO 直推"],
             ["B8", "LED 太阳花散热片与硅脂", "Φ44 mm 太阳花铝散热片（≤Φ50 mm 防干涉）+ 导热硅脂", "1 套", "约 20", "12V 内置开关电源与抽风扇统一归入 E4 后舱套件"]],
            widths=[1.0, 2.8, 5.4, 1.1, 2.3, 3.8], size=7.8, align="cccccc")

    r.h2("C　光机结构与支撑")
    r.table("表 5-3　C 组：光机结构",
            ["序号", "器材", "规格建议", "数量", "参考单价", "说明"],
            [["C1", "紧凑调焦立柱 + 底板", "220×220×12 mm 紧凑铝光学底板 + 40×40 高刚性立柱（总高 ≥405 mm）+ 齿条升降滑台（带锁紧）", "1 套", "约 600", "适配 V2.1 紧凑外壳与 246.4 mm 长镜筒"],
             ["C2", "镜筒 6 孔 L 型固定板", "铝合金 L 型转接板，6×Φ4.5 通孔（横向 27，纵向 27+27），对接镜筒 6×M4 深 6 盲孔", "1 块", "约 100", "配长度匹配的 M4 螺钉，旋入深度严格 ≤5 mm"],
             ["C3", "手动 XY 平移台", "60×60 mm 交叉滚柱燕尾滑台，微分头 ±6.5 mm", "1 台", "约 280", "视场仅 Φ0.2 mm，没有 XY 很难对准"],
             ["C4", "带锁紧手动 Z 台", "60×60 mm，行程 10 mm，精度 0.01 mm，带锁紧与防撞柱", "1 台", "约 260", "把样品细调进 199 µm 窗口"],
             ["C5", "紧固螺钉套件", "M3/M4/M6 不锈钢黑化内六角螺钉盒与垫片", "1 套", "约 40", "标准 C 口直连，无需 5 mm CS→C 接圈"]],
            widths=[1.0, 2.8, 5.6, 1.0, 2.2, 3.8], size=7.8, align="cccccc")

    r.h2("D　标定件与演示样品")
    r.table("表 5-4　D 组：标定与演示",
            ["序号", "器材", "规格建议", "数量", "参考单价", "用途"],
            [["D1", "显微测微尺", "玻璃分划板，最小分度 10 µm（USAF-1951 更好）", "1 片", "约 120", "实测倍率 + 标定横向色差"],
             ["D2", "漫反射白板", "PTFE 标准白板，30×30 mm", "1 块", "约 150", "平场与均匀性"],
             ["D3", "镀银反射镜 + 针孔片", "λ/10 镀保护银镜 + 5 µm 针孔（或 0.5–1 µm 微球）", "各 1", "约 250", "扫 z(λ) 与三维 PSF"],
             ["D4", "台阶演示件", "1.00 mm 与 1.08 mm 量块研合（80 µm 台阶），或 MEMS 沟槽", "1 套", "约 150", "展示全清晰与定量测高"]],
            widths=[1.0, 2.8, 5.6, 1.0, 2.2, 3.8], size=7.8, align="cccccc")

    r.h2("E　V2.1 紧凑外壳、集成主屏、零外设操控台与 220V 后舱")
    r.table("表 5-5　E 组：V2.1 外壳与零外设人机交互模组",
            ["序号", "器材", "规格建议", "数量", "参考单价", "说明"],
            [["E1", "8 大外壳分件加工", "初期：嘉立创 SLA 树脂 3D 打印（01–04/07）+ 3 mm 哑光黑亚克力激光切割（05/06）；后期：1.5 mm 钣金喷塑 + CNC 操控台", "1 套", "750–1,050（3D）\n1,100–1,600（钣金）", "按 STEP/STL 分件直发加工，暗室用亚克力更平更省"],
             ["E2", "10\" 纯高清非触控屏", "9.7\"–10.1\" IPS 裸屏（1920×1200 或 2.5K）+ 超薄 HDMI/Type-C 驱动板 + 弯头短线", "1 套", "220–380", "无触控反光层、无指纹，适配 macOS，15° 嵌装"],
             ["E3", "前延免驱操控台器件", "Φ22–25 嵌入式 USB 光学轨迹球（90–180）+ 工业迷你触控板（60–120）+ 4 键微动/EC11 铝飞梭/小 PCB（45–80）", "1 套", "195–380", "全 USB-HID 原生免驱直连 Mac；轨迹球/触控板二选一可压至 120–230"],
             ["E4", "220V 分电、内置电源与散热辅料", "明纬 LRS-75-12 超薄 30 mm 电源（55–75）+ IEC C14 带开关保险座与绝缘分电盒（35–60）+ 2×70 mm & 1×45 mm 静音风扇（65–110）+ 植绒吸光纸/门控灯与微动/钕磁铁/毛刷/铜螺母/铭牌（85–140）", "1 套", "240–385", "内置供电消除电源砖，双向独立强排防镜筒热漂"]],
            widths=[1.0, 2.8, 5.4, 1.0, 2.4, 3.8], size=7.8, align="cccccc")

    r.h1("六、预算汇总")
    r.table("表 6-1　分模块预算与整机分阶段合计",
            ["模块 / 配置阶段", "预算区间/元", "说明"],
            [["A 计算连接附件（不含 Mac）", "240–300", "独立供电 Hub、高柔屏蔽 USB 3.0 线（初期复用现有笔记本）"],
             ["B 7 色照明与电控", "1,440–2,340", "含定制滤光片；初版先配 2 片关键滤光片可压到约 600"],
             ["C 紧凑光机结构与载物台", "1,100–1,600", "220×220 底板、405 mm 立柱、L 板、XY/Z 手动台"],
             ["D 标定件与演示样品", "400–700", "测微尺、白板、反射镜、量块台阶"],
             ["E1 外壳与零外设交互（初期 3D 打印版）", "1,405–2,195", "SLA+亚克力外壳、10\" 非触控屏、操控台、220V/超薄电源/双风扇"],
             ["E2 外壳与零外设交互（后期钣金/CNC 版）", "1,755–2,745", "1.5 mm 钣金喷塑 + CNC 阳极操控台，国赛精装质感"],
             ["**合计 1：初期 3D 打印验证整机（不含 Mac）**", "**4,585–7,135**", "A–D + E1（首版精简滤光片与操控台最低可压至约 3,600 元落地）"],
             ["**合计 2：后期钣金/CNC 精装整机（不含 Mac）**", "**4,935–7,685**", "A–D + E2（先用 3D 打印完成温升与标定验证后再转钣金/CNC）"],
             ["**合计 3：零外设独立一体机完全体（含 Mac mini M4）**", "**8,200–11,700**", "叠加全新 Mac mini M4 16G（3,600–4,000 元），单根 220V 线开机即用"]],
            widths=[5.8, 3.2, 7.4], size=8.0, align="lcl")
    r.p("采购建议分三批：第一批 A2–A3 与 B 组（约 1,680–2,640 元），先把“7 色切灯 + 相机采集 + 推理”链路跑通；"
        "第二批 C、D 两组完成光机装配与五项标定；第三批下单 E1（约 1,405–2,195 元）完成紧凑一体机集成与 30 min 满载温升验证，确认无误后赛前再视需要升级钣金/CNC 外壳与内置 Mac mini。")

    r.h1("七、首日通电自检清单")
    r.table("表 7-1　通电自检",
            ["序号", "检查项", "方法与判据"],
            [["1", "相机不丢帧与无串色", "ROI 960×960、12-bit 连续采集 1000 帧，无丢帧、无条纹干扰，顺序切灯无卷帘串色"],
             ["2", "防撞可靠", "Z 台摇到最高点，限位螺钉在距物镜前端 >1.5 mm 处卡死"],
             ["3", "法兰距与像圆", "全亮白光看测微尺，中心与边缘清晰度一致，960×960 ROI（对角线 1358 px）完整内接于 Φ200 µm 有效像圆"],
             ["4", "切灯响应", "STM32 串口发指令，7 通道依次点亮/熄灭延迟 <1 ms；7 色峰值灰度尽量落在 2500–3500 ADU"],
             ["5", "轴向偏心", "分别点 455 nm 与 625 nm，略离焦时十字中心横向跳动 <1 px"],
             ["6", "暗箱遮光与门控灯", "关门采集时门控换样灯可靠物理断开，单帧暗场均值与标准差无环境漏光异常"],
             ["7", "满载热隔离验证", "Mac mini 推理 + 7 色连续点灯 30 min 后，实测 1× 同轴镜筒温升 <3 ℃"]],
            widths=[1.2, 3.4, 11.8], size=8.2, align="c")

    r.h1("八、关键禁忌")
    r.table("表 8-1　最容易犯的六个错误",
            ["禁忌", "后果", "正确做法"],
            [["LED 点阵裸照 Φ8 孔", "离焦时波长间横向漂移，深度图错位", "匀光棒 + 毛玻璃 + 套筒"],
             ["卷帘快门异步切灯", "上下行曝光跨色带，图像出现横纹串扰", "切灯稳定后等待完整帧读出或丢弃首帧再采洁净帧"],
             ["电阻限流或 IO 直推 LED", "切灯亮度不一致，标定失效", "7 路恒流驱动 + PWM"],
             ["Z 台无机械限位", "顶碎物镜前片（工作距仅 1.8 mm）", "限位螺钉物理卡停"],
             ["外壳与镜筒/立柱刚性连接", "拆装外壳碰偏光路，.ccal 标定文件作废", "内骨外衣完全解耦，外壳只锁底座外框"],
             ["给 Mac 配外接电容触控屏", "macOS 原生不支持多点触控，体验卡顿且留指纹", "10\" 纯高清非触控屏 + 前延免驱轨迹球/触控板/实体键"]],
            widths=[4.6, 6.4, 5.4])

    r.h1("附录　接口与尺寸速查")
    r.table("表 A-1　关键尺寸",
            ["项目", "数值"],
            [["物镜接口", "M26×36T（M26×0.706），下端外径 Φ39.6 mm"],
             ["镜筒", "1× 近红外/可见光（400–1500 nm，50:50），总长 246.4 mm（不含 4 mm C 口螺纹为 242.4 mm）"],
             ["相机接口", "标准 C 口，外径 Φ25.40 mm，法兰距 17.526 mm（带旋转锁紧顶丝，直连无需接圈）"],
             ["镜筒安装", "中段 45×45×84 mm 方体，正面 6×M4 深 6 mm（横向 27，纵向 15+27+27+15，旋入 ≤5 mm）"],
             ["同轴照明口", "竖直折角支管（偏心 49.9 mm，长 89.7 mm），Φ14.2×7.4 + Φ8.0×30.0 mm（内置聚光镜、带顶丝，LED 外径 ≤Φ50 mm）"],
             ["工作距", "1.783–1.982 mm，窗口 199 µm"],
             ["有效视场", "Φ0.2 mm（像圆约 3.92 mm / 1352 px）；960×960 ROI 对应 142×142 µm（0.148 µm/px）"],
             ["相机 ROI", "960×960（硬件开窗，卷帘快门软件顺序切灯）"]],
            widths=[4.6, 11.8])

    r.save(os.path.join(OUTDIR, "整机组装方案与采购清单_V3.docx"))


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    report_tech()
    report_minutes()
    report_assembly()
