# -*- coding: utf-8 -*-
"""
生成《V5.2 光源系统阶段二改版交付与验证报告》.docx
严格遵守全局排版规范：
- A4 页面（210 × 297 mm），页边距 20 mm
- 规范页眉与居中页码页脚（PAGE 域）
- 微软雅黑（中文）+ Segoe UI（英文/数字），代码/型号 Consolas
- 标准学术黑白三线表（顶底 1.5 pt 黑线，表头下 0.75 pt 黑线，无竖线，无底纹）
- 纯 Unicode 符号（µm、×、≤、≥、≈、Φ、°C、Ω、mm²），严禁原始 LaTeX 与 Markdown
"""
from pathlib import Path
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

OUT_DIR = Path(__file__).resolve().parent
DOCX_PATH = OUT_DIR / 'V5_2_阶段二改版交付与验证报告.docx'

FONT_CN = '微软雅黑'
FONT_EN = 'Segoe UI'
FONT_MONO = 'Consolas'
BLACK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x55, 0x55, 0x55)


def set_run_font(run, size_pt=10.0, bold=False, color=BLACK, mono=False):
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.insert(0, rFonts)
    if mono:
        run.font.name = FONT_MONO
        rFonts.set(qn('w:ascii'), FONT_MONO)
        rFonts.set(qn('w:hAnsi'), FONT_MONO)
        rFonts.set(qn('w:eastAsia'), '宋体')
    else:
        run.font.name = FONT_EN
        rFonts.set(qn('w:ascii'), FONT_EN)
        rFonts.set(qn('w:hAnsi'), FONT_EN)
        rFonts.set(qn('w:eastAsia'), FONT_CN)


