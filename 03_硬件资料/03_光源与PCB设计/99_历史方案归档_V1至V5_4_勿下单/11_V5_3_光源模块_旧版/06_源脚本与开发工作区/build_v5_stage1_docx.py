# -*- coding: utf-8 -*-
"""
生成《V5 光源系统工程评审报告（FPC 互连与散热定量分析）》.docx
严格遵守全局排版规范：
- A4 页面（210 × 297 mm），页边距 20 mm
- 规范页眉与居中页码页脚（PAGE 域）
- 微软雅黑（中文）+ Segoe UI（英文/数字），代码/型号 Consolas
- 标准学术黑白三线表（顶底 1.5 pt 黑线，表头下 0.75 pt 黑线，无竖线，无底纹）
- 纯 Unicode 符号（µm、×、≤、≥、≈、Φ、°C、Ω、mΩ、mm²），严禁原始 LaTeX 与 Markdown
"""
import json
from pathlib import Path
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

OUT_DIR = Path(__file__).resolve().parent
METRICS = json.loads((OUT_DIR / "v5_stage1_metrics.json").read_text(encoding="utf-8"))
DOCX_PATH = OUT_DIR / "V5_光源系统_FPC互连与散热工程评审报告.docx"

FONT_CN = "微软雅黑"
FONT_EN = "Segoe UI"
FONT_MONO = "Consolas"
BLACK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x55, 0x55, 0x55)

def set_run_font(run, size_pt=10.0, bold=False, color=BLACK, mono=False):
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.font.color.rgb = color
    if mono:
        run.font.name = FONT_MONO
        run._element.rPr.rFonts.set(qn("w:ascii"), FONT_MONO)
        run._element.rPr.rFonts.set(qn("w:hAnsi"), FONT_MONO)
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    else:
        run.font.name = FONT_EN
        run._element.rPr.rFonts.set(qn("w:ascii"), FONT_EN)
        run._element.rPr.rFonts.set(qn("w:hAnsi"), FONT_EN)
        run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)

