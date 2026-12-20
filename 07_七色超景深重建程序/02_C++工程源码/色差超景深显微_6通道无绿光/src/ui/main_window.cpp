#include "main_window.hpp"

#include <QApplication>
#include <QButtonGroup>
#include <QCheckBox>
#include <QComboBox>
#include <QFileDialog>
#include <QFrame>
#include <QGridLayout>
#include <QHBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QMenu>
#include <QMetaObject>
#include <QPushButton>
#include <QScrollArea>
#include <QSlider>
#include <QStackedWidget>
#include <QStatusBar>
#include <QTextEdit>
#include <QTimer>
#include <QVBoxLayout>
#include <QWidget>

#include <algorithm>
#include <cmath>

namespace edof {
namespace {

QImage toGrayQImage(const ImageF32& img) {
    if (img.empty()) return QImage();
    QImage qimg(img.width, img.height, QImage::Format_Grayscale8);
    for (int y = 0; y < img.height; ++y) {
        uchar* row = qimg.scanLine(y);
        for (int x = 0; x < img.width; ++x) {
            row[x] = static_cast<uchar>(std::clamp(std::lround(img.at(x, y) * 255.0f), 0L, 255L));
        }
    }
    return qimg;
}

QImage toTrueColorQImage(const ImageRgb8& img) {
    if (img.empty()) return QImage();
    QImage qimg(img.width, img.height, QImage::Format_RGB888);
    for (int y = 0; y < img.height; ++y) {
        uchar* row = qimg.scanLine(y);
        for (int x = 0; x < img.width; ++x) {
            const auto c = img.at(x, y);
            row[3 * x + 0] = c.r;
            row[3 * x + 1] = c.g;
            row[3 * x + 2] = c.b;
        }
    }
    return qimg;
}

QImage toRaw12QImage(const ImageU16& img) {
    if (img.empty()) return QImage();
    QImage qimg(img.width, img.height, QImage::Format_Grayscale8);
    const float scale = 255.0f / static_cast<float>(kMaxAdcValue);
    for (int y = 0; y < img.height; ++y) {
        uchar* row = qimg.scanLine(y);
        for (int x = 0; x < img.width; ++x) {
            row[x] = static_cast<uchar>(std::clamp(std::lround(img.at(x, y) * scale), 0L, 255L));
        }
    }
    return qimg;
}

QImage toDepthColormapQImage(
    const ImageF32& depth_um,
    const ImageF32& conf,
    float z_min,
    float z_max,
    float conf_thresh) {
    if (depth_um.empty()) return QImage();
    const float span = std::max(1.0f, z_max - z_min);
    QImage qimg(depth_um.width, depth_um.height, QImage::Format_RGB888);
    for (int y = 0; y < depth_um.height; ++y) {
        uchar* row = qimg.scanLine(y);
        for (int x = 0; x < depth_um.width; ++x) {
            const float c = conf.at(x, y);
            if (c < conf_thresh) {
                row[3 * x + 0] = 24;
                row[3 * x + 1] = 27;
                row[3 * x + 2] = 34;
                continue;
            }
            const float t = std::clamp((depth_um.at(x, y) - z_min) / span, 0.0f, 1.0f);
            const QColor col = depthToColor(t);
            row[3 * x + 0] = static_cast<uchar>(col.red());
            row[3 * x + 1] = static_cast<uchar>(col.green());
            row[3 * x + 2] = static_cast<uchar>(col.blue());
        }
    }
    return qimg;
}

QFrame* makeDivider() {
    auto* line = new QFrame();
    line->setFrameShape(QFrame::HLine);
    line->setFixedHeight(1);
    line->setStyleSheet("background-color: #EAECEF; border: none;");
    return line;
}

QLabel* makeSectionLabel(const QString& text) {
    auto* lbl = new QLabel(text);
    lbl->setObjectName("SectionLabel");
    return lbl;
}

} // namespace

MainWindow::MainWindow(QWidget* parent) : QMainWindow(parent) {
    setWindowTitle(QStringLiteral("TANLY · 六色超景深显微平台（无绿光 CH4 屏蔽版）"));
    resize(1380, 840);
    setMinimumSize(1100, 680);

    applyMinimalTheme();

    auto cal = CalibrationData::createDefault(kDefaultRoiWidth, kDefaultRoiHeight);
    pipeline_.setCalibration(cal);

    mock_led_ = std::make_shared<MockLedController>();
    mock_led_->connect();
    mock_cam_ = std::make_shared<MockChromaticCamera>(mock_led_, cal, MockSpecimenType::StepBlock80Um, 101u);
    mock_cam_->open();
    real_cam_ = std::make_shared<ToupcamCamera>();
    serial_led_ = std::make_shared<SerialLedController>("COM3", 115200);
    pipeline_.setHardware(mock_cam_, mock_led_);

    setupUi();

    QTimer::singleShot(100, this, &MainWindow::onCaptureClicked);
}

MainWindow::~MainWindow() {
    joinWorker();
}

void MainWindow::joinWorker() {
    if (worker_.joinable()) {
        worker_.join();
    }
}

void MainWindow::applyMinimalTheme() {
    setStyleSheet(R"(
        QMainWindow {
            background-color: #FFFFFF;
        }
        QWidget {
            color: #111827;
            font-family: "Microsoft YaHei UI", "Segoe UI", "PingFang SC", sans-serif;
            font-size: 13px;
        }
        #TopBar {
            background-color: #FFFFFF;
            border-bottom: 1px solid #EAECEF;
        }
        #BrandMark {
            font-size: 15px;
            font-weight: 800;
            letter-spacing: 1.2px;
            color: #111827;
            background: transparent;
        }
        #BrandSub {
            font-size: 12px;
            color: #9CA3AF;
            background: transparent;
        }
        #SegmentedBar {
            background-color: #F3F4F6;
            border-radius: 8px;
            padding: 3px;
        }
        QPushButton[navBtn="true"] {
            background-color: transparent;
            color: #6B7280;
            border: none;
            border-radius: 6px;
            padding: 5px 16px;
            font-weight: 600;
            font-size: 12px;
        }
        QPushButton[navBtn="true"]:hover {
            color: #111827;
        }
        QPushButton[navBtn="true"]:checked {
            background-color: #FFFFFF;
            color: #111827;
        }
        #PrimaryBtn {
            background-color: #111827;
            color: #FFFFFF;
            border: none;
            border-radius: 7px;
            padding: 7px 18px;
            font-weight: 600;
            font-size: 13px;
        }
        #PrimaryBtn:hover {
            background-color: #1F2937;
        }
        #PrimaryBtn:pressed {
            background-color: #030712;
        }
        #PrimaryBtn:disabled {
            background-color: #9CA3AF;
        }
        QPushButton {
            background-color: #FFFFFF;
            color: #374151;
            border: 1px solid #E5E7EB;
            border-radius: 7px;
            padding: 6px 12px;
            font-weight: 500;
            font-size: 12px;
        }
        QPushButton:hover {
            background-color: #F9FAFB;
            border-color: #D1D5DB;
            color: #111827;
        }
        QPushButton:pressed {
            background-color: #F3F4F6;
        }
        #GhostBtn {
            background-color: transparent;
            border: none;
            color: #6B7280;
            padding: 3px 8px;
            font-size: 12px;
        }
        #GhostBtn:hover {
            color: #111827;
            background-color: #F3F4F6;
        }
        #WorkspaceArea {
            background-color: #FFFFFF;
        }
        #Sidebar {
            background-color: #F7F8FA;
            border-left: 1px solid #EAECEF;
        }
        #SectionLabel {
            font-size: 11px;
            font-weight: 700;
            color: #9CA3AF;
            letter-spacing: 0.6px;
            background: transparent;
        }
        #ViewHeader {
            font-size: 12px;
            font-weight: 600;
            color: #374151;
            background: transparent;
        }
        #ViewSubHeader {
            font-size: 11px;
            color: #9CA3AF;
            background: transparent;
        }
        #MetricPanel {
            background-color: #FFFFFF;
            border: 1px solid #EAECEF;
            border-radius: 10px;
        }
        #HeroValue {
            font-size: 22px;
            font-weight: 700;
            color: #111827;
            background: transparent;
        }
        #SubValue {
            font-size: 13px;
            font-weight: 600;
            color: #4B5563;
            background: transparent;
        }
        #MetaHint {
            font-size: 11px;
            color: #9CA3AF;
            background: transparent;
        }
        QComboBox, QLineEdit {
            background-color: #FFFFFF;
            border: 1px solid #E5E7EB;
            border-radius: 7px;
            padding: 5px 10px;
            min-height: 22px;
            color: #111827;
            font-size: 12px;
        }
        QComboBox:hover, QLineEdit:hover {
            border-color: #D1D5DB;
        }
        QComboBox::drop-down {
            border: none;
            width: 22px;
        }
        QCheckBox {
            background: transparent;
            spacing: 8px;
            color: #374151;
            font-size: 12px;
        }
        QCheckBox::indicator {
            width: 15px;
            height: 15px;
            border-radius: 4px;
            border: 1px solid #D1D5DB;
            background: #FFFFFF;
        }
        QCheckBox::indicator:checked {
            background: #111827;
            border-color: #111827;
        }
        QSlider::groove:horizontal {
            height: 4px;
            background: #E5E7EB;
            border-radius: 2px;
        }
        QSlider::sub-page:horizontal {
            background: #111827;
            border-radius: 2px;
        }
        QSlider::handle:horizontal {
            width: 14px;
            height: 14px;
            margin: -5px 0;
            border-radius: 7px;
            background: #FFFFFF;
            border: 2px solid #111827;
        }
        #LogDrawer {
            background-color: #F7F8FA;
            border-top: 1px solid #EAECEF;
        }
        QTextEdit {
            background: #FFFFFF;
            border: 1px solid #EAECEF;
            border-radius: 6px;
            color: #4B5563;
            font-family: "Consolas", "Cascadia Mono", monospace;
            font-size: 11px;
        }
        QStatusBar {
            background-color: #FFFFFF;
            border-top: 1px solid #EAECEF;
            color: #6B7280;
            font-size: 12px;
        }
    )");
}

