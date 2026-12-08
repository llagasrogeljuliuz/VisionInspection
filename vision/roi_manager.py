# vision/roi_manager.py

from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Qt
from PySide6.QtCore import QRect
from PySide6.QtCore import Signal
from PySide6.QtGui import QPainter
from PySide6.QtGui import QColor
from PySide6.QtGui import QPen

from settings_manager import settings_manager


class ROISelector(QLabel):

    roi_changed = Signal(dict)

    def __init__(self):

        super().__init__()

        self.setMouseTracking(True)

        self.selecting = False

        self.start_x = 0
        self.start_y = 0

        self.end_x = 0
        self.end_y = 0

        self.source_width = 0
        self.source_height = 0
        self.selection_enabled = False

        settings = settings_manager.load()

        roi = settings.get("roi", {})

        self.roi_rect = QRect(
            roi.get("x", 0),
            roi.get("y", 0),
            roi.get("width", 300),
            roi.get("height", 300)
        )

    # --------------------------------
    # Mouse Press
    # --------------------------------
    def mousePressEvent(self, event):

        if event.button() == Qt.LeftButton:

            if not self.selection_enabled:
                return

            mapped = self.widget_to_image(event.position().x(), event.position().y())

            if mapped is None:
                return

            self.selecting = True

            self.start_x, self.start_y = mapped

            self.end_x = self.start_x
            self.end_y = self.start_y

            self.update()

    # --------------------------------
    # Mouse Move
    # --------------------------------
    def mouseMoveEvent(self, event):

        if self.selecting and self.selection_enabled:

            mapped = self.widget_to_image(event.position().x(), event.position().y())

            if mapped is not None:
                self.end_x, self.end_y = mapped

            self.update()

    # --------------------------------
    # Mouse Release
    # --------------------------------
    def mouseReleaseEvent(self, event):

        if event.button() == Qt.LeftButton:

            mapped = self.widget_to_image(event.position().x(), event.position().y())

            if mapped is not None:
                self.end_x, self.end_y = mapped

            self.selecting = False

            x = int(min(self.start_x, self.end_x))
            y = int(min(self.start_y, self.end_y))

            width = int(abs(self.end_x - self.start_x))
            height = int(abs(self.end_y - self.start_y))

            if width > 0 and height > 0:
                self.roi_rect = QRect(x, y, width, height)

                self.save_roi()

            self.update()

    # --------------------------------
    # Paint ROI
    # --------------------------------
    def paintEvent(self, event):

        super().paintEvent(event)

        painter = QPainter(self)

        pen = QPen(
            QColor(0, 255, 0)
        )

        pen.setWidth(2)

        painter.setPen(pen)

        display_rect = self.display_rect()

        if display_rect is None:
            return

        scale_x = display_rect.width() / max(1, self.source_width)
        scale_y = display_rect.height() / max(1, self.source_height)

        if self.selecting:

            rect = QRect(
                int(display_rect.x() + min(self.start_x, self.end_x) * scale_x),
                int(display_rect.y() + min(self.start_y, self.end_y) * scale_y),
                int(abs(self.end_x - self.start_x) * scale_x),
                int(abs(self.end_y - self.start_y) * scale_y)
            )

            painter.drawRect(rect)

        else:

            painter.drawRect(self.image_rect_to_widget(self.roi_rect, display_rect))

    def set_frame_size(self, width, height):

        self.source_width = width
        self.source_height = height

    def set_selection_enabled(self, enabled):

        self.selection_enabled = enabled
        self.setCursor(Qt.CrossCursor if enabled else Qt.ArrowCursor)

    def display_rect(self):

        pixmap = self.pixmap()

        if pixmap is None or pixmap.isNull():
            return None

        return QRect(
            (self.width() - pixmap.width()) // 2,
            (self.height() - pixmap.height()) // 2,
            pixmap.width(),
            pixmap.height()
        )

    def widget_to_image(self, x, y):

        display_rect = self.display_rect()

        if display_rect is None or self.source_width <= 0 or self.source_height <= 0:
            return None

        if not display_rect.contains(int(x), int(y)):
            return None

        image_x = int((x - display_rect.x()) * self.source_width / display_rect.width())
        image_y = int((y - display_rect.y()) * self.source_height / display_rect.height())

        return (
            min(max(image_x, 0), self.source_width),
            min(max(image_y, 0), self.source_height)
        )

    def image_rect_to_widget(self, rect, display_rect):

        scale_x = display_rect.width() / max(1, self.source_width)
        scale_y = display_rect.height() / max(1, self.source_height)

        return QRect(
            int(display_rect.x() + rect.x() * scale_x),
            int(display_rect.y() + rect.y() * scale_y),
            int(rect.width() * scale_x),
            int(rect.height() * scale_y)
        )

    # --------------------------------
    # Save ROI
    # --------------------------------
    def save_roi(self):

        settings = settings_manager.load()

        settings["roi"] = {

            "x": self.roi_rect.x(),
            "y": self.roi_rect.y(),
            "width": self.roi_rect.width(),
            "height": self.roi_rect.height()
        }

        settings_manager.save(
            settings
        )

        self.roi_changed.emit(
            settings["roi"]
        )

    # --------------------------------
    # Load ROI
    # --------------------------------
    def load_roi(self):

        settings = settings_manager.load()

        roi = settings.get(
            "roi",
            {}
        )

        self.roi_rect = QRect(
            roi.get("x", 0),
            roi.get("y", 0),
            roi.get("width", 300),
            roi.get("height", 300)
        )

        self.update()

    # --------------------------------
    # Get ROI
    # --------------------------------
    def get_roi(self):

        return {

            "x": self.roi_rect.x(),
            "y": self.roi_rect.y(),
            "width": self.roi_rect.width(),
            "height": self.roi_rect.height()
        }

    # --------------------------------
    # Clear ROI
    # --------------------------------
    def clear_roi(self):

        self.roi_rect = QRect(
            0,
            0,
            300,
            300
        )

        self.save_roi()

        self.update()

    def set_frame_pixmap(self, pixmap, source_width, source_height):

        self.set_frame_size(source_width, source_height)
        self.setPixmap(pixmap)
        self.update()