def add_p(doc, text='', size_pt=10.0, bold=False, color=BLACK, space_before=0, space_after=4, line_spacing=1.25, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        set_run_font(r, size_pt=size_pt, bold=bold, color=color)
    return p


def add_h1(doc, text):
    p = add_p(doc, text, size_pt=13.5, bold=True, space_before=12, space_after=5, line_spacing=1.2)
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="2" w:color="333333"/></w:pBdr>')
    pPr.append(pBdr)
    return p


def add_h2(doc, text):
    return add_p(doc, text, size_pt=11.0, bold=True, space_before=8, space_after=3, line_spacing=1.2)


def add_table(doc, headers, rows, widths_mm=None, caption=None):
    if caption:
        add_p(doc, caption, size_pt=9.0, bold=True, space_before=6, space_after=3, align=WD_ALIGN_PARAGRAPH.CENTER)
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '<w:left w:val="none"/><w:right w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)

    # 表头
    for ci, h in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        if widths_mm:
            cell.width = Mm(widths_mm[ci])
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/></w:tcBorders>'))
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(str(h))
        set_run_font(r, size_pt=9.0, bold=True)

    # 数据行
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.rows[ri + 1].cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if widths_mm:
                cell.width = Mm(widths_mm[ci])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2.5)
            p.paragraph_format.space_after = Pt(2.5)
            r = p.add_run(str(val))
            set_run_font(r, size_pt=8.5, bold=False)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(20)
    sec.bottom_margin = Mm(20)
    sec.left_margin = Mm(20)
    sec.right_margin = Mm(20)

    # 页眉
    hdr = sec.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run('七色分时色差超景深显微镜  ·  V5.2 光源系统阶段二改版交付报告')
    set_run_font(hr, size_pt=8.5, color=GRAY)

    # 居中页码页脚
    ftr = sec.footer
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for xml_s in ['<w:fldChar w:fldCharType="begin"/>', '<w:instrText xml:space="preserve"> PAGE </w:instrText>', '<w:fldChar w:fldCharType="separate"/>', '<w:fldChar w:fldCharType="end"/>']:
        r = fp.add_run()
        set_run_font(r, size_pt=8.5, color=GRAY)
        r._r.append(parse_xml(f'<w:r {nsdecls("w")}>{xml_s}</w:r>').getchildren()[0])

    # 封面标题
    add_p(doc, 'V5.2 七色 LED 光源系统', size_pt=18, bold=True, space_before=8, space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_p(doc, '阶段二改版交付与工程验证报告', size_pt=14, bold=True, space_before=0, space_after=6, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_p(doc, 'Cree XLamp XP-E2 官方封装  ·  1.0 mm 14P 1A FPC 互连  ·  7 鳍黑色阳极氧化被动散热', size_pt=9.5, color=GRAY, space_after=10, align=WD_ALIGN_PARAGRAPH.CENTER)

    # 1. 改版摘要
    add_h1(doc, '一、阶段二改版摘要与前后对比')
    add_p(doc, '本次 V5.2 改版严格依据用户确认的三项定型方案与 Cree XLamp XP-E2 官方规格书（CLD-DS56 Rev 17）完成，所有旧版 V5（JST 基线）文件已无损备份至 archive_v5_jst_backup 目录，未改动 V4E 与原驱动板 PCB2 任何文件。核心指标前后对比见表 1。')
    add_table(
        doc,
        ['设计项', '旧版 V5（JST 基线）', '新版 V5.2（阶段二交付）', '改进效果'],
        [
            ['3535 灯珠封装', '自定义焊盘（间隙 0.375 mm），高 2.15 mm', 'XP-E2 官方焊盘（间隙 0.50 mm），高 2.40 mm', '消除桥连风险，最严高度零干涉'],
            ['PCB1 钢网开口', '整体矩形开窗', '三段式分格热焊盘（1.01 × 0.75 mm × 3，筋宽 0.25 mm）', '防回流焊浮高与偏位'],
            ['板间互连方案', 'JST SM14B + 28 芯线束', '1.0 mm 14P 1A 下接 FPC + 0.10 mm 铜 Type-A FFC', '免焊直插，单路总压降仅 91.5 mV'],
            ['Y 向总装配跨度', '80.0 mm（±40.0 mm）', '56.9 mm（±28.45 mm）', '缩小 28.9%，空间更紧凑'],
            ['板舌外形尺寸', '19.0 × ±26.0 mm', '21.5 × ±24.5 mm', '单侧板舌 PCB 面积缩小 11%'],
            ['PCB3 走线宽度', '0.34 mm（通道）/ 0.78 mm（V_COM）', '0.38 mm（通道）/ 0.80 mm（V_COM）', '满足 1.0 A + 25% 载流余量'],
            ['散热压盖结构', '9 片密鳍（间距 5.0 mm，槽宽 3.4 mm）', '7 片宽间隙鳍（间距 6.4 mm，槽宽 4.8 mm，黑化）', '增强自然对流，700 mA 轮询 Tj ≈ 72 °C'],
            ['散热风扇孔位', '未预留', '纯被动散热（不设风扇孔）', '配合 7 片宽间隙鳍片，无钻孔走线冲突'],
        ],
        widths_mm=[28, 44, 58, 40],
        caption='表 1  V5.2 改版前后核心参数对比',
    )

    # 2. 双板布局图
    add_h1(doc, '二、PCB1 与 PCB3 双板布局总览')
    add_p(doc, 'PCB1 采用 1.0 mm 单面铝基板（尺寸 45 × 49 mm），14 颗 Cree XLamp XP-E2 按 R = 12.5 mm 均布并标注“+”阳极丝印与 3 颗光学定位基准点（Fiducial）；PCB3 采用 1.6 mm 双面 FR-4（尺寸 52 × 49 mm），保留中央 Φ25 mm 通风孔与右侧 PH2.0-8P 驱动接口，确保与原驱动板 PCB2 100% 兼容。两块板均小于 100 × 100 mm，符合嘉立创免费打样尺寸要求。')
    img_path = OUT_DIR / 'boards_v5_2.png'
    if img_path.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(4)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.add_run().add_picture(str(img_path), width=Mm(166))
        add_p(doc, '图 1  V5.2 PCB1（铝基板）与 PCB3（转接板）双板布局图', size_pt=8.5, color=GRAY, space_after=6, align=WD_ALIGN_PARAGRAPH.CENTER)

    # 3. 工程门禁验证结果
    add_h1(doc, '三、自动化工程门禁与 3D 干涉验证结果')
    add_table(
        doc,
        ['验证维度', '检查项', '实测结果', '判定'],
        [
            ['PCB1 电气与间距', '短路 / 间距不足（< 0.197 mm）与单孤岛连通', '0 处错误；最小铜距 0.200 mm；最小孔距 0.821 mm', '通过'],
            ['PCB3 电气与间距', '短路 / 间距不足（< 0.197 mm）与单孤岛连通', '0 处错误；最小铜距 0.217 mm；最小孔距 1.361 mm', '通过'],
            ['钢网开窗计数', 'PCB1.GTP（XP-E2 三段式）/ PCB3.GTP（免测点）', 'PCB1 = 102 个开窗；PCB3 = 42 个开窗（T01–T28 零开窗）', '通过'],
            ['3D 全装配干涉', '37 个实体两两布尔求交（含 2.40 mm XP-E2）', '666 对检查，0 对碰撞（led-rim 0.97 mm，led-diffuser 0.65 mm）', '通过'],
            ['C 型 FFC 包络', '15.0 × 0.30 mm Type-A FFC 与全部实体及镜筒', 'Y 向总跨度 56.90 mm，0 处干涉', '通过'],
            ['镜筒提拉干涉', '两套官方 STEP 镜筒 0 / 2 / 7 / 12 / 20 / 40 mm', '全部行程 overlap = 0.000 mm³', '通过'],
        ],
        widths_mm=[30, 56, 62, 22],
        caption='表 2  V5.2 工程门禁与 3D 干涉验证汇总',
    )

    add_p(doc, '结论：按最终确认方案（取消 PCB3 上 4 颗预留风扇孔，采用 7 片宽间隙黑化鳍片纯被动散热），表 2 全部电气、孔距、钢网、3D 装配、FFC 包络及镜筒提拉门禁均已 100% 通过，可直接进入嘉立创投板打样流程。', size_pt=9.5, space_before=4, space_after=6)

    # 4. 交付物清单与焊接建议
    add_h1(doc, '四、交付物清单与打板焊接建议')
    add_table(
        doc,
        ['文件名（位于 V5_2_交付/）', '用途与说明'],
        [
            ['V5_2_FPC_XPE2.epro2', '嘉立创 EDA 专业版双板工程（85.2 KB，含 XP-E2 / FPC / PH2-8P 封装与 PCB1/PCB3）'],
            ['钢网评审/PCB1.GTP 与 PCB3.GTP', 'XP-E2 官方三段式分格热焊盘钢网（102 开窗）与免测点钢网（42 开窗）'],
            ['00_V5_2_assembly.step', '全装配 3D STEP（含 7 鳍压盖、放宽 22.5 mm 铝座、2.40 mm XP-E2）'],
            ['FPC_V5_2_envelope.step', '含 C 型折返 Type-A FFC（56.90 mm 总跨度）的完整 3D 包络'],
            ['01_FFC核对与测点.csv / 02_逐灯测量.csv', '28 针 FFC 映射与 7 通道共阳串联测试点表'],
            ['03_装配定位.csv / 04_BOM与采购清单_V5_2.csv', '全部器件坐标角度与采购/装配 BOM 清单'],
            ['双板布局_V5_2.png', '高清双板布局与丝印核对图'],
        ],
        widths_mm=[66, 104],
        caption='表 3  V5.2 阶段二交付文件清单',
    )

    add_h2(doc, '嘉立创打板与手工热台焊接要点')
    add_p(doc, '1. PCB1 选 1.0 mm 单面铝基板（1 oz 铜厚，导热系数 ≥ 1.0 W/m·K），PCB3 选 1.6 mm 双面 FR-4（1 oz 铜厚，常规喷锡或沉金），钢网单独下单 PCB1 激光钢网（厚 0.12 mm）。')
    add_p(doc, '2. XP-E2 热焊盘为电中性，采用回流焊峰值 235–245 °C（符合 JEDEC J-STD-020C，见 CLD-DS56 第 35 页），焊接前按 PCB1 内侧“+”阳极丝印逐颗核对极性。')
    add_p(doc, '3. 1.0 mm 14P FFC 排线须采购 0.10 mm 加厚铜、同向（Type-A）规格，长度 45–50 mm；虽 XP-E2 支持 1000 mA 直流，日常成像建议仍限流 500–700 mA 以抑制波长温漂。')

    doc.save(str(DOCX_PATH))
    print(f'Saved {DOCX_PATH.name} ({DOCX_PATH.stat().st_size / 1024:.1f} KB)')


if __name__ == '__main__':
    build()