void MainWindow::setupUi() {
    auto* central = new QWidget(this);
    auto* root = new QVBoxLayout(central);
    root->setContentsMargins(0, 0, 0, 0);
    root->setSpacing(0);

    // -----------------------------------------------------------------------
    // 1. Minimalist Top Navigation Bar (54 px)
    // -----------------------------------------------------------------------
    auto* topbar = new QFrame();
    topbar->setObjectName("TopBar");
    topbar->setFixedHeight(54);
    auto* top_lay = new QHBoxLayout(topbar);
    top_lay->setContentsMargins(20, 0, 20, 0);
    top_lay->setSpacing(14);

    auto* brand = new QLabel(QStringLiteral("TANLY"));
    brand->setObjectName("BrandMark");
    auto* brand_sub = new QLabel(QStringLiteral("六色超景深显微平台 · 已屏蔽绿光 CH4"));
    brand_sub->setObjectName("BrandSub");
    top_lay->addWidget(brand);
    top_lay->addWidget(brand_sub);
    top_lay->addStretch();

    // Centered Segmented Navigation (eliminates clunky central tab borders)
    auto* seg_box = new QFrame();
    seg_box->setObjectName("SegmentedBar");
    auto* seg_lay = new QHBoxLayout(seg_box);
    seg_lay->setContentsMargins(3, 3, 3, 3);
    seg_lay->setSpacing(2);

    nav_group_ = new QButtonGroup(this);
    nav_group_->setExclusive(true);
    const QStringList nav_names = {
        QStringLiteral("全景视图"),
        QStringLiteral("截面分析"),
        QStringLiteral("六通道原片")
    };
    for (int i = 0; i < nav_names.size(); ++i) {
        auto* btn = new QPushButton(nav_names[i]);
        btn->setProperty("navBtn", true);
        btn->setCheckable(true);
        if (i == 0) btn->setChecked(true);
        nav_group_->addButton(btn, i);
        seg_lay->addWidget(btn);
    }
    top_lay->addWidget(seg_box);
    top_lay->addStretch();

    auto* btn_files = new QPushButton(QStringLiteral("文件 ▾"));
    auto* file_menu = new QMenu(btn_files);
    file_menu->addAction(QStringLiteral("导入 6 张通道图 (CH1,2,3,5,6,7 PNG/TIF)..."), this, &MainWindow::onImportSevenImages);
    file_menu->addSeparator();
    file_menu->addAction(QStringLiteral("加载标定包 (.ccal)..."), this, &MainWindow::onLoadCalibration);
    file_menu->addAction(QStringLiteral("加载 AI 模型 (.onnx)..."), this, &MainWindow::onLoadOnnxModel);
    file_menu->addSeparator();
    file_menu->addAction(QStringLiteral("录制原始 6 通道 (.raw7)..."), this, &MainWindow::onSaveRaw7);
    file_menu->addAction(QStringLiteral("回放离线数据 (.raw7)..."), this, &MainWindow::onLoadRaw7);
    btn_files->setMenu(file_menu);

    btn_capture_ = new QPushButton(QStringLiteral("采集重建"));
    btn_capture_->setObjectName("PrimaryBtn");

    top_lay->addWidget(btn_files);
    top_lay->addWidget(btn_capture_);
    root->addWidget(topbar);

    // -----------------------------------------------------------------------
    // 2. Main Split Body: Pure White Workspace (80%) + Light Gray Sidebar (276 px)
    // -----------------------------------------------------------------------
    auto* body = new QHBoxLayout();
    body->setContentsMargins(0, 0, 0, 0);
    body->setSpacing(0);

    auto* ws_host = new QWidget();
    ws_host->setObjectName("WorkspaceArea");
    auto* ws_lay = new QVBoxLayout(ws_host);
    ws_lay->setContentsMargins(20, 16, 20, 16);
    ws_lay->setSpacing(0);

    center_stack_ = new QStackedWidget();

    // --- Page 0: Hierarchical Overview (Primary EDOF 60% | Secondary Depth + Confidence 40%) ---
    auto* page_ov = new QWidget();
    page_ov->setStyleSheet("background: transparent;");
    auto* ov_lay = new QHBoxLayout(page_ov);
    ov_lay->setContentsMargins(0, 0, 0, 0);
    ov_lay->setSpacing(18);

    // Left: Dominant Primary View (EDOF / True-Color)
    auto* primary_col = new QVBoxLayout();
    primary_col->setSpacing(8);
    auto* p_hdr = new QHBoxLayout();
    auto* p_title = new QLabel(QStringLiteral("全清晰融合视图"));
    p_title->setObjectName("ViewHeader");
    auto* p_sub = new QLabel(QStringLiteral("EDOF · CIE 1931 多光谱合成"));
    p_sub->setObjectName("ViewSubHeader");
    p_hdr->addWidget(p_title);
    p_hdr->addStretch();
    p_hdr->addWidget(p_sub);
    edof_view_ = new ImageCanvasWidget();
    primary_col->addLayout(p_hdr);
    primary_col->addWidget(edof_view_, 1);
    ov_lay->addLayout(primary_col, 3);

    // Right: Secondary Column (Depth 65% + Confidence 35%)
    auto* sec_col = new QVBoxLayout();
    sec_col->setSpacing(14);

    auto* d_hdr = new QHBoxLayout();
    auto* d_title = new QLabel(QStringLiteral("连续深度图"));
    d_title->setObjectName("ViewHeader");
    auto* d_sub = new QLabel(QStringLiteral("单位 µm"));
    d_sub->setObjectName("ViewSubHeader");
    d_hdr->addWidget(d_title);
    d_hdr->addStretch();
    d_hdr->addWidget(d_sub);

    auto* d_row = new QHBoxLayout();
    d_row->setSpacing(8);
    depth_view_ = new ImageCanvasWidget();
    colorbar_overview_ = new DepthColorbarWidget();
    d_row->addWidget(depth_view_, 1);
    d_row->addWidget(colorbar_overview_);

    auto* c_hdr = new QHBoxLayout();
    auto* c_title = new QLabel(QStringLiteral("像素置信度"));
    c_title->setObjectName("ViewHeader");
    auto* c_sub = new QLabel(QStringLiteral("亮=高可信 · 暗=低纹理/饱和"));
    c_sub->setObjectName("ViewSubHeader");
    c_hdr->addWidget(c_title);
    c_hdr->addStretch();
    c_hdr->addWidget(c_sub);
    conf_view_ = new ImageCanvasWidget();
    conf_view_->setMinimumSize(140, 140);

    sec_col->addLayout(d_hdr);
    sec_col->addLayout(d_row, 13);
    sec_col->addLayout(c_hdr);
    sec_col->addWidget(conf_view_, 7);
    ov_lay->addLayout(sec_col, 2);

    center_stack_->addWidget(page_ov);

    // --- Page 1: Interactive Depth & Profile Analysis ---
    auto* page_prof = new QWidget();
    page_prof->setStyleSheet("background: transparent;");
    auto* prof_lay = new QVBoxLayout(page_prof);
    prof_lay->setContentsMargins(0, 0, 0, 0);
    prof_lay->setSpacing(14);

    auto* prof_hdr = new QHBoxLayout();
    auto* pt = new QLabel(QStringLiteral("深度交互测量"));
    pt->setObjectName("ViewHeader");
    auto* ps = new QLabel(QStringLiteral("按住鼠标左键在深度图上拖拽画线"));
    ps->setObjectName("ViewSubHeader");
    prof_hdr->addWidget(pt);
    prof_hdr->addStretch();
    prof_hdr->addWidget(ps);
    prof_lay->addLayout(prof_hdr);

    auto* prof_top = new QHBoxLayout();
    prof_top->setSpacing(10);
    depth_analysis_view_ = new ImageCanvasWidget();
    depth_analysis_view_->setLineDrawEnabled(true);
    colorbar_analysis_ = new DepthColorbarWidget();
    prof_top->addWidget(depth_analysis_view_, 1);
    prof_top->addWidget(colorbar_analysis_);
    prof_lay->addLayout(prof_top, 3);

    profile_plot_ = new ProfilePlotWidget();
    prof_lay->addWidget(profile_plot_, 2);
    center_stack_->addWidget(page_prof);

    // --- Page 2: Seven-Channel Raw Focus Stack (4x2 clean grid + optical spec card) ---
    auto* page_ch = new QWidget();
    page_ch->setStyleSheet("background: transparent;");
    auto* ch_grid = new QGridLayout(page_ch);
    ch_grid->setContentsMargins(0, 0, 0, 0);
    ch_grid->setSpacing(12);
    for (int ch = 0; ch < kNumChannels; ++ch) {
        auto* cell = new QVBoxLayout();
        cell->setSpacing(5);
        const auto& spec = kDefaultChannelSpecs[ch];
        auto* lbl = new QLabel(QString("%1 · %2 nm   (%3 µm)")
                                   .arg(spec.name)
                                   .arg(spec.lambda_center_nm, 0, 'f', 0)
                                   .arg(spec.z_center_um, 0, 'f', 1));
        lbl->setObjectName("ViewSubHeader");
        channel_views_[ch] = new ImageCanvasWidget();
        channel_views_[ch]->setMinimumSize(130, 130);
        cell->addWidget(lbl);
        cell->addWidget(channel_views_[ch], 1);
        ch_grid->addLayout(cell, ch / 4, ch % 4);
    }

    // 7th slot: hardware green-channel bypass safety notice card
    auto* bypass_card = new QFrame();
    bypass_card->setObjectName("MetricPanel");
    auto* bp_lay = new QVBoxLayout(bypass_card);
    bp_lay->setContentsMargins(16, 16, 16, 16);
    bp_lay->setSpacing(6);
    bp_lay->addWidget(makeSectionLabel(QStringLiteral("光源通道状态")));
    auto* bp_txt = new QLabel(QStringLiteral(
        "已暂停：CH4 绿光（524 nm）\n"
        "原因：绿色光源暂不可用\n"
        "STM32 保护：自动跳过物理 4 通道\n"
        "序列掩码：0x77（仅启 1,2,3,5,6,7）\n"
        "CIE 真彩：6 波段自动重平衡"));
    bp_txt->setStyleSheet("color: #4B5563; line-height: 1.6; background: transparent; font-size: 12px;");
    bp_lay->addWidget(bp_txt);
    bp_lay->addStretch();
    ch_grid->addWidget(bypass_card, 1, 2);

    // 8th slot: clean optical baseline summary card
    auto* spec_card = new QFrame();
    spec_card->setObjectName("MetricPanel");
    auto* sc_lay = new QVBoxLayout(spec_card);
    sc_lay->setContentsMargins(16, 16, 16, 16);
    sc_lay->setSpacing(6);
    sc_lay->addWidget(makeSectionLabel(QStringLiteral("光学与相机基线")));
    auto* spec_txt = new QLabel(QStringLiteral(
        "物镜：19.6× / NA 0.44\n"
        "有效波段：6 通道（无 524 nm）\n"
        "景深：199.08 µm（57×）\n"
        "相机：G3M662M (IMX662)\n"
        "ROI：960 × 960（12-bit）\n"
        "尺度：0.148 µm / px"));
    spec_txt->setStyleSheet("color: #4B5563; line-height: 1.6; background: transparent; font-size: 12px;");
    sc_lay->addWidget(spec_txt);
    sc_lay->addStretch();
    ch_grid->addWidget(spec_card, 1, 3);
    center_stack_->addWidget(page_ch);

    ws_lay->addWidget(center_stack_, 1);
    body->addWidget(ws_host, 1);

    // -----------------------------------------------------------------------
    // 3. Minimalist Right Sidebar (278 px, subtle #F7F8FA tint, generous breathing room)
    // -----------------------------------------------------------------------
    auto* sidebar = new QFrame();
    sidebar->setObjectName("Sidebar");
    sidebar->setFixedWidth(280);

    auto* side_scroll = new QScrollArea();
    side_scroll->setWidgetResizable(true);
    side_scroll->setFrameShape(QFrame::NoFrame);
    side_scroll->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    side_scroll->setStyleSheet("background: transparent;");

    auto* side_host = new QWidget();
    side_host->setStyleSheet("background: transparent;");
    auto* s_lay = new QVBoxLayout(side_host);
    s_lay->setContentsMargins(18, 18, 18, 18);
    s_lay->setSpacing(14);

    // Group 1: Hero Metrology Readout
    s_lay->addWidget(makeSectionLabel(QStringLiteral("定量测量")));

    auto* metric_card = new QFrame();
    metric_card->setObjectName("MetricPanel");
    auto* m_lay = new QVBoxLayout(metric_card);
    m_lay->setContentsMargins(14, 12, 14, 12);
    m_lay->setSpacing(4);

    auto* m_top = new QHBoxLayout();
    auto* m_lbl = new QLabel(QStringLiteral("台阶高度 ΔZ"));
    m_lbl->setObjectName("MetaHint");
    metric_sigma_val_ = new QLabel(QStringLiteral("σ --"));
    metric_sigma_val_->setObjectName("SubValue");
    m_top->addWidget(m_lbl);
    m_top->addStretch();
    m_top->addWidget(metric_sigma_val_);

    metric_step_val_ = new QLabel(QStringLiteral("-- µm"));
    metric_step_val_->setObjectName("HeroValue");

    metric_plane_val_ = new QLabel(QStringLiteral("坐标系：原始未调平"));
    metric_plane_val_->setObjectName("MetaHint");

    m_lay->addLayout(m_top);
    m_lay->addWidget(metric_step_val_);
    m_lay->addWidget(metric_plane_val_);
    s_lay->addWidget(metric_card);

    auto* meas_row = new QHBoxLayout();
    meas_row->setSpacing(6);
    auto* btn_step = new QPushButton(QStringLiteral("测台阶"));
    auto* btn_level = new QPushButton(QStringLiteral("调平"));
    auto* btn_reset = new QPushButton(QStringLiteral("重置"));
    meas_row->addWidget(btn_step, 1);
    meas_row->addWidget(btn_level, 1);
    meas_row->addWidget(btn_reset, 1);
    s_lay->addLayout(meas_row);

    s_lay->addWidget(makeDivider());

    // Group 2: Specimen & Hardware
    s_lay->addWidget(makeSectionLabel(QStringLiteral("样品与设备")));
    specimen_combo_ = new QComboBox();
    specimen_combo_->addItem(QStringLiteral("80 µm 标准台阶块"));
    specimen_combo_->addItem(QStringLiteral("倾斜平面 (-95 ~ +45 µm)"));
    specimen_combo_->addItem(QStringLiteral("PCB 绿油 + 铜焊盘 (真彩)"));

    hw_source_combo_ = new QComboBox();
    hw_source_combo_->addItem(QStringLiteral("物理仿真 (Mock 960×960)"));
    hw_source_combo_->addItem(QStringLiteral("真实相机 (G3M662M SDK)"));

    mode_combo_ = new QComboBox();
    mode_combo_->addItem(QStringLiteral("V2 物理模板 + CIE 真彩"));
    mode_combo_->addItem(QStringLiteral("ONNX / CoreML 引擎"));

    auto* serial_row = new QHBoxLayout();
    serial_row->setSpacing(6);
    serial_port_edit_ = new QLineEdit("COM3");
    serial_port_edit_->setPlaceholderText(QStringLiteral("STM32 串口"));
    btn_serial_connect_ = new QPushButton(QStringLiteral("连接光源"));
    serial_row->addWidget(serial_port_edit_, 1);
    serial_row->addWidget(btn_serial_connect_);

    s_lay->addWidget(specimen_combo_);
    s_lay->addWidget(hw_source_combo_);
    s_lay->addWidget(mode_combo_);
    s_lay->addLayout(serial_row);

    s_lay->addWidget(makeDivider());

    // Group 3: Reconstruction & Display Options
    s_lay->addWidget(makeSectionLabel(QStringLiteral("重建与显示")));
    chk_true_color_ = new QCheckBox(QStringLiteral("CIE 1931 多光谱真彩"));
    chk_true_color_->setChecked(true);
    chk_albedo_inv_ = new QCheckBox(QStringLiteral("原帧锐度 + 抗色偏 (V2)"));
    chk_albedo_inv_->setChecked(true);
    chk_conf_smooth_ = new QCheckBox(QStringLiteral("台阶保护置信度平滑"));
    chk_conf_smooth_->setChecked(true);
    s_lay->addWidget(chk_true_color_);
    s_lay->addWidget(chk_albedo_inv_);
    s_lay->addWidget(chk_conf_smooth_);

    auto* th_row = new QHBoxLayout();
    auto* th_lbl = new QLabel(QStringLiteral("低置信度过滤"));
    th_lbl->setObjectName("MetaHint");
    lbl_conf_thresh_ = new QLabel("0.15");
    lbl_conf_thresh_->setStyleSheet("font-size: 11px; font-weight: 700; color: #111827; background: transparent;");
    th_row->addWidget(th_lbl);
    th_row->addStretch();
    th_row->addWidget(lbl_conf_thresh_);
    s_lay->addLayout(th_row);

    slider_conf_thresh_ = new QSlider(Qt::Horizontal);
    slider_conf_thresh_->setRange(0, 60);
    slider_conf_thresh_->setValue(15);
    s_lay->addWidget(slider_conf_thresh_);

    s_lay->addWidget(makeDivider());

    // Group 4: Export
    s_lay->addWidget(makeSectionLabel(QStringLiteral("导出数据")));
    auto* exp_row = new QHBoxLayout();
    exp_row->setSpacing(6);
    auto* btn_ply = new QPushButton(QStringLiteral("PLY"));
    auto* btn_csv = new QPushButton(QStringLiteral("CSV"));
    auto* btn_pgm = new QPushButton(QStringLiteral("PGM"));
    exp_row->addWidget(btn_ply, 1);
    exp_row->addWidget(btn_csv, 1);
    exp_row->addWidget(btn_pgm, 1);
    s_lay->addLayout(exp_row);

    s_lay->addStretch();
    side_scroll->setWidget(side_host);

    auto* sb_lay = new QVBoxLayout(sidebar);
    sb_lay->setContentsMargins(0, 0, 0, 0);
    sb_lay->addWidget(side_scroll);
    body->addWidget(sidebar);

    root->addLayout(body, 1);

    // -----------------------------------------------------------------------
    // 4. Collapsible Bottom Log Drawer (Hidden by default for pure visual focus)
    // -----------------------------------------------------------------------
    log_drawer_ = new QFrame();
    log_drawer_->setObjectName("LogDrawer");
    log_drawer_->setFixedHeight(130);
    log_drawer_->setVisible(false);
    auto* ld_lay = new QVBoxLayout(log_drawer_);
    ld_lay->setContentsMargins(16, 8, 16, 8);
    log_view_ = new QTextEdit();
    log_view_->setReadOnly(true);
    ld_lay->addWidget(log_view_);
    root->addWidget(log_drawer_);

    setCentralWidget(central);

    // -----------------------------------------------------------------------
    // 5. Minimal Single-Line Status Bar
    // -----------------------------------------------------------------------
    status_perf_ = new QLabel(QStringLiteral("就绪"));
    status_cursor_ = new QLabel(QStringLiteral("光标: --"));
    btn_toggle_log_ = new QPushButton(QStringLiteral("日志 ▴"));
    btn_toggle_log_->setObjectName("GhostBtn");

    statusBar()->setContentsMargins(12, 0, 12, 0);
    statusBar()->addWidget(status_perf_, 1);
    statusBar()->addPermanentWidget(status_cursor_);
    statusBar()->addPermanentWidget(btn_toggle_log_);

    // Wire signals
    connect(nav_group_, &QButtonGroup::idClicked, center_stack_, &QStackedWidget::setCurrentIndex);
    connect(btn_capture_, &QPushButton::clicked, this, &MainWindow::onCaptureClicked);
    connect(hw_source_combo_, QOverload<int>::of(&QComboBox::currentIndexChanged), this, &MainWindow::onHardwareSourceChanged);
    connect(btn_serial_connect_, &QPushButton::clicked, this, &MainWindow::onConnectSerialLed);
    connect(specimen_combo_, QOverload<int>::of(&QComboBox::currentIndexChanged), this, &MainWindow::onSpecimenChanged);
    connect(chk_true_color_, &QCheckBox::toggled, this, &MainWindow::onTrueColorToggled);
    connect(chk_albedo_inv_, &QCheckBox::toggled, this, &MainWindow::onAlgorithmParamChanged);
    connect(chk_conf_smooth_, &QCheckBox::toggled, this, &MainWindow::onAlgorithmParamChanged);
    connect(slider_conf_thresh_, &QSlider::valueChanged, this, &MainWindow::onConfidenceSliderChanged);
    connect(btn_level, &QPushButton::clicked, this, &MainWindow::onLevelPlane);
    connect(btn_reset, &QPushButton::clicked, this, &MainWindow::onResetLeveling);
    connect(btn_step, &QPushButton::clicked, this, &MainWindow::onMeasureStep);
    connect(btn_ply, &QPushButton::clicked, this, &MainWindow::onExportPly);
    connect(btn_csv, &QPushButton::clicked, this, &MainWindow::onExportCsv);
    connect(btn_pgm, &QPushButton::clicked, this, &MainWindow::onExportPgm16);
    connect(btn_toggle_log_, &QPushButton::clicked, this, &MainWindow::onToggleLogDrawer);

    connect(depth_view_, &ImageCanvasWidget::pixelHovered, this, &MainWindow::onPixelHovered);
    connect(depth_analysis_view_, &ImageCanvasWidget::pixelHovered, this, &MainWindow::onPixelHovered);
    connect(edof_view_, &ImageCanvasWidget::pixelHovered, this, &MainWindow::onPixelHovered);
    connect(depth_analysis_view_, &ImageCanvasWidget::profileLineChanged, this, &MainWindow::onProfileLineChanged);
}

