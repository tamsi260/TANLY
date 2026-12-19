# -*- coding: utf-8 -*-
import os, sys
sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"E:\比赛\挑战杯\01_技术方案_V3\主动采集_原理与创新点小结_V3.1.docx"
NAVY = RGBColor(0x1F,0x38,0x64); GREY = RGBColor(0x59,0x5F,0x69); GOLD = RGBColor(0xB0,0x8A,0x3E); BLACK = RGBColor(0x22,0x22,0x22)
CN, EN = "微软雅黑", "Segoe UI"
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin, sec.bottom_margin, sec.left_margin, sec.right_margin = Cm(2.0), Cm(1.9), Cm(2.2), Cm(2.2)

def rf(r, size=None, bold=None, color=None, italic=None):
    r.font.name = EN
    rPr = r._element.get_or_add_rPr()
    x = rPr.find(qn('w:rFonts'))
    if x is None:
        x = OxmlElement('w:rFonts'); rPr.append(x)
    x.set(qn('w:ascii'), EN); x.set(qn('w:hAnsi'), EN); x.set(qn('w:eastAsia'), CN); x.set(qn('w:cs'), EN)
    if size is not None: r.font.size = Pt(size)
    if bold is not None: r.font.bold = bold
    if italic is not None: r.font.italic = italic
    if color is not None: r.font.color.rgb = color

n = doc.styles['Normal']; n.font.name = EN; n.font.size = Pt(10.3)
rpr = n.element.get_or_add_rPr(); x = rpr.find(qn('w:rFonts'))
if x is None:
    x = OxmlElement('w:rFonts'); rpr.append(x)
x.set(qn('w:ascii'), EN); x.set(qn('w:hAnsi'), EN); x.set(qn('w:eastAsia'), CN)
n.paragraph_format.space_after = Pt(3); n.paragraph_format.line_spacing = 1.25
for hn, sz, col, bef, aft in (('Heading 1', 13.5, NAVY, 10, 5), ('Heading 2', 11.3, RGBColor(0x2E,0x4C,0x7A), 8, 3)):
    h = doc.styles[hn]; h.font.name = EN; h.font.size = Pt(sz); h.font.bold = True; h.font.color.rgb = col
    hr = h.element.get_or_add_rPr(); hx = hr.find(qn('w:rFonts'))
    if hx is None:
        hx = OxmlElement('w:rFonts'); hr.append(hx)
    hx.set(qn('w:ascii'), EN); hx.set(qn('w:hAnsi'), EN); hx.set(qn('w:eastAsia'), CN)
    h.paragraph_format.space_before = Pt(bef); h.paragraph_format.space_after = Pt(aft)

def H(t, lv=1):
    p = doc.add_paragraph(t, style=f'Heading {lv}')
    for r in p.runs: rf(r)
    return p

def P(t, bold=False, color=None, size=10.3, align=None, first=0.74, after=3, before=0):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_before = Pt(before); pf.space_after = Pt(after); pf.line_spacing = 1.25; pf.first_line_indent = Cm(first)
    if align is not None: p.alignment = align
    r = p.add_run(t); rf(r, size=size, bold=bold, color=color or BLACK)
    return p

def PB(lead, rest, size=10.3):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_after = Pt(3); pf.line_spacing = 1.25; pf.first_line_indent = Cm(0.74)
    r1 = p.add_run(lead); rf(r1, size=size, bold=True, color=NAVY)
    r2 = p.add_run(rest); rf(r2, size=size, color=BLACK)

def BUL(items, size=9.9):
    for it in items:
        p = doc.add_paragraph(style='List Bullet'); pf = p.paragraph_format
        pf.left_indent = Cm(1.1); pf.first_line_indent = Cm(-0.45); pf.space_after = Pt(2); pf.line_spacing = 1.22
        r = p.add_run(it); rf(r, size=size, color=BLACK)

def CAP(t):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_before = Pt(1); pf.space_after = Pt(5); pf.line_spacing = 1.1
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(t); rf(r, size=8.4, color=GREY)

