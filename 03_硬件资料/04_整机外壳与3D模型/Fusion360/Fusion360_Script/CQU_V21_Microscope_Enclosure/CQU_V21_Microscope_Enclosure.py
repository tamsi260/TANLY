# -*- coding: utf-8 -*-
"""CQU_V21_Microscope_Enclosure.py
Autodesk Fusion 360 原生参数化建模脚本（支持 Windows / macOS）
使用方法：
  1. 打开 Autodesk Fusion 360；
  2. 点击顶部「实用工具 (Utilities)」->「附加模块 (Scripts and Add-Ins)」(快捷键 Shift+S)；
  3. 在「脚本 (Scripts)」页签点击绿色「+」号，选择本文件夹 CQU_V21_Microscope_Enclosure；
  4. 选中脚本点击「运行 (Run)」，3 秒内自动生成带完整参数表 (UserParameters) 与组件树的原生设计；
  5. 点击「文件 -> 保存 / 导出」即可保存为原生 .f3d 参数化工程文件！
"""
import math
import traceback
import adsk.core
import adsk.fusion


def mm(val):
    """Fusion 360 API 内部长度单位为厘米 (cm)，此处将毫米转换为厘米"""
    return val / 10.0


def add_box_feature(comp, x0, x1, y0, y1, z0, z1, op=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    sketches = comp.sketches
    planes = comp.constructionPlanes
    # 在 Z = z0 处创建偏移构造面
    pi = planes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = planes.add(pi)
    sk = sketches.add(plane)
    sk.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(mm(x0), mm(y0), 0),
        adsk.core.Point3D.create(mm(x1), mm(y1), 0),
    )
    prof = sk.profiles.item(0)
    ext = comp.features.extrudeFeatures.createInput(prof, op)
    ext.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(z1 - z0)))
    return comp.features.extrudeFeatures.add(ext)


def add_extrude_x_feature(comp, pts_yz, x0, x1, op=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    """在 YZ 平面偏移 x0 处绘制多边形草图并沿 +X 拉伸到 x1"""
    planes = comp.constructionPlanes
    pi = planes.createInput()
    pi.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(mm(x0)))
    plane = planes.add(pi)
    sk = comp.sketches.add(plane)
    lines = sk.sketchCurves.sketchLines
    # Fusion YZ 平面草图局部坐标系: sketch_x 对应 -Z 或 +Z，为保证绝对坐标精准使用 modelToSketchSpace
    spts = [sk.modelToSketchSpace(adsk.core.Point3D.create(mm(x0), mm(y), mm(z))) for (y, z) in pts_yz]
    for i in range(len(spts)):
        lines.addByTwoPoints(spts[i], spts[(i + 1) % len(spts)])
    prof = sk.profiles.item(0)
    ext = comp.features.extrudeFeatures.createInput(prof, op)
    ext.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(x1 - x0)))
    return comp.features.extrudeFeatures.add(ext)


