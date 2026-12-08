import cv2

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget
)


class TestImagePage(QWidget):

    test_requested = Signal(object)

    def __init__(self):

        super().__init__()

        self.image = None
        self.image_path = None

        self.setup_ui()

    def setup_ui(self):

        root = QVBoxLayout(self)

        actions = QHBoxLayout()
        self.btn_load = QPushButton("Upload Test Image")
        self.btn_run = QPushButton("Test Detection")
        self.btn_run.setEnabled(False)
        self.lbl_path = QLabel("No image selected")
        self.lbl_path.setTextInteractionFlags(Qt.TextSelectableByMouse)

        actions.addWidget(self.btn_load)
        actions.addWidget(self.btn_run)
        actions.addWidget(self.lbl_path, 1)
        root.addLayout(actions)

        content = QHBoxLayout()

        self.lbl_image = QLabel("Upload an image to test detection")
        self.lbl_image.setAlignment(Qt.AlignCenter)
        self.lbl_image.setMinimumSize(640, 480)
        self.lbl_image.setStyleSheet(
            "background-color: black; color: white; border: 1px solid gray;"
        )
        content.addWidget(self.lbl_image, 3)

        result_group = QGroupBox("Offline Test Result")
        result_layout = QVBoxLayout(result_group)
        self.lbl_result = QLabel("NOT TESTED")
        self.lbl_result.setAlignment(Qt.AlignCenter)
        self.lbl_result.setStyleSheet(
            "background-color: gray; color: white; font-size: 30px; font-weight: bold;"
        )
        result_layout.addWidget(self.lbl_result)

        details = QFormLayout()
        self.lbl_confidence = QLabel("--")
        self.lbl_class_name = QLabel("--")
        self.lbl_detection_count = QLabel("--")

        details.addRow("Confidence", self.lbl_confidence)
        details.addRow("Detected class", self.lbl_class_name)
        details.addRow("Detections", self.lbl_detection_count)
        result_layout.addLayout(details)
        result_layout.addStretch(1)
        content.addWidget(result_group, 1)

        root.addLayout(content, 1)

        self.btn_load.clicked.connect(self.load_image)
        self.btn_run.clicked.connect(self.run_test)

    def load_image(self):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Test Image",
            "",
            "Images (*.jpg *.jpeg *.png *.bmp *.tif *.tiff)"
        )

        if not path:
            return

        image = cv2.imread(path)

        if image is None:
            QMessageBox.warning(self, "Test Image", "The selected file could not be read as an image.")
            return

        self.image = image
        self.image_path = path
        self.lbl_path.setText(path)
        self.btn_run.setEnabled(True)
        self.show_image()
        self.show_test_result({"result": "READY", "confidence": 0})

    def show_image(self):

        if self.image_path is None:
            return

        pixmap = QPixmap(self.image_path)
        self.lbl_image.setPixmap(
            pixmap.scaled(
                self.lbl_image.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )

    def resizeEvent(self, event):

        super().resizeEvent(event)
        self.show_image()

    def run_test(self):

        if self.image is not None:
            self.test_requested.emit(self.image.copy())

    def show_test_result(self, result):

        status = result.get("result", "UNKNOWN")
        colors = {
            "PASS": "green",
            "FAIL": "red",
            "NO_PART": "orange",
            "READY": "gray"
        }
        self.lbl_result.setText(status)
        self.lbl_result.setStyleSheet(
            f"background-color: {colors.get(status, 'gray')}; "
            "color: white; font-size: 30px; font-weight: bold;"
        )

        self.lbl_confidence.setText(f"{result.get('confidence', 0):.2f}%")
        self.lbl_class_name.setText(result.get("class_name") or "No detection")
        self.lbl_detection_count.setText(
            str(len(result.get("detections", [])))
        )