void MainWindow::onToggleLogDrawer() {
    const bool show = !log_drawer_->isVisible();
    log_drawer_->setVisible(show);
    btn_toggle_log_->setText(show ? QStringLiteral("日志 ▾") : QStringLiteral("日志 ▴"));
}

void MainWindow::onHardwareSourceChanged(int index) {
    if (index == 0) {
        specimen_combo_->setEnabled(true);
        pipeline_.setHardware(mock_cam_, mock_led_);
        logMessage(QStringLiteral("已切换至物理仿真模式 (Mock G3M662M 960×960)。"));
    } else {
        specimen_combo_->setEnabled(false);
        if (real_cam_->open()) {
            std::shared_ptr<ILedController> active_led = serial_led_->isConnected()
                ? std::static_pointer_cast<ILedController>(serial_led_)
                : std::static_pointer_cast<ILedController>(mock_led_);
            pipeline_.setHardware(real_cam_, active_led);
            logMessage(QStringLiteral("已连接真实相机: ") + QString::fromStdString(real_cam_->deviceName()));
        } else {
            logMessage(QStringLiteral("[提示] 未检测到 G3M662M 相机或未链接 Toupcam SDK，已切回仿真模式。"));
            hw_source_combo_->setCurrentIndex(0);
        }
    }
}