def IMG(path, w, cap):
    doc.add_picture(path, width=Cm(w))
    p = doc.paragraphs[-1]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(1)
    CAP(cap)

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    for o in tcPr.findall(qn('w:shd')): tcPr.remove(o)
    s = OxmlElement('w:shd'); s.set(qn('w:val'),'clear'); s.set(qn('w:color'),'auto'); s.set(qn('w:fill'),fill); tcPr.append(s)

def TABLE(rows, widths, fs=8.8, first_bold=True):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    t.autofit=False
    for i,row in enumerate(rows):
        for j,val in enumerate(row):
            c=t.cell(i,j); c.width=Cm(widths[j]); c.text=""
            for k,txt in enumerate(str(val).split("\n")):
                p = c.paragraphs[0] if k==0 else c.add_paragraph()
                p.paragraph_format.space_before=Pt(0); p.paragraph_format.space_after=Pt(0); p.paragraph_format.line_spacing=1.08
                if i==0: p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                r=p.add_run(txt)
                rf(r, size=fs, bold=(i==0) or (first_bold and j==0), color=RGBColor(0xFF,0xFF,0xFF) if i==0 else BLACK)
            if i==0: shade(c,'1F3864')
            elif i%2==0: shade(c,'F2F6FA')
    return t

# header/footer
hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = hp.add_run("V3.1 主动采集 / 主动测深分支 · 原理与创新点小结"); rf(r, size=8.2, color=GREY)

# Title block
P("V3.1 主动采集（主动测深）分支", bold=True, size=17, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, first=0, after=2)
P("原理与创新点小结", bold=True, size=17, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, first=0, after=2)
P("供导师审阅可行性 · 重庆大学 TANLY 项目组 · 2026-12-15", size=9.3, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, first=0, after=8)

H("一、一句话原理", 1)
P("在照明支管的样品共轭面嵌入一片二维正交微网格，照明光经网格“打上格子”后由同一只色散物镜投射到样品上，样品反射像再经同一只物镜与同一网格方向返回相机；因此网格的对比度（调制度）正比于去程与回程两次光学传递函数的乘积——双程 |OTF|²。7 个“蓝窄红宽”、轴向焦面首尾相接的照明波段分时投射，每个波段对样品的轴向位置 z 有各自的响应；单次采集 7 帧（≤0.2 s）后，在频域解调出 7 维归一化调制度向量，再与实测的 7 通道双程响应字典匹配，即得每个像素的深度与置信度。", first=0.74)

H("二、为什么能测、为什么以前不行", 1)
BUL([
    "被动离焦（DFD/EDOF）依赖样品的自然纹理，对镜面、抛光硅片、金属焊盘等无纹理样品失效（V3.0 仿真在这类区域覆盖率 0%）；传统条纹投影在 19.6×/NA0.44 显微下景深只有几微米、需要扫描，且投影镜头与高倍物镜难以同轴。",
    "主动采集把“样品的纹理”换成了“网格的纹理”：网格周期与聚焦/离焦无关，只要样品在场，每个像素都有可测的对比度；双程 |OTF|² 又似“准共焦”，只有接近焦面的位置调制度才强，天然形成深度选择性。",
    "7 个通道色散匹配（每通道约 28.4 µm，合计 199 µm）覆盖整个量程；归一化调制度 M = AC/DC 约掉照明强度与样品反射率，台阶处不会因反射率跳变产生虚假深度；",
    "单次 7 帧即可解出全部 7 个通道，不扫描、免相位步进、无需硬件触发；频率解调在二维傅里叶域完成，计算量小。",
], size=9.8)

