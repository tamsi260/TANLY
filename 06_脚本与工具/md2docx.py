# -*- coding: utf-8 -*-
"""md2docx.py — 把 Markdown 转成中文技术文档风格的 DOCX。

用法:
    python md2docx.py input.md [output.docx]
    python md2docx.py --all <root>          # 递归转换 root 下所有 .md

支持: 标题 / 表格 / 列表 / 代码块 / 引用与 GitHub 提示框 / 图片 / 链接 /
     粗体斜体行内代码 / $LaTeX$ 行内公式(转 Unicode 上下标) / 分隔线。
"""
import os
import re
import sys
import datetime

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.opc.constants import RELATIONSHIP_TYPE as RT

try:
    from PIL import Image
except Exception:                                    # pragma: no cover
    Image = None

FONT_CN = "宋体"
FONT_HEAD = "黑体"
FONT_EN = "Times New Roman"
FONT_MONO = "Consolas"

NAVY = RGBColor(0x1F, 0x38, 0x64)
BLUE = RGBColor(0x2E, 0x5F, 0xA3)
GREY = RGBColor(0x59, 0x59, 0x59)
MIDGREY = RGBColor(0x80, 0x80, 0x80)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

PAGE_W = 16.6          # cm, 可用正文宽度
BODY_SIZE = 10.5

ALERT_LABEL = {"IMPORTANT": "重要", "NOTE": "说明", "WARNING": "注意",
               "TIP": "提示", "CAUTION": "注意"}

# ---------------------------------------------------------------------------
# 底层 docx 工具
# ---------------------------------------------------------------------------


def _set_fonts(run, cn=FONT_CN, en=FONT_EN):
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)


def add_run(p, text, size=BODY_SIZE, bold=False, italic=False, color=None,
            cn=FONT_CN, en=FONT_EN, sup=False, sub=False, underline=False):
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if underline:
        r.font.underline = True
    if sup:
        r.font.superscript = True
    if sub:
        r.font.subscript = True
    if color is not None:
        r.font.color.rgb = color
    _set_fonts(r, cn, en)
    return r


def add_hyperlink(p, url, text, size=BODY_SIZE, color=BLUE):
    part = p.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    for tag, val in (("w:color", None),):
        pass
    c = OxmlElement("w:color"); c.set(qn("w:val"), "2E5FA3"); rPr.append(c)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rPr.append(u)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(int(size * 2))); rPr.append(sz)
    rf = OxmlElement("w:rFonts")
    rf.set(qn("w:ascii"), FONT_EN); rf.set(qn("w:hAnsi"), FONT_EN)
    rf.set(qn("w:eastAsia"), FONT_CN)
    rPr.append(rf)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    link.append(r)
    p._p.append(link)


def shade_par(p, fill):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def border_par(p, edges=("bottom",), color="D9D9D9", sz=6):
    pPr = p._p.get_or_add_pPr()
    pbdr = pPr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        pPr.append(pbdr)
    for e in edges:
        el = OxmlElement("w:" + e)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "4")
        el.set(qn("w:color"), color)
        pbdr.append(el)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_margins(table, top=40, bottom=40, left=80, right=80):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for name, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement("w:" + name)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def set_col_width(table, widths_cm):
    tblPr = table._tbl.tblPr
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
    tw.set(qn("w:type"), "dxa")
    tblPr.append(tw)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    grid = table._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths_cm):
        gc.set(qn("w:w"), str(int(w * 567)))
    for row in table.rows:
        for cell, w in zip(row.cells, widths_cm):
            cell.width = Cm(w)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader")
    h.set(qn("w:val"), "true")
    trPr.append(h)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


# ---------------------------------------------------------------------------
# 行内渲染
# ---------------------------------------------------------------------------
SYM = {
    "times": "×", "mu": "µ", "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥",
    "approx": "≈", "pm": "±", "mp": "∓", "Delta": "Δ", "delta": "δ",
    "lambda": "λ", "sigma": "σ", "alpha": "α", "beta": "β", "theta": "θ",
    "Omega": "Ω", "Phi": "Φ", "phi": "φ", "pi": "π", "infty": "∞",
    "cdot": "·", "ldots": "…", "cdots": "…", "circ": "°", "sim": "~",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "propto": "∝",
    "partial": "∂", "sum": "∑", "int": "∫", "neq": "≠", "equiv": "≡",
    "dots": "…", "quad": " ", "qquad": "  ", "%": "%", " ": " ",
    ",": " ", ";": " ", "!": "", ":": " ", "_": "_", "&": "",
    "big": "", "Big": "", "bigl": "", "bigr": "", "left": "", "right": "",
    "displaystyle": "", "limits": "", "text": "", "mathrm": "", "mathbb": "",
    "operatorname": "", "lvert": "|", "rvert": "|", "vert": "|",
}