void MainWindow::onConnectSerialLed() {
    if (serial_led_->isConnected()) {
        serial_led_->disconnect();
        btn_serial_connect_->setText(QStringLiteral("连接光源"));
        logMessage(QStringLiteral("已断开 STM32 串口并执行安全关断 (OFF)。"));
        return;
    }
    serial_led_->setPortName(serial_port_edit_->text().trimmed().toStdString());
    if (serial_led_->connect()) {
        btn_serial_connect_->setText(QStringLiteral("断开"));
        std::string status;
        serial_led_->queryStatus(&status);
        logMessage(QStringLiteral("STM32 握手成功 (300 mA 热保护): ") + QString::fromStdString(status));
    } else {
        logMessage(QStringLiteral("[提示] 串口 ") + serial_port_edit_->text() + QStringLiteral(" 连接或 PING 失败。"));
    }
}

void MainWindow::onTrueColorToggled(bool /*checked*/) {
    rebuildCurrentViews();
}

void MainWindow::onSpecimenChanged(int index) {
    if (!mock_cam_) return;
    MockSpecimenType type = MockSpecimenType::StepBlock80Um;
    if (index == 1) type = MockSpecimenType::SlantedPlane;
    if (index == 2) type = MockSpecimenType::PcbColoredPads;
    mock_cam_->setSpecimen(type, 101u + static_cast<uint32_t>(index * 37));
    onCaptureClicked();
}

