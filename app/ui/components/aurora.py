"""Painted aurora backgrounds, gradient fills and shadows.

QSS has no gradients on arbitrary shapes and no box-shadow, so the depth in
this design is painted with QPainter and QGraphicsDropShadowEffect.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QWidget

from app.ui.theme.colors import DARK, Palette, palette


def accent_gradient(rect: QRectF, active: Palette | None = None) -> QLinearGradient:
    """The signature emerald-to-lime gradient, running diagonally."""
    active = active or palette()
    gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
    gradient.setColorAt(0.0, QColor(active.accent))
    gradient.setColorAt(1.0, QColor(active.accent_2))
    return gradient


def vertical_gradient(rect: QRectF, active: Palette | None = None) -> QLinearGradient:
    active = active or palette()
    gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    gradient.setColorAt(0.0, QColor(active.bg_from))
    gradient.setColorAt(1.0, QColor(active.bg_to))
    return gradient


def paint_backdrop(painter: QPainter, rect: QRectF, active: Palette | None = None) -> None:
    """Deep base plus two very soft aurora glows."""
    active = active or palette()
    painter.fillRect(rect, QColor(active.bg))

    top_glow = QRadialGradient(
        QPointF(rect.left() + rect.width() * 0.12, rect.top()),
        max(rect.width(), rect.height()) * 0.85,
    )
    glow = QColor(active.accent)
    glow.setAlpha(34)
    top_glow.setColorAt(0.0, glow)
    top_glow.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.fillRect(rect, top_glow)

    bottom_glow = QRadialGradient(
        QPointF(rect.right(), rect.bottom()),
        max(rect.width(), rect.height()) * 0.7,
    )
    glow = QColor(active.accent_2)
    glow.setAlpha(22)
    bottom_glow.setColorAt(0.0, glow)
    bottom_glow.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.fillRect(rect, bottom_glow)


def paint_brand_panel(painter: QPainter, rect: QRectF, active: Palette | None = None) -> None:
    """Gradient brand column used by the create-vault split layout."""
    active = active or palette()
    finite = DARK
    gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
    gradient.setColorAt(0.0, QColor(finite.bg_from))
    gradient.setColorAt(0.5, QColor(active.accent).darker(320))
    gradient.setColorAt(1.0, QColor(finite.bg_to))
    path = QPainterPath()
    path.addRoundedRect(rect, 20, 20)
    painter.fillPath(path, gradient)

    glare = QRadialGradient(
        QPointF(rect.left() + rect.width() * 0.3, rect.top() + rect.height() * 0.2),
        rect.width(),
    )
    color = QColor(active.accent_2)
    color.setAlpha(40)
    glare.setColorAt(0.0, color)
    glare.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.save()
    painter.setClipPath(path)
    painter.fillRect(rect, glare)
    painter.restore()


def apply_shadow(
    widget: QWidget,
    blur: int = 24,
    dy: int = 6,
    alpha: int = 90,
    color: QColor | None = None,
) -> QGraphicsDropShadowEffect:
    """Level 1 (cards) or level 2 (dialogs) elevation."""
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, dy)
    shadow = QColor(color or QColor(0, 0, 0))
    shadow.setAlpha(alpha)
    effect.setColor(shadow)
    widget.setGraphicsEffect(effect)
    return effect


def apply_accent_glow(widget: QWidget, alpha: int = 90, blur: int = 28) -> QGraphicsDropShadowEffect:
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, 6)
    color = QColor(palette().glow)
    color.setAlpha(alpha)
    effect.setColor(color)
    widget.setGraphicsEffect(effect)
    return effect


def draw_gradient_border(
    painter: QPainter,
    rect: QRectF,
    radius: float,
    active: Palette | None = None,
    width: float = 1.4,
) -> None:
    """A thin gradient outline used for the selected entry card."""
    path = QPainterPath()
    path.addRoundedRect(rect.adjusted(width / 2, width / 2, -width / 2, -width / 2), radius, radius)
    pen_gradient = accent_gradient(rect, active)
    from PySide6.QtGui import QPen

    painter.setPen(QPen(pen_gradient, width))
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(path)


class AuroraPanel(QWidget):
    """Widget that paints the app's layered background."""

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        paint_backdrop(painter, QRectF(self.rect()))
        painter.end()