def read_group(s, i):
    """读取 {..} 或单个字符/命令, 返回 (内容, 新位置)."""
    n = len(s)
    while i < n and s[i] == " ":
        i += 1
    if i >= n:
        return "", i
    if s[i] == "{":
        depth = 0
        j = i
        while j < n:
            if s[j] == "{":
                depth += 1
            elif s[j] == "}":
                depth -= 1
                if depth == 0:
                    return s[i + 1:j], j + 1
            j += 1
        return s[i + 1:], n
    if s[i] == "\\":
        j = i + 1
        if j < n and s[j].isalpha():
            k = j
            while k < n and s[k].isalpha():
                k += 1
            return SYM.get(s[j:k], s[j:k]), k
        return SYM.get(s[j], s[j]) if j < n else "", j + 1
    return s[i], i + 1


def tex_segments(s):
    """把 LaTeX 行内公式拆成 [(text, mode)], mode ∈ {'', 'sup', 'sub'}."""
    out = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == "\\":
            j = i + 1
            if j < n and s[j].isalpha():
                k = j
                while k < n and s[k].isalpha():
                    k += 1
                name = s[j:k]
                if name in ("text", "mathrm", "mathbb", "operatorname"):
                    if k < n and s[k] == "{":
                        content, ni = read_group(s, k)
                        out.extend(tex_segments(content))
                        i = ni
                        continue
                    i = k
                    continue
                if name == "frac":
                    a, ni = read_group(s, k)
                    b, ni2 = read_group(s, ni)
                    out.append((a + "/" + b, ""))
                    i = ni2
                    continue
                if name == "sqrt":
                    a, ni = read_group(s, k)
                    out.append(("√(" + a + ")", ""))
                    i = ni
                    continue
                if name in ("big", "Big", "bigl", "bigr", "left", "right"):
                    i = k
                    continue
                repl = SYM.get(name, name)
                if repl:
                    out.append((repl, ""))
                i = k
                continue
            else:
                ch = s[j] if j < n else ""
                out.append((SYM.get(ch, ch), ""))
                i = j + 1
                continue
        if c in "^_":
            grp, ni = read_group(s, i + 1)
            sub = tex_segments(grp)
            mode = "sup" if c == "^" else "sub"
            for t, m in sub:
                out.append((t, mode if not m else m))
            i = ni
            continue
        if c == "{":
            grp, ni = read_group(s, i)
            out.extend(tex_segments(grp))
            i = ni
            continue
        if c == "}":
            i += 1
            continue
        if c == "~":
            out.append((" ", ""))
            i += 1
            continue
        out.append((c, ""))
        i += 1
    merged = []
    for t, m in out:
        if merged and merged[-1][1] == m:
            merged[-1] = (merged[-1][0] + t, m)
        else:
            merged.append((t, m))
    return merged


TOKEN_RE = re.compile(
    r"(`[^`\n]+`)"
    r"|(\*\*[^*\n]+?\*\*)"
    r"|(\*[^*\s][^*\n]*?\*)"
    r"|(\[[^\]\n]+\]\([^)\n]+\))"
    r"|(\$[^$\n]+\$)"
    r"|(<br\s*/?>)"
    r"|(<sup>.*?</sup>)"
    r"|(<sub>.*?</sub>)"
)