void MainWindow::onAlgorithmParamChanged() {
    ClassicalReconstructorConfig cfg;
    cfg.use_albedo_invariant_focus = chk_albedo_inv_->isChecked();
    cfg.apply_confidence_smoothing = chk_conf_smooth_->isChecked();
    pipeline_.setClassicalConfig(cfg);

    if (last_raw_.valid()) {
        auto mode = (mode_combo_->currentIndex() == 1) ? ReconstructorMode::OnnxNeuralNet
                                                       : ReconstructorMode::ClassicalDfdV2;
        std::string err;
        if (pipeline_.reconstructFromRaw(last_raw_, mode, last_result_, &err)) {
            unleveled_depth_um_ = last_result_.depth_um;
            display_z_min_ = kMinDepthUm;
            display_z_max_ = kMaxDepthUm;
            metric_plane_val_->setText(QStringLiteral("坐标系：原始未调平"));
            rebuildCurrentViews();
            status_perf_->setText(
                QStringLiteral("%1   ·   预处理 %2 ms   ·   重建 %3 ms")
                    .arg(QString::fromStdString(last_result_.backend_name))
                    .arg(last_result_.preprocess_ms, 0, 'f', 1)
                    .arg(last_result_.reconstruct_ms, 0, 'f', 1));
        }
    }
}