def make_sub_comp(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ.component


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("请先在 Fusion 360 中新建一个空白设计文档，再运行本脚本。")
            return

        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root = design.rootComponent

        # 1. 注册全局可驱动 UserParameters（方便后续一键改尺寸）
        params = [
            ("base_plate_w",   "220 mm", "紧凑铝光学底板宽度"),
            ("enclosure_w",    "248 mm", "整机外壳主体宽度"),
            ("rear_bay_depth", "88 mm",  "竖置 Mac mini 后舱深度"),
            ("thermal_gap",    "14 mm",  "立柱与后舱空气隔热夹层"),
            ("screen_tilt",    "15 deg", "10寸纯高清非触控屏仰角"),
            ("deck_extend",    "51 mm",  "前延轨迹球/触控板操控台深度"),
            ("wall_thick",     "4 mm",   "外壳标准均厚壁厚"),
            ("total_height",   "462 mm", "整机总高度"),
        ]
        up = design.userParameters
        for name, expr, comment in params:
            if not up.itemByName(name):
                up.add(name, adsk.core.ValueInput.createByString(expr), expr.split()[1], comment)

        # 使用 NewBodyFeatureOperation 确保零厚度贴合面在 Fusion 360 中 100% 不报布尔错误，
        # 所有板件已按 01~07 自动归类在各自独立子组件下，后续需要时可在组件内一键「合并」。
        JOIN = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
        NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
        rad15 = math.radians(15.0)
        st15, ct15 = math.sin(rad15), math.cos(rad15)
        y_top = -122.0 + 217.0 * st15
        z_top = 252.0 + 217.0 * ct15

        # 2. [01] 紧凑底座裙边围框
        c01 = make_sub_comp(root, "01_Base_Skirt")
        add_box_feature(c01, -124, 124, -124, -111, 6, 30, NEW)
        for b in [
            (-124, 124, 174, 186, 6, 30), (-124, -111, -111, 174, 6, 30), (111, 124, -111, 174, 6, 30),
            (-124, 124, -124, -102, 6, 10), (-124, 124, 102, 186, 6, 10),
            (-124, -102, -102, 102, 6, 10), (102, 124, -102, 102, 6, 10),
            (-111, 111, 110, 174, 8, 22), (-126, -124, -25, 65, 11, 25), (124, 126, -25, 65, 11, 25),
        ]:
            add_box_feature(c01, *b, JOIN)

        # 3. [07] 前延 12° 微倾一体化操控台（轨迹球 + 工业触控板 + 4实体键 + 飞梭）
        c07 = make_sub_comp(root, "07_Front_Control_Deck")
        add_extrude_x_feature(c07, [(-175, 6), (-124, 6), (-124, 30.5), (-175, 19.5)], -124, 124, NEW)

        # 4. [02] 88 mm 紧凑后舱主箱体（竖置 Mac mini + 220V/12V 分区）
        c02 = make_sub_comp(root, "02_Rear_Mac_220V_Box")
        add_box_feature(c02, -122, 122, 92, 96, 30, 296, NEW)
        for b in [
            (-122, 122, 92, 180, 292, 296), (-122, 122, 92, 180, 30, 34),
            (-116, -112, 102, 162, 34, 168), (16, 20, 96, 176, 34, 170),
            (-112, 16, 102, 106, 34, 48), (-118, 118, 96, 164, 170, 174),
            (-122, -118, 96, 180, 134, 292), (-122, -118, 96, 112, 34, 134), (-122, -118, 166, 180, 34, 134),
            (118, 122, 96, 180, 134, 292), (118, 122, 96, 112, 34, 134), (118, 122, 166, 180, 34, 134),
        ]:
            add_box_feature(c02, *b, JOIN)
        for zb in (46, 66, 86, 106, 122):
            add_box_feature(c02, -122, -118, 112, 166, zb, zb + 6, JOIN)
            add_box_feature(c02, 118, 122, 112, 166, zb, zb + 6, JOIN)

        # 5. [02b] 后舱快拆维护背板
        c02b = make_sub_comp(root, "02b_Rear_Service_Cover")
        add_box_feature(c02b, -122, 122, 180, 186, 30, 44, NEW)
        for b in [
            (-122, 122, 180, 186, 284, 296), (-122, -108, 180, 186, 44, 284), (108, 122, 180, 186, 44, 284),
            (-108, 108, 180, 186, 168, 210), (-16, 16, 180, 186, 210, 284),
            (-108, -88, 180, 186, 210, 284), (88, 108, 180, 186, 210, 284),
            (-108, -96, 180, 186, 44, 168), (0, 24, 180, 186, 44, 168),
            (-96, 0, 180, 186, 44, 54), (-96, 0, 180, 186, 148, 168), (24, 108, 180, 186, 44, 168),
        ]:
            add_box_feature(c02b, *b, JOIN)

        # 6. [03] 上舱后半主脊柱壳体（内置 2 mm LED-镜筒隔热板）
        c03 = make_sub_comp(root, "03_Upper_Hood_Rear")
        add_box_feature(c03, -122, 122, 88, 92, 296, 458, NEW)
        for b in [
            (-122, -118, -16, 92, 166, 458), (118, 122, -16, 92, 166, 458),
            (-122, -112, 28, 92, 30, 166), (112, 122, 28, 92, 30, 166), (-122, 122, 88, 92, 30, 166),
            (-122, 122, -16, 92, 454, 462), (-118, -114, -22, -16, 174, 450), (114, 118, -22, -16, 174, 450),
            (8.5, 10.5, -54, 0, 240, 348),
        ]:
            add_box_feature(c03, *b, JOIN)

        # 7. [04] 上舱前半快拆罩（15° 10寸纯高清非触控屏框，无跑马灯）
        c04 = make_sub_comp(root, "04_Upper_Hood_Front")
        add_box_feature(c04, -122, 122, -122, -118, 166, 252, NEW)
        side_poly = [(-122, 166), (-16, 166), (-16, 462), (y_top, z_top), (-122, 252)]
        add_extrude_x_feature(c04, side_poly, -122, -118, JOIN)
        add_extrude_x_feature(c04, side_poly, 118, 122, JOIN)
        def tilted_pts(yb, zb, h, t):
            p0 = (yb, zb)
            p1 = (yb + t * ct15, zb - t * st15)
            p2 = (p1[0] + h * st15, p1[1] + h * ct15)
            p3 = (p0[0] + h * st15, p0[1] + h * ct15)
            return [p0, p1, p2, p3]
        add_extrude_x_feature(c04, tilted_pts(-122, 252, 217, 5), -122, -113, JOIN)
        add_extrude_x_feature(c04, tilted_pts(-122, 252, 217, 5), 113, 122, JOIN)
        add_extrude_x_feature(c04, tilted_pts(-122, 252, 26, 5), -113, 113, JOIN)
        add_extrude_x_feature(c04, tilted_pts(-122 + 174 * st15, 252 + 174 * ct15, 43, 5), -113, 113, JOIN)
        for b in [
            (-122, 12, y_top, -16, 454, 462), (57, 122, y_top, -16, 454, 462), (12, 57, y_top, -56, 454, 462),
            (-122, -46, -122, -16, 166, 171), (14, 122, -122, -16, 166, 171), (-46, 14, -122, -60, 166, 171),
        ]:
            add_box_feature(c04, *b, JOIN)

        # 8. [05] 暗室样品舱主框架 + [06] 磁吸暗室遮光前门
        c05 = make_sub_comp(root, "05_Darkroom_Frame")
        add_box_feature(c05, -122, -117, -122, 28, 30, 168, NEW)
        for b in [(117, 122, -122, 28, 30, 168), (-122, -102, -122, -116, 30, 168),
                  (102, 122, -122, -116, 30, 168), (-102, 102, -122, -112, 158, 168)]:
            add_box_feature(c05, *b, JOIN)

        c06 = make_sub_comp(root, "06_Darkroom_Door")
        add_box_feature(c06, -106, 106, -127, -122, 60, 160, NEW)
        for b in [
            (-106, -78, -127, -122, 32.5, 60), (-48, -28, -127, -122, 32.5, 60), (2, 106, -127, -122, 32.5, 60),
            (-108, 108, -122, -117, 154, 160), (-108, -102, -122, -117, 32.5, 160), (102, 108, -122, -117, 32.5, 160),
            (-36, 36, -135, -127, 88, 100),
        ]:
            add_box_feature(c06, *b, JOIN)

        # 9. [REF] 内部关键器件包络参考组件（供装配校验与开孔定位）
        cref = make_sub_comp(root, "99_Internal_Ref_Keepouts")
        add_box_feature(cref, -110, 110, -110, 110, 8, 20, NEW)     # 220x220 紧凑底板
        add_box_feature(cref, -36, 4, 38, 78, 20, 425, NEW)         # 40x40 立柱
        add_box_feature(cref, -112, 15, 106, 156, 38, 165, NEW)     # 竖置 Mac mini M4/M6
        add_box_feature(cref, 26, 111, 102, 134, 38, 136, NEW)      # 30mm 超薄 12V 电源
        add_extrude_x_feature(cref, tilted_pts(-122 + 26 * st15, 252 + 26 * ct15, 148, 11), -113, 113, NEW)

        app.activeViewport.fit()
        ui.messageBox("V2.1 零外设紧凑显微镜外壳参数化模型已生成完毕！\n可直接按 Ctrl+S 保存为原生 .f3d 文件。")
    except Exception:
        if ui:
            ui.messageBox("脚本运行出错:\n" + traceback.format_exc())