def add_inline(p, text, size=BODY_SIZE, bold=False, italic=False,
               color=None, cn=FONT_CN):
    text = re.sub(r"<!--.*?-->", "", text)
    text = re.sub(r"</?(?!br\b|sup\b|sub\b)[a-zA-Z][^>]*>", "", text)
    pos = 0
    for m in TOKEN_RE.finditer(text):
        if m.start() > pos:
            add_run(p, text[pos:m.start()], size, bold, italic, color, cn=cn)
        tok = m.group(0)
        if tok.startswith("`"):
            add_run(p, tok[1:-1], size - 1, bold=False, italic=False,
                    color=RGBColor(0xA3, 0x15, 0x15), cn=FONT_MONO,
                    en=FONT_MONO)
        elif tok.startswith("**"):
            add_inline(p, tok[2:-2], size, True, italic, color, cn)
        elif tok.startswith("*"):
            add_inline(p, tok[1:-1], size, bold, True, color, cn)
        elif tok.startswith("["):
            mm = re.match(r"\[([^\]]+)\]\(([^)]+)\)", tok)
            label, url = mm.group(1), mm.group(2)
            add_hyperlink(p, url, strip_md(label), size)
        elif tok.startswith("$"):
            body = tok[1:-1]
            for seg, mode in tex_segments(body):
                if not seg:
                    continue
                add_run(p, seg, size * 0.78 if mode else size, bold,
                        italic=(mode == ""), color=color, cn=cn,
                        sup=(mode == "sup"), sub=(mode == "sub"))
        elif tok.lower().startswith("<br"):
            p.add_run().add_break()
        elif tok.lower().startswith("<sup>"):
            add_run(p, strip_md(re.sub(r"</?sup>", "", tok)), size * 0.78,
                    bold, italic, color, cn=cn, sup=True)
        elif tok.lower().startswith("<sub>"):
            add_run(p, strip_md(re.sub(r"</?sub>", "", tok)), size * 0.78,
                    bold, italic, color, cn=cn, sub=True)
        pos = m.end()
    if pos < len(text):
        add_run(p, text[pos:], size, bold, italic, color, cn=cn)


def strip_md(s):
    s = re.sub(r"<!--.*?-->", "", s)
    s = re.sub(r"</?(?!br\b)[a-zA-Z][^>]*>", "", s)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\*\*([^*]*)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]*)\*", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\$([^$]*)\$", r"\1", s)
    return s.strip()


def visual_len(s):
    s = strip_md(s)
    return sum(2 if ord(ch) > 0x2E80 else 1 for ch in s)