void MainWindow::onConfidenceSliderChanged(int value) {
    conf_display_thresh_ = static_cast<float>(value) / 100.0f;
    lbl_conf_thresh_->setText(QString::number(conf_display_thresh_, 'f', 2));
    rebuildCurrentViews();
}

void MainWindow::onCaptureClicked() {
    if (busy_.exchange(true)) return;
    joinWorker();

    auto mode = (mode_combo_->currentIndex() == 1) ? ReconstructorMode::OnnxNeuralNet
                                                   : ReconstructorMode::ClassicalDfdV2;
    btn_capture_->setEnabled(false);
    btn_capture_->setText(QStringLiteral("重建中..."));

    worker_ = std::thread([this, mode]() {
        RawSevenChannelStack raw;
        ReconstructionResult res;
        HealthCheckReport health;
        double acq_ms = 0.0;
        const bool ok = pipeline_.captureAndReconstruct(mode, raw, res, health, &acq_ms);

        QMetaObject::invokeMethod(
            this,
            [this, ok, raw = std::move(raw), res = std::move(res), health = std::move(health), acq_ms]() mutable {
                busy_.store(false);
                btn_capture_->setEnabled(true);
                btn_capture_->setText(QStringLiteral("采集重建"));

                if (!ok) {
                    for (const auto& e : health.errors) logMessage(QStringLiteral("[错误] ") + QString::fromStdString(e));
                    return;
                }

                last_raw_ = std::move(raw);
                last_result_ = std::move(res);
                unleveled_depth_um_ = last_result_.depth_um;
                display_z_min_ = kMinDepthUm;
                display_z_max_ = kMaxDepthUm;
                metric_plane_val_->setText(QStringLiteral("坐标系：原始未调平"));

                rebuildCurrentViews();
                updateChannelGrid();

                const int y_mid = last_result_.depth_um.height / 2;
                onProfileLineChanged(24, y_mid, last_result_.depth_um.width - 24, y_mid);

                status_perf_->setText(
                    QStringLiteral("%1   ·   采集 %2 ms   ·   预处理 %3 ms   ·   重建 %4 ms")
                        .arg(QString::fromStdString(last_result_.backend_name))
                        .arg(acq_ms, 0, 'f', 1)
                        .arg(last_result_.preprocess_ms, 0, 'f', 1)
                        .arg(last_result_.reconstruct_ms, 0, 'f', 1));

                for (const auto& w : health.warnings) logMessage(QStringLiteral("[告警] ") + QString::fromStdString(w));
                for (const auto& w : last_result_.warnings) logMessage(QStringLiteral("[提示] ") + QString::fromStdString(w));
                logMessage(QStringLiteral("完成 7 通道多核重建 (%1×%2, 预处理 %3 ms, 重建 %4 ms)。")
                               .arg(last_result_.depth_um.width)
                               .arg(last_result_.depth_um.height)
                               .arg(last_result_.preprocess_ms, 0, 'f', 1)
                               .arg(last_result_.reconstruct_ms, 0, 'f', 1));
            },
            Qt::QueuedConnection);
    });
}

