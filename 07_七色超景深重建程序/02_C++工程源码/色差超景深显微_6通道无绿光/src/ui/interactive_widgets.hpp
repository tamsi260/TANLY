#pragma once

#include "edof/algo/measurement.hpp"

#include <QImage>
#include <QPoint>
#include <QWidget>
#include <vector>

namespace edof {

// High-DPI aspect-ratio preserving image canvas with pixel hover & optional line-profile drawing.
class ImageCanvasWidget : public QWidget {
    Q_OBJECT
public:
    explicit ImageCanvasWidget(QWidget* parent = nullptr);

    void setImage(const QImage& img);
    void setLineDrawEnabled(bool enabled);
    void setPlaceholderText(const QString& text);
    void clearProfileLine();

signals:
    void pixelHovered(int x, int y);
    void profileLineChanged(int x0, int y0, int x1, int y1);

protected:
    void paintEvent(QPaintEvent* event) override;
    void mouseMoveEvent(QMouseEvent* event) override;
    void mousePressEvent(QMouseEvent* event) override;
    void mouseReleaseEvent(QMouseEvent* event) override;

private:
    QRectF imageTargetRect() const;
    bool widgetToImage(const QPointF& pt, int& out_x, int& out_y) const;
    QPointF imageToWidget(int ix, int iy) const;

    QImage image_;
    QString placeholder_ = QStringLiteral("暂无图像");
    bool line_draw_enabled_ = false;
    bool dragging_ = false;
    bool has_line_ = false;
    QPoint line_start_;
    QPoint line_end_;
};

// Clean vertical pseudo-color legend for depth map (um).
class DepthColorbarWidget : public QWidget {
    Q_OBJECT
public:
    explicit DepthColorbarWidget(QWidget* parent = nullptr);
    void setRange(float min_um, float max_um);

protected:
    void paintEvent(QPaintEvent* event) override;

private:
    float min_um_ = kMinDepthUm;
    float max_um_ = kMaxDepthUm;
};

// Clean antialiased cross-section profile chart (distance in um vs depth in um).
class ProfilePlotWidget : public QWidget {
    Q_OBJECT
public:
    explicit ProfilePlotWidget(QWidget* parent = nullptr);
    void setProfile(const std::vector<ProfilePoint>& pts);

protected:
    void paintEvent(QPaintEvent* event) override;

private:
    std::vector<ProfilePoint> pts_;
};

// Shared perceptually smooth colormap helper (Blue -> Cyan -> Green -> Yellow -> Red)
QColor depthToColor(float t);

} // namespace edof
