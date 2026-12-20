#pragma once

#include "edof/app/pipeline_service.hpp"
#include "edof/hal/mock_hardware.hpp"
#include "edof/hal/serial_led_controller.hpp"
#include "edof/hal/toupcam_camera.hpp"
#include "interactive_widgets.hpp"

#include <QMainWindow>
#include <array>
#include <atomic>
#include <memory>
#include <thread>

class QButtonGroup;
class QCheckBox;
class QComboBox;
class QFrame;
class QLabel;
class QLineEdit;
class QPushButton;
class QSlider;
class QStackedWidget;
class QTextEdit;

namespace edof {

class MainWindow : public QMainWindow {
    Q_OBJECT
public:
    explicit MainWindow(QWidget* parent = nullptr);
    ~MainWindow() override;

private slots:
    void onCaptureClicked();
    void onImportSevenImages();
    void onHardwareSourceChanged(int index);
    void onConnectSerialLed();
    void onSpecimenChanged(int index);
    void onAlgorithmParamChanged();
    void onTrueColorToggled(bool checked);
    void onConfidenceSliderChanged(int value);
    void onLoadCalibration();
    void onLoadOnnxModel();
    void onSaveRaw7();
    void onLoadRaw7();
    void onLevelPlane();
    void onResetLeveling();
    void onMeasureStep();
    void onExportPly();
    void onExportCsv();
    void onExportPgm16();
    void onPixelHovered(int x, int y);
    void onProfileLineChanged(int x0, int y0, int x1, int y1);
    void onToggleLogDrawer();

private:
    void applyMinimalTheme();
    void setupUi();
    void rebuildCurrentViews();
    void updateChannelGrid();
    void logMessage(const QString& msg);
    void joinWorker();

    std::thread worker_;
    std::atomic<bool> busy_{false};

    PipelineService pipeline_;
    std::shared_ptr<MockLedController> mock_led_;
    std::shared_ptr<MockChromaticCamera> mock_cam_;
    std::shared_ptr<ToupcamCamera> real_cam_;
    std::shared_ptr<SerialLedController> serial_led_;

    RawSevenChannelStack last_raw_;
    ReconstructionResult last_result_;
    ImageF32 unleveled_depth_um_;
    float conf_display_thresh_ = 0.15f;
    float display_z_min_ = kMinDepthUm;
    float display_z_max_ = kMaxDepthUm;

    // Header controls
    QButtonGroup* nav_group_ = nullptr;
    QPushButton* btn_capture_ = nullptr;

    // Center stacked workspace
    QStackedWidget* center_stack_ = nullptr;
    ImageCanvasWidget* edof_view_ = nullptr;
    ImageCanvasWidget* depth_view_ = nullptr;
    ImageCanvasWidget* conf_view_ = nullptr;
    DepthColorbarWidget* colorbar_overview_ = nullptr;

    ImageCanvasWidget* depth_analysis_view_ = nullptr;
    DepthColorbarWidget* colorbar_analysis_ = nullptr;
    ProfilePlotWidget* profile_plot_ = nullptr;

    std::array<ImageCanvasWidget*, kNumChannels> channel_views_{};

    // Right minimalist sidebar
    QLabel* metric_step_val_ = nullptr;
    QLabel* metric_sigma_val_ = nullptr;
    QLabel* metric_plane_val_ = nullptr;

    QComboBox* specimen_combo_ = nullptr;
    QComboBox* hw_source_combo_ = nullptr;
    QComboBox* mode_combo_ = nullptr;
    QLineEdit* serial_port_edit_ = nullptr;
    QPushButton* btn_serial_connect_ = nullptr;

    QCheckBox* chk_true_color_ = nullptr;
    QCheckBox* chk_albedo_inv_ = nullptr;
    QCheckBox* chk_conf_smooth_ = nullptr;
    QSlider* slider_conf_thresh_ = nullptr;
    QLabel* lbl_conf_thresh_ = nullptr;

    // Collapsible log drawer & status bar
    QFrame* log_drawer_ = nullptr;
    QTextEdit* log_view_ = nullptr;
    QPushButton* btn_toggle_log_ = nullptr;
    QLabel* status_perf_ = nullptr;
    QLabel* status_cursor_ = nullptr;
};

} // namespace edof