void MainWindow::onImportSevenImages() {
    if (busy_.load()) return;
    QStringList files = QFileDialog::getOpenFileNames(
        this,
        QStringLiteral("请选择 6 张通道图 (CH1, CH2, CH3, CH5, CH6, CH7)"),
        {},
        QStringLiteral("Images (*.png *.tif *.tiff *.bmp *.jpg)"));
    if (files.isEmpty()) return;
    if (files.size() != kNumChannels) {
        logMessage(QStringLiteral("[提示] 当前为无绿光 6 通道版本，请正好选择 6 张图像（当前选中 %1 张）。").arg(files.size()));
        return;
    }
    std::sort(files.begin(), files.end());

    RawSevenChannelStack imported;
    for (int ch = 0; ch < kNumChannels; ++ch) {
        QImage img(files[ch]);
        if (img.isNull()) {
            logMessage(QStringLiteral("[错误] 无法读取图像: ") + files[ch]);
            return;
        }
        if (ch == 0) {
            imported.width = img.width();
            imported.height = img.height();
        } else if (img.width() != imported.width || img.height() != imported.height) {
            img = img.scaled(imported.width, imported.height, Qt::IgnoreAspectRatio, Qt::SmoothTransformation);
        }

        ImageU16 frame(imported.width, imported.height, 0);
        if (img.format() == QImage::Format_Grayscale16) {
            for (int y = 0; y < imported.height; ++y) {
                const auto* row = reinterpret_cast<const uint16_t*>(img.constScanLine(y));
                for (int x = 0; x < imported.width; ++x) {
                    frame.at(x, y) = static_cast<uint16_t>(row[x] >> 4); // 16-bit -> 12-bit [0, 4095]
                }
            }
        } else {
            QImage gray = img.convertToFormat(QImage::Format_Grayscale8);
            for (int y = 0; y < imported.height; ++y) {
                const uchar* row = gray.constScanLine(y);
                for (int x = 0; x < imported.width; ++x) {
                    frame.at(x, y) = static_cast<uint16_t>(static_cast<uint32_t>(row[x]) * kMaxAdcValue / 255u);
                }
            }
        }
        imported.frames[ch] = std::move(frame);
        imported.exposure_ms[ch] = 10.0f;
    }

    // Adapt calibration dimensions cleanly if external image size differs from current calibration
    if (imported.width != pipeline_.calibration().meta.roi_width ||
        imported.height != pipeline_.calibration().meta.roi_height) {
        auto adapted = CalibrationData::createDefault(imported.width, imported.height);
        adapted.meta.um_per_pixel = pipeline_.calibration().meta.um_per_pixel;
        // Neutral dark/flat for pre-captured external test images
        std::fill(adapted.dark_frame.data.begin(), adapted.dark_frame.data.end(), 0.0f);
        for (int ch = 0; ch < kNumChannels; ++ch) {
            std::fill(adapted.flat_gain[ch].data.begin(), adapted.flat_gain[ch].data.end(), 1.0f);
            adapted.warp_params[ch] = ChannelWarpParams{};
        }
        adapted.buildWarpLuts();
        pipeline_.setCalibration(std::move(adapted));
    }

    last_raw_ = std::move(imported);
    auto mode = (mode_combo_->currentIndex() == 1) ? ReconstructorMode::OnnxNeuralNet
                                                   : ReconstructorMode::ClassicalDfdV2;
    std::string err;
    if (pipeline_.reconstructFromRaw(last_raw_, mode, last_result_, &err)) {
        unleveled_depth_um_ = last_result_.depth_um;
        display_z_min_ = kMinDepthUm;
        display_z_max_ = kMaxDepthUm;
        metric_plane_val_->setText(QStringLiteral("坐标系：外部 7 通道图"));
        rebuildCurrentViews();
        updateChannelGrid();
        status_perf_->setText(
            QStringLiteral("%1   ·   导入 %2×%3   ·   预处理 %4 ms   ·   重建 %5 ms")
                .arg(QString::fromStdString(last_result_.backend_name))
                .arg(last_result_.depth_um.width)
                .arg(last_result_.depth_um.height)
                .arg(last_result_.preprocess_ms, 0, 'f', 1)
                .arg(last_result_.reconstruct_ms, 0, 'f', 1));
        logMessage(QStringLiteral("成功导入并重建 7 张通道图 (%1×%2)。")
                       .arg(last_result_.depth_um.width)
                       .arg(last_result_.depth_um.height));
    } else {
        logMessage(QStringLiteral("[错误] 导入重建失败: ") + QString::fromStdString(err));
    }
}

void MainWindow::rebuildCurrentViews() {
    if (last_result_.depth_um.empty()) return;
    QImage edof_q = (chk_true_color_ && chk_true_color_->isChecked() && !last_result_.true_color_rgb.empty())
                        ? toTrueColorQImage(last_result_.true_color_rgb)
                        : toGrayQImage(last_result_.edof_image);
    QImage depth_q = toDepthColormapQImage(
        last_result_.depth_um, last_result_.confidence, display_z_min_, display_z_max_, conf_display_thresh_);
    QImage conf_q = toGrayQImage(last_result_.confidence);

    edof_view_->setImage(edof_q);
    depth_view_->setImage(depth_q);
    conf_view_->setImage(conf_q);
    depth_analysis_view_->setImage(depth_q);

    colorbar_overview_->setRange(display_z_min_, display_z_max_);
    colorbar_analysis_->setRange(display_z_min_, display_z_max_);
}

void MainWindow::updateChannelGrid() {
    if (!last_raw_.valid()) return;
    for (int ch = 0; ch < kNumChannels; ++ch) {
        channel_views_[ch]->setImage(toRaw12QImage(last_raw_.frames[ch]));
    }
}

void MainWindow::onLoadCalibration() {
    QString path = QFileDialog::getOpenFileName(this, QStringLiteral("加载标定包"), {}, QStringLiteral("Calibration (*.ccal)"));
    if (path.isEmpty()) return;
    CalibrationData cal;
    std::string err;
    if (CalibrationData::loadFromFile(path.toStdString(), cal, &err)) {
        pipeline_.setCalibration(std::move(cal));
        logMessage(QStringLiteral("已加载标定包: ") + path);
    } else {
        logMessage(QStringLiteral("[错误] 加载失败: ") + QString::fromStdString(err));
    }
}

void MainWindow::onLoadOnnxModel() {
    QString path = QFileDialog::getOpenFileName(this, QStringLiteral("加载 AI 模型"), {}, QStringLiteral("ONNX (*.onnx)"));
    if (path.isEmpty()) return;
    OnnxReconstructorConfig cfg;
    cfg.model_path = path.toStdString();
    std::string err;
    if (pipeline_.loadOnnxModel(cfg, &err)) {
        mode_combo_->setCurrentIndex(1);
        logMessage(QStringLiteral("ONNX 模型加载并预热完成: ") + path);
    } else {
        logMessage(QStringLiteral("[提示] ") + QString::fromStdString(err));
    }
}

void MainWindow::onSaveRaw7() {
    if (!last_raw_.valid()) return;
    QString path = QFileDialog::getSaveFileName(this, QStringLiteral("录制原始数据"), "capture.raw7", QStringLiteral("Raw7 (*.raw7)"));
    if (path.isEmpty()) return;
    std::string err;
    if (RawRecorder::save(path.toStdString(), last_raw_, &err)) {
        logMessage(QStringLiteral("已保存 .raw7: ") + path);
    }
}

void MainWindow::onLoadRaw7() {
    QString path = QFileDialog::getOpenFileName(this, QStringLiteral("回放离线数据"), {}, QStringLiteral("Raw7 (*.raw7)"));
    if (path.isEmpty()) return;
    std::string err;
    if (!RawRecorder::load(path.toStdString(), last_raw_, &err)) {
        logMessage(QStringLiteral("[错误] ") + QString::fromStdString(err));
        return;
    }
    auto mode = (mode_combo_->currentIndex() == 1) ? ReconstructorMode::OnnxNeuralNet
                                                   : ReconstructorMode::ClassicalDfdV2;
    if (pipeline_.reconstructFromRaw(last_raw_, mode, last_result_, &err)) {
        unleveled_depth_um_ = last_result_.depth_um;
        display_z_min_ = kMinDepthUm;
        display_z_max_ = kMaxDepthUm;
        rebuildCurrentViews();
        updateChannelGrid();
        logMessage(QStringLiteral("离线回放完成: ") + path);
    }
}

