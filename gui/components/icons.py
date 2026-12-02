"""Programmatic vector icon and logo helpers using QPainter."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)


def create_app_logo_pixmap(size: int = 64) -> QPixmap:
    """Draw the application logo: rounded blue image frame with compression zipper."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    s = float(size)
    margin = s * 0.06
    rect = QRectF(margin, margin, s - 2 * margin, s - 2 * margin)
    radius = s * 0.22

    # Soft blue outer card background
    bg_grad = QLinearGradient(0, 0, s, s)
    bg_grad.setColorAt(0.0, QColor("#E0F2FE"))
    bg_grad.setColorAt(1.0, QColor("#BAE6FD"))
    painter.setPen(QPen(QColor("#7DD3FC"), max(1.0, s * 0.025)))
    painter.setBrush(bg_grad)
    painter.drawRoundedRect(rect, radius, radius)

    # Inner image frame
    inner = QRectF(s * 0.17, s * 0.18, s * 0.56, s * 0.64)
    sky_grad = QLinearGradient(inner.left(), inner.top(), inner.right(), inner.bottom())
    sky_grad.setColorAt(0.0, QColor("#38BDF8"))
    sky_grad.setColorAt(1.0, QColor("#0284C7"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(sky_grad)
    painter.drawRoundedRect(inner, s * 0.08, s * 0.08)

    # Sun circle
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawEllipse(QRectF(s * 0.25, s * 0.27, s * 0.13, s * 0.13))

    # Mountain silhouette
    mountain = QPainterPath()
    mountain.moveTo(inner.left(), inner.bottom())
    mountain.lineTo(inner.left() + inner.width() * 0.35, inner.top() + inner.height() * 0.48)
    mountain.lineTo(inner.left() + inner.width() * 0.58, inner.top() + inner.height() * 0.68)
    mountain.lineTo(inner.left() + inner.width() * 0.78, inner.top() + inner.height() * 0.42)
    mountain.lineTo(inner.right(), inner.bottom())
    mountain.closeSubpath()
    painter.setBrush(QColor("#0F172A"))
    painter.setOpacity(0.55)
    painter.drawPath(mountain)
    painter.setOpacity(1.0)

    # Compression zipper strip on the right edge
    zip_x = s * 0.77
    painter.setPen(QPen(QColor("#0369A1"), max(1.5, s * 0.045), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPointF(zip_x, s * 0.22), QPointF(zip_x, s * 0.78))

    # Zipper teeth
    painter.setPen(QPen(QColor("#0284C7"), max(1.2, s * 0.03)))
    for i in range(5):
        y = s * (0.28 + i * 0.11)
        offset = s * 0.045 if i % 2 == 0 else -s * 0.045
        painter.drawLine(QPointF(zip_x, y), QPointF(zip_x + offset, y))

    painter.end()
    return pixmap


def create_app_icon() -> QIcon:
    """Return a multi-size QIcon for the main window."""
    icon = QIcon()
    for size in (16, 24, 32, 48, 64):
        icon.addPixmap(create_app_logo_pixmap(size))
    return icon


def _new_canvas(size: int) -> tuple[QPixmap, QPainter]:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    return pixmap, painter


def make_folder_icon(color: str = "#FFFFFF", size: int = 18) -> QIcon:
    pixmap, p = _new_canvas(size)
    s = float(size)
    p.setPen(QPen(QColor(color), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath()
    path.moveTo(s * 0.14, s * 0.28)
    path.lineTo(s * 0.38, s * 0.28)
    path.lineTo(s * 0.46, s * 0.38)
    path.lineTo(s * 0.86, s * 0.38)
    path.lineTo(s * 0.86, s * 0.78)
    path.lineTo(s * 0.14, s * 0.78)
    path.closeSubpath()
    p.drawPath(path)
    p.end()
    return QIcon(pixmap)


def make_reset_icon(color: str = "#0F172A", size: int = 18) -> QIcon:
    pixmap, p = _new_canvas(size)
    s = float(size)
    p.setPen(QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawArc(QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.64), 45 * 16, 275 * 16)
    # Arrowhead at top-right
    p.drawLine(QPointF(s * 0.68, s * 0.18), QPointF(s * 0.76, s * 0.31))
    p.drawLine(QPointF(s * 0.62, s * 0.32), QPointF(s * 0.76, s * 0.31))
    p.end()
    return QIcon(pixmap)


def make_home_icon(color: str = "#0369A1", size: int = 20) -> QIcon:
    pixmap, p = _new_canvas(size)
    s = float(size)
    p.setPen(QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QColor(color))
    roof = QPainterPath()
    roof.moveTo(s * 0.15, s * 0.48)
    roof.lineTo(s * 0.50, s * 0.18)
    roof.lineTo(s * 0.85, s * 0.48)
    roof.lineTo(s * 0.76, s * 0.48)
    roof.lineTo(s * 0.76, s * 0.82)
    roof.lineTo(s * 0.58, s * 0.82)
    roof.lineTo(s * 0.58, s * 0.58)
    roof.lineTo(s * 0.42, s * 0.58)
    roof.lineTo(s * 0.42, s * 0.82)
    roof.lineTo(s * 0.24, s * 0.82)
    roof.lineTo(s * 0.24, s * 0.48)
    roof.closeSubpath()
    p.drawPath(roof)
    p.end()
    return QIcon(pixmap)


def make_layers_icon(color: str = "#475569", size: int = 20) -> QIcon:
    pixmap, p = _new_canvas(size)
    s = float(size)
    p.setPen(QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    top = QPainterPath()
    top.moveTo(s * 0.5, s * 0.18)
    top.lineTo(s * 0.84, s * 0.36)
    top.lineTo(s * 0.5, s * 0.54)
    top.lineTo(s * 0.16, s * 0.36)
    top.closeSubpath()
    p.drawPath(top)
    for y_off in (0.14, 0.28):
        line = QPainterPath()
        line.moveTo(s * 0.16, s * (0.36 + y_off))
        line.lineTo(s * 0.5, s * (0.54 + y_off))
        line.lineTo(s * 0.84, s * (0.36 + y_off))
        p.drawPath(line)
    p.end()
    return QIcon(pixmap)


def make_info_icon(color: str = "#475569", size: int = 20) -> QIcon:
    pixmap, p = _new_canvas(size)
    s = float(size)
    p.setPen(QPen(QColor(color), 1.7))
    p.drawEllipse(QRectF(s * 0.14, s * 0.14, s * 0.72, s * 0.72))
    p.setPen(QPen(QColor(color), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawPoint(QPointF(s * 0.5, s * 0.34))
    p.drawLine(QPointF(s * 0.5, s * 0.47), QPointF(s * 0.5, s * 0.68))
    p.end()
    return QIcon(pixmap)


def make_metric_badge(kind: str, size: int = 40) -> QPixmap:
    """Create a circular soft-tinted badge icon for the 4 metric cards."""
    pixmap, p = _new_canvas(size)
    s = float(size)

    palette = {
        "ratio": ("#E0F2FE", "#0EA5E9"),
        "reduction": ("#D1FAE5", "#10B981"),
        "psnr": ("#EDE9FE", "#8B5CF6"),
        "ssim": ("#D1FAE5", "#10B981"),
    }
    bg_hex, fg_hex = palette.get(kind, ("#E0F2FE", "#0EA5E9"))

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(bg_hex))
    p.drawEllipse(QRectF(0, 0, s, s))

    pen = QPen(QColor(fg_hex), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if kind == "ratio":
        # Image/frame compression icon
        p.drawRoundedRect(QRectF(s * 0.25, s * 0.28, s * 0.50, s * 0.44), 3, 3)
        p.drawLine(QPointF(s * 0.33, s * 0.60), QPointF(s * 0.46, s * 0.46))
        p.drawLine(QPointF(s * 0.46, s * 0.46), QPointF(s * 0.56, s * 0.56))
        p.drawLine(QPointF(s * 0.56, s * 0.56), QPointF(s * 0.67, s * 0.44))
    elif kind == "reduction":
        # Leaf / efficiency curve
        leaf = QPainterPath()
        leaf.moveTo(s * 0.30, s * 0.70)
        leaf.quadTo(s * 0.30, s * 0.30, s * 0.70, s * 0.30)
        leaf.quadTo(s * 0.70, s * 0.70, s * 0.30, s * 0.70)
        p.setBrush(QColor(fg_hex))
        p.setOpacity(0.25)
        p.drawPath(leaf)
        p.setOpacity(1.0)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(leaf)
        p.drawLine(QPointF(s * 0.28, s * 0.72), QPointF(s * 0.56, s * 0.44))
    elif kind == "psnr":
        # Signal waveform
        wave = QPainterPath()
        wave.moveTo(s * 0.22, s * 0.52)
        wave.lineTo(s * 0.35, s * 0.52)
        wave.lineTo(s * 0.43, s * 0.30)
        wave.lineTo(s * 0.54, s * 0.70)
        wave.lineTo(s * 0.64, s * 0.40)
        wave.lineTo(s * 0.70, s * 0.52)
        wave.lineTo(s * 0.78, s * 0.52)
        p.drawPath(wave)
    elif kind == "ssim":
        # Filled green circle with white checkmark
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(fg_hex))
        p.drawEllipse(QRectF(s * 0.20, s * 0.20, s * 0.60, s * 0.60))
        p.setPen(QPen(QColor("#FFFFFF"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawLine(QPointF(s * 0.36, s * 0.51), QPointF(s * 0.46, s * 0.61))
        p.drawLine(QPointF(s * 0.46, s * 0.61), QPointF(s * 0.65, s * 0.40))

    p.end()
    return pixmap


def make_section_icon(kind: str, color: str = "#0EA5E9", size: int = 18) -> QPixmap:
    """Small icon for bottom card section headers."""
    pixmap, p = _new_canvas(size)
    s = float(size)
    p.setPen(QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    if kind == "bars":
        p.setBrush(QColor(color))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.48, s * 0.16, s * 0.36), 1.5, 1.5)
        p.drawRoundedRect(QRectF(s * 0.42, s * 0.20, s * 0.16, s * 0.64), 1.5, 1.5)
        p.drawRoundedRect(QRectF(s * 0.68, s * 0.36, s * 0.16, s * 0.48), 1.5, 1.5)
    elif kind == "gear":
        p.drawEllipse(QRectF(s * 0.28, s * 0.28, s * 0.44, s * 0.44))
        for dx, dy in ((0, -0.32), (0, 0.32), (-0.32, 0), (0.32, 0)):
            p.drawLine(
                QPointF(s * (0.5 + dx * 0.7), s * (0.5 + dy * 0.7)),
                QPointF(s * (0.5 + dx), s * (0.5 + dy)),
            )
    p.end()
    return pixmap


def make_status_icon(state: str = "ready", size: int = 16) -> QPixmap:
    """Small status bar indicator icon ('ready', 'success', 'error')."""
    pixmap, p = _new_canvas(size)
    s = float(size)
    colors = {
        "ready": "#10B981",
        "success": "#10B981",
        "error": "#EF4444",
    }
    fg = QColor(colors.get(state, "#10B981"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(fg)
    p.drawEllipse(QRectF(s * 0.08, s * 0.08, s * 0.84, s * 0.84))

    p.setPen(QPen(QColor("#FFFFFF"), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    if state == "error":
        p.drawLine(QPointF(s * 0.34, s * 0.34), QPointF(s * 0.66, s * 0.66))
        p.drawLine(QPointF(s * 0.66, s * 0.34), QPointF(s * 0.34, s * 0.66))
    else:
        p.drawLine(QPointF(s * 0.30, s * 0.52), QPointF(s * 0.44, s * 0.65))
        p.drawLine(QPointF(s * 0.44, s * 0.65), QPointF(s * 0.71, s * 0.36))
    p.end()
    return pixmap


def make_placeholder_illustration(kind: str = "upload", size: int = 48) -> QPixmap:
    """Subtle centered icon for empty image preview cards."""
    pixmap, p = _new_canvas(size)
    s = float(size)
    p.setPen(QPen(QColor("#94A3B8"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)

    if kind == "upload":
        # Image frame + upward arrow
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.22, s * 0.68, s * 0.56), 6, 6)
        p.drawLine(QPointF(s * 0.50, s * 0.62), QPointF(s * 0.50, s * 0.36))
        p.drawLine(QPointF(s * 0.38, s * 0.46), QPointF(s * 0.50, s * 0.36))
        p.drawLine(QPointF(s * 0.62, s * 0.46), QPointF(s * 0.50, s * 0.36))
    else:
        # Sparkle / awaiting compression image frame
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.22, s * 0.68, s * 0.56), 6, 6)
        p.drawEllipse(QRectF(s * 0.28, s * 0.34, s * 0.12, s * 0.12))
        p.drawLine(QPointF(s * 0.24, s * 0.68), QPointF(s * 0.44, s * 0.50))
        p.drawLine(QPointF(s * 0.44, s * 0.50), QPointF(s * 0.56, s * 0.60))
        p.drawLine(QPointF(s * 0.56, s * 0.60), QPointF(s * 0.74, s * 0.44))

    p.end()
    return pixmap
