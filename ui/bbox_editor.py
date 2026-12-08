from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget


class BoundingBoxEditor(QWidget):

    bbox_changed = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(420, 300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)
        self.image = QImage()
        self.image_width = 0
        self.image_height = 0
        self.bbox = None
        self._drag_mode = None
        self._drag_start = None
        self._start_bbox = None
        self._image_rect = QRectF()
        self._handle_radius = 9

    def set_image(self, image):
        if image is None or image.size == 0:
            self.image = QImage()
            self.image_width = 0
            self.image_height = 0
            self.update()
            return
        self.image = QImage(
            image.data,
            image.shape[1],
            image.shape[0],
            image.strides[0],
            QImage.Format_BGR888
        ).copy()
        self.image_width = image.shape[1]
        self.image_height = image.shape[0]
        self.update()

    def set_bbox(self, bbox):
        self.bbox = tuple(int(value) for value in bbox) if bbox else None
        self.update()

    def _fit_image_rect(self):
        if self.image.isNull() or self.image_width == 0 or self.image_height == 0:
            return QRectF()
        image_ratio = self.image_width / self.image_height
        view_ratio = self.width() / max(1, self.height())
        if view_ratio > image_ratio:
            height = self.height()
            width = height * image_ratio
        else:
            width = self.width()
            height = width / image_ratio
        return QRectF(
            (self.width() - width) / 2,
            (self.height() - height) / 2,
            width,
            height
        )

    def _to_view(self, x, y):
        rect = self._image_rect
        return QPointF(
            rect.left() + x / self.image_width * rect.width(),
            rect.top() + y / self.image_height * rect.height()
        )

    def _to_image(self, point):
        rect = self._image_rect
        x = (point.x() - rect.left()) / rect.width() * self.image_width
        y = (point.y() - rect.top()) / rect.height() * self.image_height
        return (
            max(0, min(self.image_width, int(round(x)))),
            max(0, min(self.image_height, int(round(y))))
        )

    def _bbox_view_rect(self):
        if self.bbox is None:
            return QRectF()
        first = self._to_view(self.bbox[0], self.bbox[1])
        second = self._to_view(self.bbox[2], self.bbox[3])
        return QRectF(first, second).normalized()

    def paintEvent(self, event):
        del event
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(32, 36, 39))
        self._image_rect = self._fit_image_rect()
        if self.image.isNull():
            painter.setPen(QColor(220, 220, 220))
            painter.drawText(self.rect(), Qt.AlignCenter, "Select an image to edit its box")
            return

        painter.drawImage(self._image_rect, self.image)
        if self.bbox is None:
            return

        box = self._bbox_view_rect()
        painter.setPen(QPen(QColor(40, 235, 135), 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(box)
        painter.setBrush(QColor(245, 245, 245))
        for point in (box.topLeft(), box.topRight(), box.bottomLeft(), box.bottomRight()):
            painter.drawEllipse(point, self._handle_radius / 2, self._handle_radius / 2)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton or self.image.isNull():
            return
        self._image_rect = self._fit_image_rect()
        if not self._image_rect.contains(event.position()):
            return

        point = event.position()
        box = self._bbox_view_rect()
        handles = {
            "top_left": box.topLeft(),
            "top_right": box.topRight(),
            "bottom_left": box.bottomLeft(),
            "bottom_right": box.bottomRight()
        }
        self._drag_mode = next(
            (name for name, handle in handles.items()
             if (handle - point).manhattanLength() <= self._handle_radius),
            None
        )
        if self._drag_mode is None and box.contains(point):
            self._drag_mode = "move"
        elif self._drag_mode is None:
            self._drag_mode = "create"
            self.bbox = (*self._to_image(point), *self._to_image(point))

        self._drag_start = self._to_image(point)
        self._start_bbox = self.bbox
        self.update()

    def mouseMoveEvent(self, event):
        if self._drag_mode is None or self._drag_start is None or self._start_bbox is None:
            return
        current_x, current_y = self._to_image(event.position())
        start_x, start_y = self._drag_start
        x1, y1, x2, y2 = self._start_bbox

        if self._drag_mode == "create":
            bbox = (start_x, start_y, current_x, current_y)
        elif self._drag_mode == "move":
            delta_x = current_x - start_x
            delta_y = current_y - start_y
            width = x2 - x1
            height = y2 - y1
            moved_x = max(0, min(self.image_width - width, x1 + delta_x))
            moved_y = max(0, min(self.image_height - height, y1 + delta_y))
            bbox = (moved_x, moved_y, moved_x + width, moved_y + height)
        else:
            corners = {
                "top_left": (current_x, current_y, x2, y2),
                "top_right": (x1, current_y, current_x, y2),
                "bottom_left": (current_x, y1, x2, current_y),
                "bottom_right": (x1, y1, current_x, current_y)
            }
            bbox = corners[self._drag_mode]

        self.bbox = (
            max(0, min(self.image_width, min(bbox[0], bbox[2]))),
            max(0, min(self.image_height, min(bbox[1], bbox[3]))),
            max(0, min(self.image_width, max(bbox[0], bbox[2]))),
            max(0, min(self.image_height, max(bbox[1], bbox[3])))
        )
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._drag_mode is not None:
            if self.bbox and self.bbox[2] > self.bbox[0] and self.bbox[3] > self.bbox[1]:
                self.bbox_changed.emit(self.bbox)
            self._drag_mode = None
            self._drag_start = None
            self._start_bbox = None
            self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update()