void MainWindow::onLevelPlane() {
    if (last_result_.depth_um.empty()) return;
    auto plane = MeasurementEngine::fitPlaneRansac(last_result_.depth_um, last_result_.confidence);
    last_result_.depth_um = MeasurementEngine::applyPlaneLeveling(last_result_.depth_um, plane);

    float lo = 1e9f, hi = -1e9f;
    for (size_t i = 0; i < last_result_.depth_um.size(); ++i) {
        if (last_result_.confidence.data[i] >= conf_display_thresh_) {
            lo = std::min(lo, last_result_.depth_um.data[i]);
            hi = std::max(hi, last_result_.depth_um.data[i]);
        }
    }
    if (hi > lo) {
        display_z_min_ = lo;
        display_z_max_ = hi;
    }
    metric_plane_val_->setText(
        QStringLiteral("已调平 · 内点 %1% · RMSE %2 µm")
            .arg(plane.inlier_ratio * 100.0, 0, 'f', 1)
            .arg(plane.rmse_um, 0, 'f', 2));
    rebuildCurrentViews();
    logMessage(metric_plane_val_->text());
}

void MainWindow::onResetLeveling() {
    if (unleveled_depth_um_.empty()) return;
    last_result_.depth_um = unleveled_depth_um_;
    display_z_min_ = kMinDepthUm;
    display_z_max_ = kMaxDepthUm;
    metric_plane_val_->setText(QStringLiteral("坐标系：原始未调平"));
    rebuildCurrentViews();
}

void MainWindow::onMeasureStep() {
    if (last_result_.depth_um.empty()) return;
    const int w = last_result_.depth_um.width;
    const int h = last_result_.depth_um.height;

    RoiRect lower_roi{w / 8, h / 4, w / 4, h / 2};
    RoiRect upper_roi{5 * w / 8, h / 4, w / 4, h / 2};
    if (specimen_combo_->currentIndex() == 2) {
        lower_roi = RoiRect{w / 16, h / 8, w / 8, 3 * h / 4};
        upper_roi = RoiRect{3 * w / 8, 3 * h / 8, w / 4, h / 4};
    }

    auto rep = MeasurementEngine::measureStepHeight(
        last_result_.depth_um, last_result_.confidence, lower_roi, upper_roi, conf_display_thresh_);
    metric_step_val_->setText(QString("%1 µm").arg(rep.step_height_um, 0, 'f', 2));
    metric_sigma_val_->setText(QString("±%1 µm").arg(rep.uncertainty_sigma_um, 0, 'f', 2));
    logMessage(QStringLiteral("台阶测量: ΔZ=%1 µm (下 %2 µm, 上 %3 µm, σ=%4 µm)")
                   .arg(rep.step_height_um, 0, 'f', 2)
                   .arg(rep.lower_median_um, 0, 'f', 2)
                   .arg(rep.upper_median_um, 0, 'f', 2)
                   .arg(rep.uncertainty_sigma_um, 0, 'f', 2));
}

void MainWindow::onExportPly() {
    if (last_result_.depth_um.empty()) return;
    QString path = QFileDialog::getSaveFileName(this, QStringLiteral("导出 3D 点云 PLY"), "surface.ply", QStringLiteral("PLY (*.ply)"));
    if (path.isEmpty()) return;
    if (MeasurementEngine::exportPointCloudPly(path.toStdString(), last_result_, pipeline_.calibration().meta.um_per_pixel, conf_display_thresh_)) {
        logMessage(QStringLiteral("已导出真彩 3D PLY: ") + path);
    }
}

void MainWindow::onExportCsv() {
    if (last_result_.depth_um.empty()) return;
    QString path = QFileDialog::getSaveFileName(this, QStringLiteral("导出深度 CSV"), "depth.csv", QStringLiteral("CSV (*.csv)"));
    if (path.isEmpty()) return;
    if (MeasurementEngine::exportDepthCsv(path.toStdString(), last_result_.depth_um, last_result_.confidence, pipeline_.calibration().meta.um_per_pixel)) {
        logMessage(QStringLiteral("已导出深度 CSV: ") + path);
    }
}

void MainWindow::onExportPgm16() {
    if (last_result_.edof_image.empty()) return;
    QString path = QFileDialog::getSaveFileName(this, QStringLiteral("导出 16-bit EDOF"), "edof_16bit.pgm", QStringLiteral("PGM (*.pgm)"));
    if (path.isEmpty()) return;
    if (MeasurementEngine::exportEdofPgm16(path.toStdString(), last_result_.edof_image)) {
        logMessage(QStringLiteral("已导出 16-bit PGM: ") + path);
    }
}

void MainWindow::onPixelHovered(int x, int y) {
    if (last_result_.depth_um.empty()) return;
    const float pitch = pipeline_.calibration().meta.um_per_pixel;
    const float z = last_result_.depth_um.atClamped(x, y);
    const float c = last_result_.confidence.atClamped(x, y);
    status_cursor_->setText(
        QStringLiteral("X %1 µm   Y %2 µm   ·   Z %3 µm   ·   置信度 %4")
            .arg(x * pitch, 0, 'f', 1)
            .arg(y * pitch, 0, 'f', 1)
            .arg(z, 0, 'f', 2)
            .arg(c, 0, 'f', 2));
}

void MainWindow::onProfileLineChanged(int x0, int y0, int x1, int y1) {
    if (last_result_.depth_um.empty()) return;
    auto pts = MeasurementEngine::extractProfile(
        last_result_, pipeline_.calibration().meta.um_per_pixel, x0, y0, x1, y1);
    profile_plot_->setProfile(pts);

    // Live step height readout along any arbitrary drawn cross-section (first 25% vs last 25% plateau)
    if (pts.size() >= 12) {
        const size_t seg = pts.size() / 4;
        std::vector<float> a_vals, b_vals;
        for (size_t i = 0; i < seg; ++i) {
            if (pts[i].confidence >= conf_display_thresh_) a_vals.push_back(pts[i].depth_um);
        }
        for (size_t i = pts.size() - seg; i < pts.size(); ++i) {
            if (pts[i].confidence >= conf_display_thresh_) b_vals.push_back(pts[i].depth_um);
        }
        if (a_vals.size() >= 3 && b_vals.size() >= 3) {
            std::sort(a_vals.begin(), a_vals.end());
            std::sort(b_vals.begin(), b_vals.end());
            const float med_a = a_vals[a_vals.size() / 2];
            const float med_b = b_vals[b_vals.size() / 2];
            auto calcStd = [](const std::vector<float>& v, float m) {
                double sq = 0.0;
                for (float x : v) sq += static_cast<double>(x - m) * static_cast<double>(x - m);
                return std::sqrt(sq / static_cast<double>(v.size()));
            };
            const double sig = std::sqrt(std::pow(calcStd(a_vals, med_a), 2) + std::pow(calcStd(b_vals, med_b), 2));
            metric_step_val_->setText(QString("%1 µm").arg(std::abs(med_b - med_a), 0, 'f', 2));
            metric_sigma_val_->setText(QString("±%1 µm").arg(sig, 0, 'f', 2));
        }
    }
}

void MainWindow::logMessage(const QString& msg) {
    log_view_->append(msg);
}

} // namespace edof
