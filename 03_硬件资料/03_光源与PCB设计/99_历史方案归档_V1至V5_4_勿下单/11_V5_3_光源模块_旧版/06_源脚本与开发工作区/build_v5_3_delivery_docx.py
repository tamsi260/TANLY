# -*- coding: utf-8 -*-
"""
生成《V5.3 七色 LED 光源系统工程修复交付与装配验证报告》.docx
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
DOCX_PATH = OUT_DIR / 'V5_3_工程修复交付与装配验证报告.docx'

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


def add_img(doc, path, width_mm, caption):
    if path.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(4)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.add_run().add_picture(str(path), width=Mm(width_mm))
        add_p(doc, caption, size_pt=8.5, color=GRAY, space_after=6, align=WD_ALIGN_PARAGRAPH.CENTER)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(20)
    sec.bottom_margin = Mm(20)
    sec.left_margin = Mm(20)
    sec.right_margin = Mm(20)

    hdr = sec.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run('七色分时色差超景深显微镜  ·  V5.3 光源系统工程修复交付与装配验证报告')
    set_run_font(hr, size_pt=8.5, color=GRAY)

    ftr = sec.footer
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for xml_s in ['<w:fldChar w:fldCharType="begin"/>', '<w:instrText xml:space="preserve"> PAGE </w:instrText>', '<w:fldChar w:fldCharType="separate"/>', '<w:fldChar w:fldCharType="end"/>']:
        r = fp.add_run()
        set_run_font(r, size_pt=8.5, color=GRAY)
        r._r.append(parse_xml(f'<w:r {nsdecls("w")}>{xml_s}</w:r>').getchildren()[0])

    # 标题
    add_p(doc, 'V5.3 七色 LED 光源系统', size_pt=18, bold=True, space_before=6, space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_p(doc, '工程修复交付与 3D 装配验证报告', size_pt=14, bold=True, space_before=0, space_after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_p(doc, '1:1 Type-A FFC 换序闭环  ·  真单层铝基与三段式原生钢网  ·  避铜机座与开放 U 槽散热盖', size_pt=9.5, color=GRAY, space_after=10, align=WD_ALIGN_PARAGRAPH.CENTER)

    # 一、审计修复清单
    add_h1(doc, '一、V5.2 审计缺陷与 V5.3 修复汇总')
    add_p(doc, '针对 V5.2 深度审核中发现的 2 项阻断级（P0）电气/工艺问题与 2 项机械加工/绝缘隐患（P1），本次 V5.3 改版已完成全部代码级、EDA 工程级与 3D 实体级闭环修复，并通过自动化全链路验证。')
    add_table(
        doc,
        ['等级', '原 V5.2 缺陷描述', 'V5.3 修复措施', '复核状态'],
        [
            ['P0 电气', 'PCB1 与 PCB3 经直通 Type-A FFC 连接后 3D X 坐标针序错位，V_COM 直接短接 D1/D8/D13 正负极', '保持 PCB1 单面铝基不变；PCB3 改为由 PCB1 自动推导的 1:1 对应针序，采用双面欧氏 45° 切线换序布线（51 过孔，载流 ≥ 1.257 A）', '7/7 回路通过'],
            ['P0 工艺', 'V5_2_FPC_XPE2.epro2 中 PCB1 沿用 2 层模板（上传报错），且热焊盘未写三段式分格钢网', 'PCB1 底层 2/4/6/8/10 设为停用；MH1–MH4 显式设 plated=false（NPTH）；LED_XPE2_3535 热焊盘写入 3 个原生 FILL 钢网开窗（1.01 × 0.75 mm）', '已通过审计'],
            ['P1 绝缘', '02_V5_seat 铝机座承托台阶（R = 18.2–22.0 mm）直接压在 PCB1 外圈 60 段走线上', '机座外圈台阶下沉 0.40 mm 避铜（仅保留 4 处 Ø3.9 mm 安装凸台，净距 PCB1 铜皮 ≥ 0.27 mm）；BOM 建议加垫 0.15 mm Kapton 环', '已通过 CAD'],
            ['P1 加工', '03_fin_cap 封闭沉孔（r = 3.15 mm）外缘壁厚仅 0.10 mm，CNC 必破壁且斜切 ±2 鳍片', '改为 4 处开放式径向 U 型避让槽（r = 2.90 mm，距铜柱 0.40 mm）；±2 鳍片干净截断至 X = ±10.8 mm，消除薄壁与残片', '已通过 CAD'],
        ],
        widths_mm=[18, 56, 74, 22],
        caption='表 1  V5.2 审计缺陷与 V5.3 修复对照表',
    )

    # 二、双板布局与电路验证
    add_h1(doc, '二、PCB1 与 PCB3 双板布局总览')
    add_p(doc, 'PCB1 为真 1 层 1.0 mm 铝基板（45.0 × 49.0 mm，必选白色高反阻焊油墨，出光效率 17.09%）；PCB3 为 2 层 1.6 mm FR-4 转接板（52.0 × 49.0 mm，中央 Φ25 mm 通风孔，无风扇安装孔），两块板均小于 100 × 100 mm。下图中 PCB3 采用蓝色表示底层（45° 切线圆弧总线）、绿色表示顶层（垂直引线与 J1 出线）、橙色表示 V_COM 干线、黄色表示金属化过孔。')
    add_img(doc, OUT_DIR / 'boards_v5_3.png', 166, '图 1  V5.3 PCB1（真单层铝基灯板）与 PCB3（双层 1:1 换序转接板）布局图')

    # 三、全链路工程验证
    add_h1(doc, '三、电气、机械与散热验证结果汇总')
    add_table(
        doc,
        ['验证维度', '核心指标 / 检查项', 'V5.3 实测结果', '判定'],
        [
            ['PCB1 电气 DRC', '短路 / 间距不足（< 0.197 mm）/ 单孤岛', '0 处错误；最小铜距 0.200 mm；最小孔距 0.821 mm', '通过'],
            ['PCB3 电气 DRC', '短路 / 间距不足（< 0.197 mm）/ 单孤岛', '0 处错误；最小铜距 0.220 mm；最小孔距 1.506 mm', '通过'],
            ['FFC 7 路闭环', 'J1 → PCB3 → Type-A FFC → PCB1 → 14×XP-E2', '7/7 全部严格按 V_COM → D_a → CHx_MID → D_b → CHx_N 导通', '通过'],
            ['epro2 原生工艺', '真 1 层 / NPTH 孔 / 三段式钢网 / 过孔', 'PCB1 底层停用；8 孔全 unplated；3 FILL 钢网；PCB3 51 过孔', '通过'],
            ['钢网开窗核对', 'PCB1.GTP / PCB3.GTP 评审文件', 'PCB1 = 102 个开窗（三段热焊盘）；PCB3 = 42 个开窗', '通过'],
            ['3D 装配干涉', '37 个实体两两布尔求交（666 对）', '0 对碰撞；led-rim 0.971 mm；led-diffuser 0.650 mm', '通过'],
            ['C 型 FFC 包络', '15.0 × 0.30 mm Type-A FFC（R = 3.8 mm）', 'Y 向总跨度 56.90 mm（较旧 JST 缩小 28.9%），0 干涉', '通过'],
            ['镜筒提拉校核', '两套官方 STEP（0 / 2 / 7 / 12 / 20 / 40 mm）', '全部行程 overlap = 0.000 mm³；PCB3 距镜筒 7.10 mm', '通过'],
            ['纯被动散热核算', '黑化 7 鳍压盖（Elenbaas 对流 + 辐射）', '700 mA 轮询（3.0 W）：压盖 52–60 °C，结温 68–76 °C（限值 150 °C）', '通过'],
        ],
        widths_mm=[28, 56, 68, 18],
        caption='表 2  V5.3 电气、工艺、3D 干涉与散热全链路验证表',
    )

    # 四、3D 装配图与爆炸分解图
    add_h1(doc, '四、3D 装配总览、纵剖视图与爆炸分解图')
    add_p(doc, '图 2 展示了 V5.3 完整总装等轴测、过光轴纵剖视图（可见 02_V5_seat 避铜台阶、XP-E2 与扩散片间隙及散热压盖与 PCB3 间 3.0 mm 通风净空）以及与官方 1× 同轴镜筒对接的零干涉效果；图 3 展示了沿 Z 轴爆炸分解及推荐装配顺序。')
    add_img(doc, OUT_DIR / 'V5_3_装配与剖视图.png', 168, '图 2  V5.3 完整总装等轴测、Y ≥ 0 纵剖视图与 1× 同轴镜筒对接图')
    add_img(doc, OUT_DIR / 'V5_3_爆炸分解图.png', 162, '图 3  V5.3 七色光源模块爆炸分解与装配顺序示意图')

    # 五、下单与装配注意事项
    add_h1(doc, '五、嘉立创下单与装配必守事项')
    add_p(doc, '1. PCB1（铝基板）：必须选 1.0 mm 单面铝基板、1 oz 铜厚、白色高反阻焊油墨（相比绿油提升 60.9% 出光效率）；导出 Gerber 时取消勾选全部底层文件；钢网备注“按原文件 TopPasteMask.GTP 三段式热焊盘开窗，切勿合并”。')
    add_p(doc, '2. PCB3（转接板）：常规 1.6 mm 双面 FR-4（52.0 × 49.0 mm），无风扇孔；若使用嘉立创 6 层沉金打样券，须确认券面尺寸 ≥ 10 × 10 cm，并在层叠管理改为 6 层后于内层放置孤立平衡铜皮再导出。')
    add_p(doc, '3. 1.0 mm 14P FPC 连接器选型：参考 Molex 52271-1479 / 52271-1469 或国产等效 1.0 A 翻盖下接座，下单前务必核对其额定电流 ≥ 1.0 A、本体深度 ≤ 5.2 mm、两侧焊耳坐标匹配 ±8.80 / +2.35 mm。')
    add_p(doc, '4. CNC 与紧固装配：03_fin_cap 务必做黑色阳极氧化处理（否则温升增加 15–20 °C）；PCB3 的 4 颗 M2.5 螺钉下方必须加装 M2.5 尼龙绝缘垫片，禁用金属平垫；装配时先在机座外把 2 根 Type-A FFC 插紧至 PCB1 下方 JA1/JB1，再落入 02_V5_seat 依次合装导热垫、散热压盖与 PCB3。')

    # 六、可选美观防护上壳
    add_h1(doc, '六、可选美观防护上壳（11_V5_3_shroud）设计')
    add_p(doc, '为进一步提升整机观感并保护两侧 C 型 FFC 排线免受磕碰与灰尘侵蚀，在不改动任何现有 PCB1 / PCB3 / 机座 / 散热压盖尺寸的前提下，新增一款可直接 3D 打印的防护上壳（11_V5_3_shroud.step，建议哑光黑/钛灰 SLA 树脂或 FDM PETG 倒置无支撑打印，重约 22.8 g）。')
    add_p(doc, '结构要点：主筒外径 R = 26.20 mm（距官方镜筒侧向净空 3.40 mm，0–40 mm 全行程提拉 overlap = 0.000 mm³）；两侧 ±Y 圆角护耳完全包覆 FFC 排线（净空 1.15 mm）；+X 内嵌 J1 PH2.0-8P 接插口；两侧进风百叶对齐 03_fin_cap 六道鳍片风道，顶面 Φ23.6 mm 格栅对齐 PCB3 中央通风孔形成烟囱散热；直接复用原有 4 颗 M2.5 安装孔（改用 4 颗 M2.5 × 12 mm 沉头/杯头螺钉共孔锁紧）。')
    add_img(doc, OUT_DIR / 'V5_3_带外壳装配效果图.png', 168, '图 4  V5.3 带外壳总装等轴测、纵剖透视图与 1× 同轴镜筒对接图')

    doc.save(str(DOCX_PATH))
    print(f'Saved {DOCX_PATH.name} ({DOCX_PATH.stat().st_size / 1024:.1f} KB)')


if __name__ == '__main__':
    build()