def add_para(doc, text="", size_pt=10.0, bold=False, color=BLACK, space_before=0, space_after=4, line_spacing=1.25, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        set_run_font(r, size_pt=size_pt, bold=bold, color=color)
    return p

def add_h(doc, level, text):
    sizes = {1: 14.0, 2: 11.5, 3: 10.5}
    before = {1: 12, 2: 8, 3: 5}
    after = {1: 4, 2: 3, 3: 2}
    p = add_para(doc, text, size_pt=sizes[level], bold=True, color=BLACK,
                 space_before=before[level], space_after=after[level], line_spacing=1.15)
    p.paragraph_format.keep_with_next = True
    if level == 1:
        pPr = p._p.get_or_add_pPr()
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="8" w:space="3" w:color="333333"/></w:pBdr>')
        pPr.append(pBdr)
    return p

def add_bullet(doc, lead, body):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Mm(6)
    p.paragraph_format.first_line_indent = Mm(-3.5)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.line_spacing = 1.22
    r0 = p.add_run("▪  ")
    set_run_font(r0, size_pt=9.0, bold=False, color=GRAY)
    if lead:
        r1 = p.add_run(lead)
        set_run_font(r1, size_pt=9.5, bold=True, color=BLACK)
    r2 = p.add_run(body)
    set_run_font(r2, size_pt=9.5, bold=False, color=BLACK)
    return p

def set_cell_borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("w:tcBorders",):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
    borders = [f'<w:tcBorders {nsdecls("w")}>']
    borders.append(f'<w:top w:val="single" w:sz="{top[0]}" w:space="0" w:color="{top[1]}"/>' if top else '<w:top w:val="none"/>')
    borders.append('<w:left w:val="none"/>')
    borders.append(f'<w:bottom w:val="single" w:sz="{bottom[0]}" w:space="0" w:color="{bottom[1]}"/>' if bottom else '<w:bottom w:val="none"/>')
    borders.append('<w:right w:val="none"/>')
    borders.append('</w:tcBorders>')
    tcPr.append(parse_xml("".join(borders)))

def set_cell_margins(cell, top=70, bottom=70, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def add_three_line_table(doc, headers, rows, col_widths_mm=None, caption=None, font_size=8.8):
    if caption:
        cp = add_para(doc, caption, size_pt=9.0, bold=True, color=BLACK,
                      space_before=6, space_after=3, align=WD_ALIGN_PARAGRAPH.CENTER)
        cp.paragraph_format.keep_with_next = True
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    # 表头
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for j, h in enumerate(headers):
        c = hdr_row.cells[j]
        if col_widths_mm:
            c.width = Mm(col_widths_mm[j])
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_borders(c, top=(12, "000000"), bottom=(6, "000000"))
        set_cell_margins(c, top=75, bottom=75, left=75, right=75)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j > 0 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(h)
        set_run_font(r, size_pt=font_size, bold=True, color=BLACK)

    # 数据行
    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        is_last = (i == len(rows) - 1)
        for j, val in enumerate(rdata):
            c = row.cells[j]
            if col_widths_mm:
                c.width = Mm(col_widths_mm[j])
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_borders(c, top=None, bottom=(12, "000000") if is_last else None)
            set_cell_margins(c, top=60, bottom=60, left=75, right=75)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j > 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(str(val))
            set_run_font(r, size_pt=font_size, bold=False, color=BLACK)

    # 强制列宽
    if col_widths_mm:
        tblPr = tbl._tbl.tblPr
        tblW = parse_xml(f'<w:tblW {nsdecls("w")} w:w="{int(sum(col_widths_mm)*56.7)}" w:type="dxa"/>')
        tblPr.append(tblW)
        tblGrid = tbl._tbl.tblGrid
        if tblGrid is not None:
            for j, gcol in enumerate(tblGrid.findall(qn("w:gridCol"))):
                gcol.set(qn("w:w"), str(int(col_widths_mm[j] * 56.7)))
    add_para(doc, "", space_before=0, space_after=3)
    return tbl

def add_figure(doc, img_path, width_mm, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run()
    r.add_picture(str(img_path), width=Mm(width_mm))
    add_para(doc, caption, size_pt=8.5, bold=False, color=GRAY,
             space_before=0, space_after=6, align=WD_ALIGN_PARAGRAPH.CENTER)

def add_page_number_field(paragraph):
    run = paragraph.add_run()
    set_run_font(run, size_pt=8.5, color=GRAY)
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.extend([fldChar1, instrText, fldChar2, fldChar3])

def build():
    doc = Document()
    # 页面设置：A4，四周边距 20 mm
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(20)
    sec.bottom_margin = Mm(20)
    sec.left_margin = Mm(20)
    sec.right_margin = Mm(20)
    sec.header_distance = Mm(10)
    sec.footer_distance = Mm(10)

    # 页眉
    hdr = sec.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("挑战杯项目 V5 光源系统工程评审报告  |  FPC 互连与散热定量分析")
    set_run_font(hr, size_pt=8.5, color=GRAY)
    hpPr = hp._p.get_or_add_pPr()
    hpPr.append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="2" w:color="999999"/></w:pBdr>'))

    # 页脚居中页码
    ftr = sec.footer
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr1 = fp.add_run("— ")
    set_run_font(fr1, size_pt=8.5, color=GRAY)
    add_page_number_field(fp)
    fr2 = fp.add_run(" —")
    set_run_font(fr2, size_pt=8.5, color=GRAY)

    # ==================== 封面标题区 ====================
    add_para(doc, "V5 光源系统阶段一工程评审报告", size_pt=19.0, bold=True,
             space_before=6, space_after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "3535/连接器封装核查 · FPC/FFC 互连方案对比 · 定量热分析与散热选型",
             size_pt=11.0, bold=False, color=GRAY, space_before=0, space_after=8,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "项目：七色超景深三维显微镜（挑战杯）    基准工程：V5_2x14_R12p5.epro2    日期：2026-12-21",
             size_pt=8.8, color=GRAY, space_before=0, space_after=10, align=WD_ALIGN_PARAGRAPH.CENTER)

    # ==================== 1. 核心评审结论 ====================
    add_h(doc, 1, "1. 评审结论与核心推荐摘要")
    add_para(doc,
        "本报告针对用户确认采用 FPC 连接器的 V5 双 14Pin 光源系统（R12.5 mm，14 颗 3535 LED，"
        "原驱动控制板 PCB2 保持不变）开展阶段一工程定量核查，覆盖封装与极性审核、4 种 FPC/FFC 互连方案对比、"
        "以及基于 OpenCascade 实测 CAD 几何的稳态/瞬态热分析、风扇振动影响与半导体制冷片（TEC）评估。"
        "本阶段未修改任何现有 V5/V4E/PCB2 工程文件。"
    )

    add_three_line_table(
        doc,
        ["评审维度", "推荐结论", "核心定量依据", "关键风险/前置条件"],
        [
            ["板间互连方案", "方案 1：1.0 mm 间距 14P 1A 级下接 FPC 连接器 + PCB3 过孔换序 + 0.10 mm 加厚铜同向 FFC", "Y 向包络 80.0 → 59.0 mm（-26%）；单路压降 ≈ 91.5 mV、总损耗 64.1 mW；零定制线束与零 FPC 打样费", "需将板舌宽度由 19.0 mm 略增至 21.0–22.0 mm，确保连接器焊耳与板边余量 ≥ 1.0 mm"],
            ["0.5 mm FPC 排除", "不推荐用于 700 mA 直驱", "市售 0.5 mm 14P FPC 额定仅 0.4–0.5 A/针，在 600–700 mA 工况下存在过载温升风险", "除非将电流硬限 ≤ 400 mA 或改为 28Pin 并联"],
            ["主散热方案", "被动散热（黑色阳极氧化铝鳍片盖 + 机座螺钉导热耦合）", "700 mA 轮询稳态结温 Tj ≈ 72.1 °C；单次采集 ≤ 3 min 散热盖温升仅 ≈ 4 °C；零振动零额外功耗", "建议阶段二将 9 片密鳍改为 7 片宽间隙鳍，改善自然对流烟囱效应"],
            ["主动风冷评估", "采集曝光期间不启用；仅预留 30 mm 减振风扇孔位备用", "风冷可将 Tj 降至 52.3 °C，但刚性小风扇 133–200 Hz 振动在 0.148 µm/px 下易致 3–20 px 像移模糊", "若需长时间高占空比常亮标定，可加装硅胶减振垫与独立电源"],
            ["TEC 制冷片评估", "明确不采用", "ΔT = 25 °C 时 COP ≈ 0.6，泵出 3.6 W 需额外耗电 6.0 W，热端总散热升至 9.6 W（2.7×）；25 °C/70%RH 露点 19.1 °C 极易结露", "结露将直接雾化 PTFE 光学腔并腐蚀 1.0 mm FPC 触点"],
            ["驱动限流边界", "PCB2 不变前提下，上位机/操作端硬限 I ≤ 700 mA", "原固件 app_config.h 允许 LED_MAX_MA = 1000 mA（LED_AVG_MA_MAX = 600 mA），超出新 3535 标称上限", "禁止在上位机或测试电源上直接下发 > 700 mA 指令"],
        ],
        col_widths_mm=[25, 45, 56, 44],
        caption="表 1  V5 光源系统阶段一工程评审核心决策摘要",
        font_size=8.2,
    )

    # ==================== 2. 封装、极性与接口兼容性核查 ====================
    add_h(doc, 1, "2. 封装、极性与接口兼容性核查")
    add_h(doc, 2, "2.1 PCB1 现有 3535 LED 自定义焊盘与待确认项")
    add_para(doc,
        "核查 layout.py 中定义的 3535 LED 自定义多边形焊盘几何（以单颗灯珠局部坐标系计）："
        "正/负电极焊盘 X ∈ [0.925, 1.825] mm、Y ∈ [-1.70, 1.70] mm（主体宽 0.725 mm、外侧凸耳宽 0.90 mm、长 3.40 mm）；"
        "中心散热焊盘主体为 1.10 × 3.70 mm（上下凸耳延至 Y = ±2.30 mm）；电极与散热焊盘最小净距为 0.925 - 0.550 = 0.375 mm，"
        "满足常规单面铝基板阻焊桥与回流焊防连锡要求。但在投产前，必须向灯珠商家（商品 ID：1099795270382）核实以下 3 项："
    )
    add_bullet(doc, "中心热焊盘电气属性：", "确认是否完全电中性（与 A/K 绝缘）。若与阴极或阳极导通，单面铝基板热焊盘网络需同步调整，否则会出现异网短接风险。")
    add_bullet(doc, "阴极（K）极性标识：", "确认 7 个波段（450–645 nm）裸灯珠的切角/圆点标记是否统一朝向同一极，并与 V4E 的 LED_定位与极性.csv 角度定义一致。")
    add_bullet(doc, "实测焊盘尺寸公差：", "索取 7 种波段实物的背面封装图纸，核对两端电极间距、中心热焊盘宽度与推荐钢网开窗，并在阶段二补齐嘉立创EDA专业版原生钢网属性。")

    add_h(doc, 2, "2.2 原驱动板 PCB2 接口与固件限流边界")
    add_para(doc,
        "经核查 STM32 固件配置文件 09_七色光源控制程序/STM32固件/Core/Inc/app_config.h："
        "原驱动板 PCB2 采用 12 V 供电、线性恒流 MOSFET 拓扑，采样电阻 RS = 0.5 Ω；PH2.0-8P 接口定义保持不变"
        "（Pin 1 为公共阳极 V_COM，Pin 2–8 依次为 CH1_N–CH7_N）。需要重点管控的软硬件边界如下："
    )
    add_bullet(doc, "电流上限不匹配：", "固件中硬编码 LED_MAX_MA = 1000 U（DAC_CODE_MAX = 621），软件平均电流上限 LED_AVG_MA_MAX = 600 U。"
               "由于本轮要求 PCB2 与固件均保持不变，而 V4E 选购的 3535 灯珠标称最大电流为 ≤ 700 mA，必须在上位机控制软件与实验操作规范中严格限定单通道驱动电流 ≤ 700 mA。")
    add_bullet(doc, "板舌宽度校核（重要）：", "现有 layout.py 中 PCB1/PCB3 上下连接器板舌宽度为 19.0 mm（X ∈ [-9.5, +9.5] mm）。"
               "而 1.0 mm 间距 14P 卧贴 FPC 连接器的针脚跨距为 13.0 mm、插口内宽 15.0 mm、含两侧固定焊耳总宽通常达 18.5–19.5 mm。"
               "阶段二更新 layout.py 时建议将板舌宽度由 19.0 mm 微增至 21.0–22.0 mm，确保固定焊耳外侧留有 ≥ 1.0 mm 的机械与阻焊余量。")

    # ==================== 3. FPC / FFC 互连方案深度对比 ====================
    add_h(doc, 1, "3. FPC / FFC 互连方案深度对比与选型设计")
    add_h(doc, 2, "3.1 四种互连方案定量对比")
    add_para(doc,
        "当前 V5_2x14_R12p5 工程为了在 PCB3 上保持“零过孔”，重排了 PCB3 端的 JA/JB 针序，导致必须定制 28 芯换序线束，"
        "且 JST SM14B 侧插插头加线束弯曲使 Y 向总跨度达到 80.0 mm（±40.0 mm）。"
        "既然用户确认采用 FPC 连接器，利用 PCB3 本身为双面 FR-4 板的天然优势，允许标准双面过孔即可在 PCB3 内部完成针序对齐，彻底省去定制线束。"
    )

    ffc_m = METRICS["ffc"]
    add_three_line_table(
        doc,
        ["方案", "连接器与排线规格", "单针额定电流", "Y向总跨度", "PCB3 过孔", "定制线束/NRE", "工程推荐度"],
        [
            ["方案 0（基线）", "JST SM14B-SRSS-TB 1.0 mm 侧插 + 28 芯手工线束", "1.0 A", "80.0 mm (±40.0)", "0 个", "需定制换序压接", "被取代"],
            ["方案 1（推荐）", "1.0 mm 14P 1A 级下接 ZIF FPC + 0.10 mm 铜同向 FFC", "1.0 A", "59.0 mm (±29.5)", "约 14–20 个", "无（标准品¥1–2）", "强烈推荐"],
            ["方案 2（备选）", "1.0 mm 14P 1A 级下接 ZIF FPC + 定制双层 FPC", "1.0 A", "55.0 mm (±27.5)", "0 个", "¥150–300 + 交期", "备选"],
            ["方案 3（排除）", "0.5 mm 14P FPC + 0.05 mm 薄铜 FFC", "0.4–0.5 A", "52.0 mm (±26.0)", "约 14–20 个", "无（标准品）", "过载风险"],
        ],
        col_widths_mm=[22, 48, 20, 24, 18, 22, 16],
        caption="表 2  V5 双 14Pin 板间互连方案定量对比",
        font_size=8.1,
    )

    add_h(doc, 2, "3.2 C 型折返同向（Type-A）FFC 几何与电气校核")
    add_bullet(doc, "排线面朝向证明：", "PCB1 为单面铝基板，铜面及 LED 朝向 -Z；PCB3 元件面朝向 +Z。"
               "两侧沿 ±Y 做 C 型折返时，C 型内壁同时贴向两板各自的铜面（即距 PCB 板面最近的一侧），因此两板均选用“下接（Bottom Contact）”FPC 连接器，"
               "即可直接使用市售最标准的同向（Type-A，金手指同面）FFC 软排线。")
    add_bullet(doc, "针序映射关系：", "C 型折返不改变导线的 X 坐标，而两板连接器相对旋转 180°，因此 PCB1 的 Pin k 直接对应 PCB3 的 Pin (15 - k)。"
               "在双层 FR-4 的 PCB3 上仅需用标准过孔（孔径 0.3 mm / 外径 0.6 mm）在顶底层完成交叉换序，无需任何定制 FPC 或换序压接。")
    add_bullet(doc, "压降与发热核算：", f"按排线长度 50 mm、加厚铜导体 0.65 × 0.10 mm（截面 0.065 mm²）及 60 °C 铜电阻率 2.00×10⁻⁸ Ω·m 计算："
               f"单芯直流电阻在 20 °C 下为 {ffc_m['R_ffc_20_mOhm']:.2f} mΩ、60 °C 下为 {ffc_m['R_ffc_60_mOhm']:.2f} mΩ；计入两端连接器接触电阻（2 × 25 mΩ）后，"
               f"单路总阻 {ffc_m['R_line_total_mOhm']:.2f} mΩ。在 700 mA 驱动下，单芯压降仅 {ffc_m['V_drop_line_mV']:.2f} mV（往返 {2*ffc_m['V_drop_line_mV']:.2f} mV），"
               f"单芯焦耳热 {ffc_m['P_loss_line_mW']:.2f} mW，因任意时刻仅 1 路通道导通，整条 FFC 总发热仅 {ffc_m['P_loss_channel_mW']:.2f} mW，温升 < 5 °C。")
    add_bullet(doc, "选型参考型号：", "连接器优先选用明确标注 1.0 A 额定电流的 1.0 mm 间距 14P 卧贴下接翻盖/抽屉式系列（如 TE Connectivity 1734248 系列、Aces 50611/50612 系列，或立创商城 1.0 mm 14P 1A 级国产兼容款）；"
               "排线选用 1.0 mm 间距、14P、长度 45–50 mm、同向（A 型）、导体厚度 0.10 mm（总厚约 0.30 mm）加厚型 FFC，最小推荐弯曲半径 R ≥ 3.5–4.0 mm。")

    add_figure(doc, OUT_DIR / "fig_v5_fpc_envelope_comparison.png", 166,
               "图 1  （A）四种互连方案的 Y 向装配包络与单针载流能力对比；（B）推荐方案 1 的 C 型折返同向（Type-A）FFC 截面几何示意（散热间隙 5.7 mm）。")

    # ==================== 4. 光源系统定量热分析与散热方案论证 ====================
    add_h(doc, 1, "4. 光源系统定量热分析与散热方案论证")
    add_h(doc, 2, "4.1 基于 OpenCascade CAD 实测的散热几何与热阻链")
    add_para(doc,
        "直接读取 V5/CAD 目录下最新 STEP 实体计算得到：铝合金散热鳍片压盖（03_fin_cap.step，6061-T6）体积 13632.2 mm³（质量 36.8 g），"
        "总表面积 12625.8 mm²，其中底面导热接触区 1725.1 mm²、上部暴露对流鳍片区 10889.8 mm²（9 片鳍，厚 1.6 mm，节距 5.0 mm，沟道净距 3.4 mm，高 12.0 mm，外径 Φ47.2 mm）。"
        "铝合金主夹持座（02_V5_seat.step）体积 40056.3 mm³（质量 108.2 g），表面积 16101.1 mm²，与压盖合计提供约 129.9 J/K 的铝材热容。"
        "导热垫（07_TIM.step，Φ35.2 mm，压缩厚 0.20 mm，k = 3.0 W/(m·K)）理论热阻 0.069 K/W，保守取值 0.14 K/W；"
        "单颗 3535 LED 结-焊盘热阻 R_th,j-s 取 8.0 K/W，单面铝基板导热与扩热热阻取 3.5 K/W。"
    )

    t_rows = []
    for r in METRICS["thermal"]:
        t_rows.append([
            r["name"],
            f"{r['V_2s']:.2f}",
            f"{r['P_elec']:.2f}",
            f"{r['P_heat']:.2f}",
            f"{r['T_j_bare']:.1f}",
            f"{r['T_j_anod']:.1f}",
            f"{r['T_j_anod_100']:.1f}",
            f"{r['T_j_fan']:.1f}",
        ])

    add_three_line_table(
        doc,
        ["工况（2 串 LED）", "平均 Vf\n(V)", "电功率\n(W)", "热耗\n(W, 75%)", "被动-本色铝\nTj (°C)", "被动-黑阳极\nTj (°C)", "黑阳极 100%\n上限 Tj (°C)", "30mm 风扇\nTj (°C)"],
        t_rows,
        col_widths_mm=[28, 16, 16, 18, 23, 23, 24, 22],
        caption="表 3  环境温度 25 °C 下四种工况稳态 LED 结温估算（LED 最高额定结温 125 °C，光学稳定参考 85 °C）",
        font_size=8.0,
    )

    add_h(doc, 2, "4.2 被动散热、主动风扇与半导体制冷片（TEC）综合评估")
    add_bullet(doc, "被动散热（推荐主方案）：", "表 3 显示，采用黑色阳极氧化铝鳍片压盖（表面发射率 ε ≈ 0.85）并与主夹持座通过 4× M2.5 螺钉导热耦合（等效热阻 R_th ≈ 9.8 K/W）时，"
               "在 700 mA 七路轮询工况下稳态结温仅 72.1 °C（即使按 100% 电热转化极端上限计算亦仅 87.8 °C）；"
               "即使 worst-case 的 CH1 700 mA 常亮 100% 工况，稳态结温 81.0 °C 仍低于 85 °C 光学稳定参考线。"
               f"同时由于总热容达 {METRICS['C_th_comb_J_per_K']:.1f} J/K，黑阳极被动方案热时间常数 τ ≈ {METRICS['tau_anod_min']:.1f} min，"
               "显微单次采集（≤ 3 min）期间散热盖温升仅约 4 °C。建议阶段二将现有 9 片密鳍优化为 7 片宽间隙鳍（净距增至 4.8–5.2 mm），进一步强化自然对流烟囱效应。")
    add_bullet(doc, "主动风扇（20/25/30 mm，评估结论：曝光期不启用）：", "强迫对流（风速 1.0–1.5 m/s）可将等效热阻降至 ≈ 3.2 K/W、稳态结温压低至 44–58 °C。"
               "但小型轴流风扇典型转速 8000–12000 RPM，激励频率 133–200 Hz；若刚性安装在与物镜共联的悬臂镜筒上方，易引发 0.5–3 µm 峰峰值微振动。"
               "以本系统 G3M662M 相机 1×1 bin 像素分辨率 0.148 µm/px（约 20×）及 0.074 µm/px（40×）折算，将造成 3–20 px 像移模糊，严重劣化超景深三维重建高频细节。"
               "工程建议：仅在 PCB3 周边预留 30 mm 减振安装孔位（配硅胶隔振垫），用于长时间标定或高占空比常亮散热，正常显微曝光拍摄期间关闭风扇。")
    add_bullet(doc, "半导体制冷片 TEC（评估结论：明确不采用）：", "在温差 ΔT = 25 °C 工况下，小型 TEC（如 20×20 mm TEC1-03103）典型性能系数 COP ≈ 0.5–0.8（取 0.6）。"
               "为泵出 3.6 W LED 热耗，TEC 自身需额外消耗 6.0 W 电功率，导致热端总散热量骤增至 9.6 W（为原热耗的 2.7 倍），反而迫使系统配置更大的散热器与强制风扇。"
               "更关键的是结露风险：根据 Magnus 公式计算，环境温度 25 °C 时，相对湿度 50% / 60% / 70% / 80% 对应的露点温度分别为 "
               f"{METRICS['dew_point_25C']['50']} / {METRICS['dew_point_25C']['60']} / {METRICS['dew_point_25C']['70']} / {METRICS['dew_point_25C']['80']} °C。"
               "在无密封干燥舱和闭环 PID 露点控制的情况下，冷端一旦低于露点将在 PTFE 积分腔内壁与 1.0 mm FPC 触点上结露雾化，得不偿失。")

    add_figure(doc, OUT_DIR / "fig_v5_thermal_analysis.png", 166,
               "图 2  （A）四种工况下不同散热方案的稳态 LED 结温对比；（B）700 mA 七路轮询（热耗 3.0 W）瞬态温升曲线与 TEC 热端代价提示。")

    # ==================== 5. 阶段二改版路线与拍板项 ====================
    add_h(doc, 1, "5. 阶段二改版实施路线与待确认项")
    add_para(doc, "请确认以下 3 项工程决策后，即可进入阶段二（正式改版 layout.py / cad.py、补齐嘉立创EDA专业版原理图与器件库、校正钢网开口、重新运行原生 DRC 与 Gerber 导出，并打包全套可加工交付件）：")

    add_three_line_table(
        doc,
        ["序号", "需确认的阶段二改版项", "默认建议方案", "涉及修改的文件"],
        [
            ["1", "FPC 互连规格", "采用 1.0 mm 间距 14P 1A 级下接 FPC 连接器 + PCB3 过孔换序 + 0.10 mm 铜同向 FFC；板舌宽度由 19.0 扩至 21.5 mm", "layout.py、eda.py、fpc.py"],
            ["2", "散热压盖结构", "采用黑色阳极氧化铝被动散热（9 片密鳍优化为 7 片宽间隙鳍），取消 TEC；仅在支架上预留可选 30 mm 减振风扇安装孔", "cad.py、iso.py"],
            ["3", "3535 LED 规格核验", "投产前补齐商家 1099795270382 裸灯珠背面尺寸图（重点确认中心热焊盘是否电中性及阴极标记朝向）", "PCB1 封装与钢网评审文件"],
        ],
        col_widths_mm=[12, 34, 80, 44],
        caption="表 4  阶段二实施前需拍板确认事项清单",
        font_size=8.4,
    )

    doc.save(str(DOCX_PATH))
    print(f"Saved {DOCX_PATH} ({DOCX_PATH.stat().st_size/1024:.1f} KB)")

if __name__ == "__main__":
    build()