H("三、创新点（4 条核心 + 2 条配套）", 1)
BUL([
    "① 共轭微网格双程 |OTF|² 准共焦选通：微网格放在照明支管的样品共轭面（不是放在物镜前、也不需要独立投影镜头），去程投射与回程成像共用同一色散物镜，全视场并行；“双程平方”把轴向主瓣 FWHM 缩窄约 28%、离焦旁瓣从 −0.13 压到 <0.017，无“次优谷”误判。",
    "② 色散匹配的七通道宽带光谱整形：蓝窄红宽（带宽 19→48 nm，中心 459–626 nm）恰好对应各通道轴向焦面厚度；单色窄带时通道间有 13–18 µm 死区、FWHM 仅 4–6 µm，宽带积分后 199 µm 连续无死区（包络下限 ≥0.46）。网格周期取“黄金窗口”2.8 µm（2.6–3.0 µm，约 18.9 px/周期）；1.4–1.8 µm 时调制度只剩 4.6%，不能用。",
    "③ 单次 7 帧频域双支路解耦：同一批 7 帧原始图像做两件事——A 支路在网格载频处正交解调（AC/DC）得到 7 维调制度向量并匹配字典得深度；B 支路在频域把载频陷波剥离，得到无网格残留的 EDOF/真彩。关键工程技巧：先做空载鬼影帧与平场扣除、不在缩放/配准之前提载频；7 通道复频域共模中值抑制把角点泄漏引起的误差 RMSE 从 17.68 µm 降到 2.45 µm。",
    "④ 二维正交网格绕光轴转 45°：四个载频峰由坐标轴移到频域对角线 (±f0/√2, ±f0/√2)，避开芯片/硅片/MEMS 等横平竖直边缘沿坐标轴的长尾频谱泄漏，也使 EDOF 支路陷波时只动对角方向、不伤样品正交细节（装调时旋转端帽实现，网格本身仍正交）。",
    "⑤ 实测双程字典与置信度：0.25–0.5 µm 步长标定 220 µm 行程，匹配后抛物线亚像素细化；“次优谷裕度”给出逐像素置信度，可据此与被动结果融合/回退。",
    "⑥ 零返工安装：Φ7.85×6.0 mm 黑色 POM/PEEK 弹性端帽套装在 6×50 六角棒底端（Φ6.95×4.5 抱棒孔 + 3 条 120° 弹性槽、Φ7.25×1.1 镜片槽放 0.2 mm 扩散膜与 0.5 mm 黑铬网格片、底 0.4 mm 防脱唇 + Φ6.2 通光孔），配 1.5 mm 垫圈上抬外抱箍，棒不裁短，不改镜筒、PTFE 腔、夹持座、压盖、LED 板与驱动板；另可选 0.5 mm 空白石英与网格片做等厚双工位滑片，明场/主动一键切换。",
], size=9.7)

H("四、关键参数与仿真结论（均为模型仿真，硬件实测待 M2–M5）", 1)
TABLE([
    ["项目", "数值 / 结论"],
    ["光路", "19.6× / NA 0.44 色散物镜，450–650 nm，轴向色散 199.08 µm；1× 同轴镜筒（50:50，f=200 mm）；相机 960×960、0.148 µm/px"],
    ["网格", "Φ7.2±0.05×0.5 mm 低反黑铬石英片（OD≥3、反射率<10%、50% 占空比、45° 旋转）；周期 Psample=2.8 µm（Pmask=2.8×实测 Mill）"],
    ["通道", "7 通道：459/478/500/524/551/584/626 nm，带宽 19/20/23/25/30/36/48 nm，每通道约 28.4 µm，合计 199 µm"],
    ["仿真结果", "无纹理区域覆盖率 0%→>95%；MAE 1.37 µm、RMSE 2.45 µm（台面内 <0.8 µm）；反射率跳变偏置 0.83 µm；EDOF PSNR 36.06 dB；采集 7 帧 ≤0.2 s、解调 <0.4 s"],
    ["成本 / 周期", "增量物料 290–500 元，打样 5–7 天；M1–M5 共 5–6 周"],
], [2.6, 13.6], fs=8.8)

H("五、可行性上唯一要导师先拍板的事", 1)
P("首日装调先花 5 分钟做 M1 核验：用 λ/10 平面镜（525 nm）和 50 µm 刻线片伸入照明支管 Φ8×30 盲孔，确认存在样品共轭面并量出 Lconj（预期 31–37 mm）与放大率 Mill（预期 8–22）。若确认有共轭面 → 按上述方案下单打样；若照明支管是纯科勒照明（无共轭面）→ 启用兜底方案 B：6×35 棒 + Φ6 中继透镜（f=10–12 mm），其余不变；仍不行则主动分支退回 V3.0 被动方案。除此之外，另请确认：网格周期参数由旧稿 1.6 µm 修正为 2.8 µm、以及 290–500 元打样预算。", first=0.74)

doc.save(OUT)
print("saved:", OUT, os.path.getsize(OUT))
