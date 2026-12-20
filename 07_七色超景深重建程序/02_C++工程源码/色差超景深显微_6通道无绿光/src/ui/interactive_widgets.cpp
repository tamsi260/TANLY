#include "interactive_widgets.hpp"

#include <QMouseEvent>
#include <QPainter>
#include <QPainterPath>

#include <algorithm>
#include <cmath>

namespace edof {

QColor depthToColor(float t) {
    t = std::clamp(t, 0.0f, 1.0f);
    // Clean scientific palette (deep indigo -> cyan -> emerald -> amber -> crimson)
    float r = std::clamp(1.5f - std::abs(4.0f * t - 3.0f), 0.0f, 1.0f);
    float g = std::clamp(1.5f - std::abs(4.0f * t - 2.0f), 0.0f, 1.0f);
    float b = std::clamp(1.5f - std::abs(4.0f * t - 1.0f), 0.0f, 1.0f);
    return QColor::fromRgbF(r, g, b);
}

// ---------------------------------------------------------------------------
// ImageCanvasWidget
// ---------------------------------------------------------------------------
ImageCanvasWidget::ImageCanvasWidget(QWidget* parent) : QWidget(parent) {
    setMouseTracking(true);
    setMinimumSize(180, 180);
}

void ImageCanvasWidget::setImage(const QImage& img) {
    image_ = img;
    update();
}

void ImageCanvasWidget::setLineDrawEnabled(bool enabled) {
    line_draw_enabled_ = enabled;
    setCursor(enabled ? Qt::CrossCursor : Qt::ArrowCursor);
    update();
}

void ImageCanvasWidget::setPlaceholderText(const QString& text) {
    placeholder_ = text;
    update();
}

void ImageCanvasWidget::clearProfileLine() {
    has_line_ = false;
    dragging_ = false;
    update();
}

QRectF ImageCanvasWidget::imageTargetRect() const {
    if (image_.isNull()) return QRectF();
    const QRectF avail = rect().adjusted(8, 8, -8, -8);
    const double sx = avail.width() / static_cast<double>(image_.width());
    const double sy = avail.height() / static_cast<double>(image_.height());
    const double s = std::min(sx, sy);
    const double w = image_.width() * s;
    const double h = image_.height() * s;
    return QRectF(avail.center().x() - w * 0.5, avail.center().y() - h * 0.5, w, h);
}

bool ImageCanvasWidget::widgetToImage(const QPointF& pt, int& out_x, int& out_y) const {
    const QRectF target = imageTargetRect();
    if (!target.isValid() || !target.contains(pt)) return false;
    double fx = (pt.x() - target.left()) / target.width() * image_.width();
    double fy = (pt.y() - target.top()) / target.height() * image_.height();
    out_x = std::clamp(static_cast<int>(fx), 0, image_.width() - 1);
    out_y = std::clamp(static_cast<int>(fy), 0, image_.height() - 1);
    return true;
}

QPointF ImageCanvasWidget::imageToWidget(int ix, int iy) const {
    const QRectF target = imageTargetRect();
    if (!target.isValid()) return QPointF();
    double wx = target.left() + (static_cast<double>(ix) + 0.5) / image_.width() * target.width();
    double wy = target.top() + (static_cast<double>(iy) + 0.5) / image_.height() * target.height();
    return QPointF(wx, wy);
}

void ImageCanvasWidget::paintEvent(QPaintEvent* /*event*/) {
    QPainter p(this);
    p.setRenderHint(QPainter::Antialiasing, true);
    p.setRenderHint(QPainter::SmoothPixmapTransform, true);

    // Pure charcoal canvas so optical images pop with zero visual clutter
    p.setPen(QPen(QColor("#E5E7EB"), 1));
    p.setBrush(QColor("#111318"));
    p.drawRoundedRect(rect().adjusted(0, 0, -1, -1), 10, 10);

    if (image_.isNull()) {
        p.setPen(QColor("#6B7280"));
        p.drawText(rect(), Qt::AlignCenter, placeholder_);
        return;
    }

    const QRectF target = imageTargetRect();
    QPainterPath clip;
    clip.addRoundedRect(target, 4, 4);
    p.save();
    p.setClipPath(clip);
    p.drawImage(target, image_);
    p.restore();

    if (line_draw_enabled_ && has_line_) {
        const QPointF p0 = imageToWidget(line_start_.x(), line_start_.y());
        const QPointF p1 = imageToWidget(line_end_.x(), line_end_.y());

        p.setPen(QPen(QColor(255, 255, 255, 235), 1.8, Qt::DashLine));
        p.drawLine(p0, p1);

        p.setPen(QPen(QColor("#111827"), 1.5));
        p.setBrush(QColor("#FFFFFF"));
        p.drawEllipse(p0, 4.5, 4.5);
        p.drawEllipse(p1, 4.5, 4.5);
    }
}

void ImageCanvasWidget::mouseMoveEvent(QMouseEvent* event) {
    int ix = 0, iy = 0;
    if (widgetToImage(event->position(), ix, iy)) {
        emit pixelHovered(ix, iy);
        if (line_draw_enabled_ && dragging_) {
            line_end_ = QPoint(ix, iy);
            emit profileLineChanged(line_start_.x(), line_start_.y(), line_end_.x(), line_end_.y());
            update();
        }
    }
}

void ImageCanvasWidget::mousePressEvent(QMouseEvent* event) {
    if (line_draw_enabled_ && event->button() == Qt::LeftButton) {
        int ix = 0, iy = 0;
        if (widgetToImage(event->position(), ix, iy)) {
            dragging_ = true;
            has_line_ = true;
            line_start_ = QPoint(ix, iy);
            line_end_ = QPoint(ix, iy);
            update();
        }
    }
}

void ImageCanvasWidget::mouseReleaseEvent(QMouseEvent* event) {
    if (line_draw_enabled_ && dragging_ && event->button() == Qt::LeftButton) {
        dragging_ = false;
        int ix = 0, iy = 0;
        if (widgetToImage(event->position(), ix, iy)) {
            line_end_ = QPoint(ix, iy);
        }
        emit profileLineChanged(line_start_.x(), line_start_.y(), line_end_.x(), line_end_.y());
        update();
    }
}

// ---------------------------------------------------------------------------
// DepthColorbarWidget
// ---------------------------------------------------------------------------
DepthColorbarWidget::DepthColorbarWidget(QWidget* parent) : QWidget(parent) {
    setFixedWidth(50);
}

void DepthColorbarWidget::setRange(float min_um, float max_um) {
    min_um_ = min_um;
    max_um_ = max_um;
    update();
}

void DepthColorbarWidget::paintEvent(QPaintEvent* /*event*/) {
    QPainter p(this);
    p.setRenderHint(QPainter::Antialiasing, true);

    const int top = 12;
    const int bot = height() - 12;
    const int bar_h = std::max(24, bot - top);
    const int bar_x = 4;
    const int bar_w = 10;

    QLinearGradient grad(0, bot, 0, top);
    for (int i = 0; i <= 10; ++i) {
        float t = static_cast<float>(i) / 10.0f;
        grad.setColorAt(t, depthToColor(t));
    }
    p.setPen(Qt::NoPen);
    p.setBrush(grad);
    p.drawRoundedRect(QRect(bar_x, top, bar_w, bar_h), 5, 5);

    p.setPen(QColor("#6B7280"));
    QFont f = font();
    f.setPointSize(8);
    p.setFont(f);

    const float mid = 0.5f * (min_um_ + max_um_);
    p.drawText(bar_x + bar_w + 6, top + 6, QString("%1").arg(max_um_, 0, 'f', 0));
    p.drawText(bar_x + bar_w + 6, top + bar_h / 2 + 4, QString("%1").arg(mid, 0, 'f', 0));
    p.drawText(bar_x + bar_w + 6, bot + 2, QString("%1").arg(min_um_, 0, 'f', 0));
}

// ---------------------------------------------------------------------------
// ProfilePlotWidget
// ---------------------------------------------------------------------------
ProfilePlotWidget::ProfilePlotWidget(QWidget* parent) : QWidget(parent) {
    setMinimumHeight(180);
}

void ProfilePlotWidget::setProfile(const std::vector<ProfilePoint>& pts) {
    pts_ = pts;
    update();
}

void ProfilePlotWidget::paintEvent(QPaintEvent* /*event*/) {
    QPainter p(this);
    p.setRenderHint(QPainter::Antialiasing, true);

    p.setPen(QPen(QColor("#EAECEF"), 1));
    p.setBrush(QColor("#FFFFFF"));
    p.drawRoundedRect(rect().adjusted(0, 0, -1, -1), 10, 10);

    if (pts_.size() < 2) {
        p.setPen(QColor("#9CA3AF"));
        p.drawText(rect(), Qt::AlignCenter, QStringLiteral("在上方深度图按住鼠标左键拖拽，实时绘制高度截面轮廓 (µm)"));
        return;
    }

    float z_min = pts_[0].depth_um;
    float z_max = pts_[0].depth_um;
    float max_dist = std::max(1e-3f, pts_.back().distance_um);
    for (const auto& pt : pts_) {
        z_min = std::min(z_min, pt.depth_um);
        z_max = std::max(z_max, pt.depth_um);
    }
    const float pv = z_max - z_min;
    const float pad = std::max(5.0f, pv * 0.16f);
    const float y_lo = z_min - pad;
    const float y_hi = z_max + pad;

    const QRectF plot = rect().adjusted(56, 34, -20, -28);

    // Ultra-subtle horizontal grid
    p.setPen(QPen(QColor("#F3F4F6"), 1));
    for (int i = 0; i <= 4; ++i) {
        double y = plot.top() + plot.height() * i / 4.0;
        p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y));
    }

    QFont f = font();
    f.setPointSize(8);
    p.setFont(f);
    p.setPen(QColor("#9CA3AF"));
    p.drawText(QRectF(6, plot.top() - 6, 44, 14), Qt::AlignRight, QString("%1").arg(y_hi, 0, 'f', 1));
    p.drawText(QRectF(6, plot.center().y() - 7, 44, 14), Qt::AlignRight, QString("%1").arg(0.5f * (y_lo + y_hi), 0, 'f', 1));
    p.drawText(QRectF(6, plot.bottom() - 8, 44, 14), Qt::AlignRight, QString("%1").arg(y_lo, 0, 'f', 1));

    p.drawText(QRectF(plot.left(), plot.bottom() + 6, 80, 16), Qt::AlignLeft, QStringLiteral("0 µm"));
    p.drawText(QRectF(plot.right() - 90, plot.bottom() + 6, 90, 16), Qt::AlignRight,
               QString("%1 µm").arg(max_dist, 0, 'f', 1));

    // Clean header readout
    QFont title_f = font();
    title_f.setPointSize(9);
    title_f.setWeight(QFont::DemiBold);
    p.setFont(title_f);
    p.setPen(QColor("#111827"));
    p.drawText(QRectF(plot.left(), 8, 160, 20), Qt::AlignLeft, QStringLiteral("高度截面轮廓"));

    p.setFont(f);
    p.setPen(QColor("#4B5563"));
    p.drawText(QRectF(plot.left() + 120, 9, plot.width() - 120, 18), Qt::AlignRight,
               QString("长度 %1 µm   ·   峰谷差 PV %2 µm   ·   [%3, %4] µm")
                   .arg(max_dist, 0, 'f', 1)
                   .arg(pv, 0, 'f', 2)
                   .arg(z_min, 0, 'f', 1)
                   .arg(z_max, 0, 'f', 1));

    // Subtle soft area fill under the profile line
    QPainterPath line_path;
    for (size_t i = 0; i < pts_.size(); ++i) {
        double x = plot.left() + (pts_[i].distance_um / max_dist) * plot.width();
        double y = plot.bottom() - ((pts_[i].depth_um - y_lo) / std::max(1e-3f, y_hi - y_lo)) * plot.height();
        if (i == 0) line_path.moveTo(x, y);
        else line_path.lineTo(x, y);
    }

    QPainterPath fill_path = line_path;
    fill_path.lineTo(plot.right(), plot.bottom());
    fill_path.lineTo(plot.left(), plot.bottom());
    fill_path.closeSubpath();
    p.setPen(Qt::NoPen);
    p.setBrush(QColor(17, 24, 39, 14));
    p.drawPath(fill_path);

    p.setPen(QPen(QColor("#111827"), 2.0));
    p.setBrush(Qt::NoBrush);
    p.drawPath(line_path);
}

} // namespace edof