# ---------------------------------------------------------------------------
# 块解析
# ---------------------------------------------------------------------------
def is_table_sep(line):
    s = line.strip()
    return bool(re.match(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?$", s))


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    # 保护 $...$ 与 `...` 内部的竖线, 避免公式 |dz/dλ| 被当成列分隔
    cells, buf = [], []
    in_math = in_code = False
    for ch in s:
        if ch == "$":
            in_math = not in_math
            buf.append(ch)
        elif ch == "`":
            in_code = not in_code
            buf.append(ch)
        elif ch == "|" and (in_math or in_code):
            buf.append("\x00")
        elif ch == "|":
            cells.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    cells.append("".join(buf))
    return [c.replace("\x00", "|").strip() for c in cells]


def parse_blocks(text):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        # 代码块
        m = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if m:
            fence = m.group(1)[0] * 3
            lang = m.group(2).strip().strip("`~").strip()
            i += 1
            buf = []
            while i < n and not re.match(r"^\s*" + re.escape(fence[0]) + r"{3,}\s*$", lines[i]):
                buf.append(lines[i])
                i += 1
            i += 1
            blocks.append(("code", (lang, "\n".join(buf))))
            continue
        # 标题
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            blocks.append(("h", (len(m.group(1)), m.group(2).strip())))
            i += 1
            continue
        # 分隔线
        if re.match(r"^\s*([-*_])\s*(\1\s*){2,}$", line):
            blocks.append(("hr", None))
            i += 1
            continue
        # 表格
        if line.strip().startswith("|") and i + 1 < n and is_table_sep(lines[i + 1]):
            header = split_row(line)
            aligns = []
            for c in split_row(lines[i + 1]):
                c = c.strip()
                if c.startswith(":") and c.endswith(":"):
                    aligns.append("center")
                elif c.endswith(":"):
                    aligns.append("right")
                elif c.startswith(":"):
                    aligns.append("left")
                else:
                    aligns.append("left")
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            blocks.append(("table", (header, aligns, rows)))
            continue
        # 引用
        if line.strip().startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.append(("quote", buf))
            continue
        # 列表
        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", line)
        if m:
            indent = len(m.group(1))
            ordered = bool(re.match(r"\d", m.group(2)))
            start = int(re.match(r"(\d+)", m.group(2)).group(1)) if ordered else 1
            items = []
            while i < n:
                mm = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", lines[i])
                if mm:
                    items.append((len(mm.group(1)), mm.group(3)))
                    i += 1
                elif lines[i].strip() and lines[i].startswith("  "):
                    if items:
                        items[-1] = (items[-1][0], items[-1][1] + " " + lines[i].strip())
                    i += 1
                else:
                    break
            blocks.append(("list", (ordered, start, items)))
            continue
        # 图片独占一段
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", line.strip())
        if m:
            blocks.append(("img", (m.group(1), m.group(2))))
            i += 1
            continue
        # 普通段落
        buf = [line.strip()]
        i += 1
        while i < n:
            l = lines[i]
            if not l.strip():
                break
            if re.match(r"^(#{1,6})\s+", l) or l.strip().startswith(">") \
                    or re.match(r"^\s*(`{3,}|~{3,})", l) \
                    or re.match(r"^(\s*)([-*+]|\d+[.)])\s+", l) \
                    or (l.strip().startswith("|") and i + 1 < n and is_table_sep(lines[i + 1])) \
                    or re.match(r"^!\[[^\]]*\]\([^)]+\)\s*$", l.strip()) \
                    or re.match(r"^\s*([-*_])\s*(\1\s*){2,}$", l):
                break
            buf.append(l.strip())
            i += 1
        text_p = ""
        for seg in buf:
            if not text_p:
                text_p = seg
            elif re.search(r"[A-Za-z0-9]$", text_p) and re.match(r"^[A-Za-z0-9]", seg):
                text_p += " " + seg
            else:
                text_p += seg
        blocks.append(("p", text_p))
    return blocks


# ---------------------------------------------------------------------------
# 渲染
# ---------------------------------------------------------------------------
def build_doc(md_path, out_path):
    raw = open(md_path, encoding="utf-8", errors="replace").read()
    blocks = parse_blocks(raw)

    # 标题: 第一个 H1
    title, subtitle = None, None
    body = []
    seen_title = False
    for idx, (kind, val) in enumerate(blocks):
        if kind == "h" and val[0] == 1 and not seen_title:
            title = val[1]
            seen_title = True
            continue
        body.append((kind, val))
    if not title:
        title = os.path.splitext(os.path.basename(md_path))[0]
    # 副标题: 紧随标题、以 —— 开头的二级标题
    if body and body[0][0] == "h" and body[0][1][0] == 2 and body[0][1][1].startswith("——"):
        subtitle = body[0][1][1]
        body = body[1:]

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = FONT_EN
    st.font.size = Pt(BODY_SIZE)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
    st.paragraph_format.line_spacing = 1.5
    st.paragraph_format.space_after = Pt(3)

    for lvl, size in ((1, 15), (2, 12.5), (3, 11)):
        s = doc.styles["Heading %d" % lvl]
        s.font.name = FONT_EN
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = NAVY
        s.element.rPr.rFonts.set(qn("w:eastAsia"), FONT_HEAD)
        s.paragraph_format.space_before = Pt({1: 16, 2: 10, 3: 8}[lvl])
        s.paragraph_format.space_after = Pt({1: 7, 2: 5, 3: 4}[lvl])
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.line_spacing = 1.25

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin, sec.bottom_margin = Cm(2.3), Cm(2.1)
    sec.different_first_page_header_footer = False

    # 页眉
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    short = title if len(title) <= 30 else title[:29] + "…"
    add_run(hp, short + "　|　挑战杯", 8, color=MIDGREY, cn=FONT_CN)
    border_par(hp, ("bottom",), "D9D9D9", 4)

    # 页脚: 第 X 页
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(fp, "第 ", 9, color=GREY)
    r = fp.add_run()
    r.font.size = Pt(9)
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "1"
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    for node in (f1, it, f2, t, f3):
        r._r.append(node)
    add_run(fp, " 页", 9, color=GREY)

    # 标题块
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    add_run(p, "技术文档", 9, color=BLUE, cn=FONT_HEAD)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.2
    add_run(p, title, 21, bold=True, color=NAVY, cn=FONT_HEAD)

    if subtitle:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        add_run(p, subtitle, 10.5, color=GREY, cn=FONT_HEAD)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
    meta = "源文件 %s　·　重排版 %s" % (
        os.path.basename(md_path), datetime.date.today().isoformat())
    add_run(p, meta, 8, color=MIDGREY)
    border_par(p, ("bottom",), "1F3864", 8)

    # 正文
    for kind, val in body:
        if kind == "h":
            lvl = min(val[0], 4) - 1        # md ## -> docx H1
            lvl = max(1, min(3, lvl))
            h = doc.add_heading(level=lvl)
            add_run(h, val[1], {1: 15, 2: 12.5, 3: 11}[lvl], bold=True,
                    color=NAVY, cn=FONT_HEAD)
            h.paragraph_format.keep_with_next = True
        elif kind == "p":
            txt = val.strip()
            is_caption = bool(re.match(r"^\*\*(表|图)\s*\d", txt)) and txt.endswith("**")
            if is_caption:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.keep_with_next = True
                add_inline(p, txt, 9, bold=True, cn=FONT_HEAD)
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.first_line_indent = Pt(BODY_SIZE * 2)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(5)
                add_inline(p, txt)
        elif kind == "list":
            ordered, start, items = val
            for k, (indent, txt) in enumerate(items):
                lvl = min(2, indent // 2)
                p = doc.add_paragraph()
                pf = p.paragraph_format
                pf.left_indent = Pt(21 + lvl * 18)
                pf.first_line_indent = Pt(-14)
                pf.space_before = Pt(0)
                pf.space_after = Pt(2)
                pf.line_spacing = 1.45
                mark = ("%d. " % (start + k)) if ordered else "· "
                add_run(p, mark, BODY_SIZE, bold=ordered, color=NAVY if ordered else None)
                add_inline(p, txt)
        elif kind == "table":
            header, aligns, rows = val
            ncol = len(header)
            rows = [(r + [""] * ncol)[:ncol] for r in rows]
            lens = []
            for c in range(ncol):
                vals = [header[c]] + [r[c] for r in rows]
                lens.append(max(6, max(visual_len(v) for v in vals)))
            weights = [max(4.0, l ** 0.75) for l in lens]
            tot = sum(weights)
            widths = [max(1.5, min(9.5, PAGE_W * w / tot)) for w in weights]
            scale = PAGE_W / sum(widths)
            widths = [w * scale for w in widths]
            t = doc.add_table(rows=1, cols=ncol)
            t.style = "Table Grid"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            cell_margins(t)
            hdr = t.rows[0]
            repeat_header(hdr); no_split(hdr)
            for c, htxt in enumerate(header):
                cell = hdr.cells[c]
                shade_cell(cell, "1F3864")
                p0 = cell.paragraphs[0]
                p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p0.paragraph_format.space_before = Pt(1)
                p0.paragraph_format.space_after = Pt(1)
                p0.paragraph_format.line_spacing = 1.15
                add_inline(p0, htxt, 8.5, bold=True, color=WHITE, cn=FONT_HEAD)
            for ri, row in enumerate(rows):
                cells = t.add_row().cells
                no_split(t.rows[-1])
                for c, ctext in enumerate(row):
                    cell = cells[c]
                    if ri % 2 == 1:
                        shade_cell(cell, "F2F5FA")
                    p0 = cell.paragraphs[0]
                    al = {"center": WD_ALIGN_PARAGRAPH.CENTER,
                          "right": WD_ALIGN_PARAGRAPH.RIGHT}.get(aligns[c], WD_ALIGN_PARAGRAPH.LEFT)
                    p0.alignment = al
                    p0.paragraph_format.space_before = Pt(1)
                    p0.paragraph_format.space_after = Pt(1)
                    p0.paragraph_format.line_spacing = 1.2
                    add_inline(p0, ctext, 8.5)
            set_col_width(t, widths)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif kind == "code":
            lang, code = val
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Pt(6)
            pf.right_indent = Pt(6)
            pf.space_before = Pt(4)
            pf.space_after = Pt(6)
            pf.line_spacing = 1.0
            shade_par(p, "F4F6F8")
            border_par(p, ("top", "left", "bottom", "right"), "DCE3EC", 4)
            size = 7.6 if (lang in ("text", "", "mermaid")) else 8.2
            r = p.add_run(code)
            r.font.size = Pt(size)
            r.font.name = FONT_MONO
            r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT_MONO)
        elif kind == "quote":
            lines = [l for l in val if l.strip()]
            label = None
            if lines and re.match(r"^\[!\w+\]", lines[0].strip()):
                tag = re.match(r"^\[!(\w+)\]", lines[0].strip()).group(1).upper()
                label = ALERT_LABEL.get(tag, tag)
                lines = lines[1:]
            t = doc.add_table(rows=1, cols=1)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            cell_margins(t, 80, 80, 140, 100)
            cell = t.rows[0].cells[0]
            cell.width = Cm(PAGE_W)
            shade_cell(cell, "EAF1FB" if label else "F5F5F5")
            tcPr = cell._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            for edge, sz, col in (("left", 24, "1F3864"), ("top", 4, "DCE3EC"),
                                  ("bottom", 4, "DCE3EC"), ("right", 4, "DCE3EC")):
                el = OxmlElement("w:" + edge)
                el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz))
                el.set(qn("w:space"), "0"); el.set(qn("w:color"), col)
                borders.append(el)
            tcPr.append(borders)
            first = cell.paragraphs[0]
            first.paragraph_format.space_before = Pt(2)
            first.paragraph_format.space_after = Pt(2)
            first.paragraph_format.line_spacing = 1.4
            if label:
                add_run(first, label + "　", 9, bold=True, color=NAVY)
            if lines:
                add_inline(first, lines[0].strip(), 9)
            for ln in lines[1:]:
                pp = cell.add_paragraph()
                pp.paragraph_format.space_before = Pt(1)
                pp.paragraph_format.space_after = Pt(1)
                pp.paragraph_format.line_spacing = 1.4
                add_inline(pp, ln.strip(), 9)
            set_col_width(t, [PAGE_W])
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif kind == "img":
            alt, src = val
            path = resolve_image(src, os.path.dirname(md_path))
            if path:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(2)
                try:
                    if Image:
                        im = Image.open(path)
                        natural = im.size[0] / 96.0 * 2.54
                        w = min(15.5, max(6.0, natural))
                    else:
                        w = 14.0
                    p.add_run().add_picture(path, width=Cm(w))
                except Exception:
                    p.add_run("[图片: %s]" % (alt or os.path.basename(path)))
                if alt:
                    cp = doc.add_paragraph()
                    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    cp.paragraph_format.space_before = Pt(2)
                    cp.paragraph_format.space_after = Pt(8)
                    add_run(cp, alt, 9, color=GREY, cn=FONT_HEAD)
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_run(p, "［图片缺失：%s］" % (alt or os.path.basename(src)), 9,
                        color=MIDGREY)
        elif kind == "hr":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            border_par(p, ("bottom",), "D9D9D9", 6)

    doc.core_properties.title = title
    doc.core_properties.subject = "挑战杯技术文档"
    doc.save(out_path)
    return title


_IMG_INDEX = {}


def resolve_image(src, md_dir):
    src = src.strip().strip('"\'')
    if src.startswith("/") and re.match(r"^/[A-Za-z]:/", src):
        src = src[1:]
    cands = []
    if os.path.isabs(src):
        cands.append(src)
    else:
        cands.append(os.path.join(md_dir, src))
        cands.append(os.path.join(md_dir, os.path.basename(src)))
    for c in cands:
        if os.path.isfile(c):
            return c
    base = os.path.basename(src)
    if not _IMG_INDEX:
        root = os.path.abspath(os.path.join(md_dir, "..", "..", ".."))
        for r, d, fs in os.walk(root):
            for f in fs:
                if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")):
                    _IMG_INDEX.setdefault(f.lower(), os.path.join(r, f))
    return _IMG_INDEX.get(base.lower())


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    if args[0] == "--all":
        root = args[1] if len(args) > 1 else "."
        cnt = 0
        for r, d, fs in os.walk(root):
            for f in fs:
                if f.lower().endswith(".md"):
                    src = os.path.join(r, f)
                    dst = os.path.splitext(src)[0] + ".docx"
                    t = build_doc(src, dst)
                    print("OK  %-60s -> %s" % (os.path.relpath(src, root), os.path.basename(dst)))
                    cnt += 1
        print("total", cnt)
        return 0
    src = args[0]
    dst = args[1] if len(args) > 1 else os.path.splitext(src)[0] + ".docx"
    t = build_doc(src, dst)
    print("OK", dst, "|", t)
    return 0


if __name__ == "__main__":
    sys.exit(main())
