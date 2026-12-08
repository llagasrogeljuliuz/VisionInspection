# ui/main_page.py

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QGroupBox,
    QFrame,
    QSizePolicy
)

from PySide6.QtGui import (
    QPixmap,
    QColor
)

from PySide6.QtCore import (
    Qt
)

from vision.roi_manager import ROISelector


class MainPage(QWidget):

    def __init__(self):

        super().__init__()

        self.camera_thread = None
        self.inspection_engine = None

        self.setup_ui()

    # -----------------------------------------
    # UI
    # -----------------------------------------
    def setup_ui(self):

        root_layout = QHBoxLayout(self)

        # ====================================
        # LEFT SIDE
        # ====================================

        left_layout = QVBoxLayout()

        camera_group = QGroupBox(
            "Live Video Feed"
        )

        camera_layout = QVBoxLayout(camera_group)

        camera_layout.setContentsMargins(8, 8, 8, 8)

        camera_layout.setAlignment(Qt.AlignCenter)

        self.video_label = ROISelector()

        self.video_label.setText("Waiting for camera...")

        self.video_label.setMinimumSize(640, 480)

        self.video_label.setAlignment(Qt.AlignCenter)

        self.video_label.setSizePolicy(
            QSizePolicy.Ignored,
            QSizePolicy.Ignored
        )

        self.video_label.setScaledContents(
            False
        )

        self.video_label.setStyleSheet(
            """
            background-color:black;
            border:2px solid gray;
            color:white;
            font-size:20px;
            """
        )

        camera_layout.addWidget(
            self.video_label,
            1,
            Qt.AlignCenter
        )

        camera_group.setLayout(
            camera_layout
        )

        left_layout.addWidget(
            camera_group
        )

        # ====================================
        # CONTROL BUTTONS
        # ====================================

        button_layout = QHBoxLayout()

        self.btn_start = QPushButton(
            "START"
        )

        self.btn_stop = QPushButton(
            "STOP"
        )

        self.btn_trigger = QPushButton(
            "INSPECT NOW"
        )

        self.btn_reset_stats = QPushButton(
            "RESET COUNTERS"
        )

        self.btn_set_roi = QPushButton("SET ROI")
        self.btn_set_roi.setCheckable(True)
        self.btn_set_roi.toggled.connect(
            self.video_label.set_selection_enabled
        )

        self.btn_start.setMinimumHeight(50)
        self.btn_stop.setMinimumHeight(50)
        self.btn_trigger.setMinimumHeight(50)

        self.btn_start.setStyleSheet(
            "background-color:green;color:white;"
        )

        self.btn_stop.setStyleSheet(
            "background-color:red;color:white;"
        )

        self.btn_trigger.setStyleSheet(
            "background-color:orange;"
        )

        button_layout.addWidget(
            self.btn_start
        )

        button_layout.addWidget(
            self.btn_stop
        )

        button_layout.addWidget(
            self.btn_trigger
        )

        button_layout.addWidget(
            self.btn_reset_stats
        )

        button_layout.addWidget(
            self.btn_set_roi
        )

        left_layout.addLayout(
            button_layout
        )

        root_layout.addLayout(
            left_layout,
            stretch=3
        )

        # ====================================
        # RIGHT SIDE
        # ====================================

        right_layout = QVBoxLayout()

        # ====================================
        # RESULT GROUP
        # ====================================

        result_group = QGroupBox(
            "Inspection Result"
        )

        result_layout = QVBoxLayout()

        self.lbl_result = QLabel(
            "WAITING"
        )

        self.lbl_result.setAlignment(
            Qt.AlignCenter
        )

        self.lbl_result.setStyleSheet(
            """
            font-size:36px;
            font-weight:bold;
            color:white;
            background-color:gray;
            """
        )

        self.lbl_confidence = QLabel(
            "Confidence : 0%"
        )

        self.lbl_confidence.setAlignment(
            Qt.AlignCenter
        )

        result_layout.addWidget(
            self.lbl_result
        )

        result_layout.addWidget(
            self.lbl_confidence
        )

        result_group.setLayout(
            result_layout
        )

        right_layout.addWidget(
            result_group
        )

        # ====================================
        # MACHINE STATUS
        # ====================================

        status_group = QGroupBox(
            "Machine Status"
        )

        status_layout = QGridLayout()

        self.lbl_machine_state = QLabel(
            "IDLE"
        )

        self.lbl_camera_status = QLabel(
            "DISCONNECTED"
        )

        self.lbl_serial_status = QLabel(
            "DISCONNECTED"
        )

        status_layout.addWidget(
            QLabel("Machine State"),
            0,
            0
        )

        status_layout.addWidget(
            self.lbl_machine_state,
            0,
            1
        )

        status_layout.addWidget(
            QLabel("Camera"),
            1,
            0
        )

        status_layout.addWidget(
            self.lbl_camera_status,
            1,
            1
        )

        status_layout.addWidget(
            QLabel("Arduino"),
            2,
            0
        )

        status_layout.addWidget(
            self.lbl_serial_status,
            2,
            1
        )

        status_group.setLayout(
            status_layout
        )

        right_layout.addWidget(
            status_group
        )

        # ====================================
        # COUNTERS
        # ====================================

        counter_group = QGroupBox(
            "Production Statistics"
        )

        counter_layout = QGridLayout()

        self.lbl_total = QLabel("0")
        self.lbl_pass = QLabel("0")
        self.lbl_fail = QLabel("0")
        self.lbl_yield = QLabel("0%")
        self.lbl_cycle = QLabel("0.000")
        self.lbl_avg_cycle = QLabel("0.000")
        self.lbl_uph = QLabel("0")
        self.lbl_runtime = QLabel("0")

        labels = [

            ("Total Processed", self.lbl_total),
            ("Pass Count", self.lbl_pass),
            ("Fail Count", self.lbl_fail),
            ("Yield", self.lbl_yield),
            ("Last Cycle", self.lbl_cycle),
            ("Average Cycle", self.lbl_avg_cycle),
            ("UPH", self.lbl_uph),
            ("Runtime (sec)", self.lbl_runtime)
        ]

        row = 0

        for text, label in labels:

            counter_layout.addWidget(
                QLabel(text),
                row,
                0
            )

            counter_layout.addWidget(
                label,
                row,
                1
            )

            row += 1

        counter_group.setLayout(
            counter_layout
        )

        right_layout.addWidget(
            counter_group
        )

        # ====================================
        # LOG OUTPUT
        # ====================================

        log_group = QGroupBox(
            "Machine Log"
        )

        log_layout = QVBoxLayout()

        self.output_box = QTextEdit()

        self.output_box.setReadOnly(
            True
        )

        log_layout.addWidget(
            self.output_box
        )

        log_group.setLayout(
            log_layout
        )

        right_layout.addWidget(
            log_group
        )

        root_layout.addLayout(
            right_layout,
            stretch=1
        )

    # -----------------------------------------
    # Camera Frame Update
    # -----------------------------------------
    def update_frame(
            self,
            image
    ):
        pixmap = QPixmap.fromImage(
            image
        )

        pixmap = pixmap.scaled(
            self.video_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        self.video_label.set_frame_pixmap(
            pixmap,
            image.width(),
            image.height()
        )

        self.video_label.setAlignment(Qt.AlignCenter)

    # -----------------------------------------
    # Add Log
    # -----------------------------------------
    def add_log(
            self,
            text
    ):

        self.output_box.append(
            text
        )

    # -----------------------------------------
    # Result Update
    # -----------------------------------------
    def update_result(
            self,
            result
    ):

        status = result.get(
            "result",
            "UNKNOWN"
        )

        confidence = result.get(
            "confidence",
            0
        )
        class_name = result.get("class_name")

        self.lbl_result.setText(
            status
        )

        self.lbl_confidence.setText(
            f"{class_name or 'No egg detected'} | "
            f"Confidence: {confidence:.2f}%"
        )

        if status == "PASS":

            self.lbl_result.setStyleSheet(
                """
                background-color:green;
                color:white;
                font-size:36px;
                font-weight:bold;
                """
            )

        elif status == "FAIL":

            self.lbl_result.setStyleSheet(
                """
                background-color:red;
                color:white;
                font-size:36px;
                font-weight:bold;
                """
            )

        elif status == "NO_PART":

            self.lbl_result.setStyleSheet(
                """
                background-color:orange;
                color:black;
                font-size:36px;
                font-weight:bold;
                """
            )

    # -----------------------------------------
    # Statistics Update
    # -----------------------------------------
    def update_statistics(
            self,
            stats
    ):

        self.lbl_total.setText(
            str(
                stats.get(
                    "total_parts",
                    0
                )
            )
        )

        self.lbl_pass.setText(
            str(
                stats.get(
                    "pass_count",
                    0
                )
            )
        )

        self.lbl_fail.setText(
            str(
                stats.get(
                    "fail_count",
                    0
                )
            )
        )

        self.lbl_yield.setText(
            f"{stats.get('yield_percent',0)}%"
        )

        self.lbl_cycle.setText(
            str(
                stats.get(
                    "last_cycle",
                    0
                )
            )
        )

        self.lbl_avg_cycle.setText(
            str(
                stats.get(
                    "average_cycle",
                    0
                )
            )
        )

        self.lbl_uph.setText(
            str(
                stats.get(
                    "uph",
                    0
                )
            )
        )

        self.lbl_runtime.setText(
            str(
                stats.get(
                    "runtime",
                    0
                )
            )
        )

    # -----------------------------------------
    # Machine State
    # -----------------------------------------
    def update_state(
            self,
            state
    ):

        self.lbl_machine_state.setText(
            state
        )

        styles = {

            "OFFLINE":
            """
            background-color:black;
            color:white;
            font-weight:bold;
            """,

            "CAMERA_READY":
            """
            background-color:blue;
            color:white;
            font-weight:bold;
            """,

            "IDLE":
            """
            background-color:gray;
            color:white;
            font-weight:bold;
            """,

            "READY":
            """
            background-color:green;
            color:white;
            font-weight:bold;
            """,

            "WAIT_PART":
            """
            background-color:cyan;
            color:black;
            font-weight:bold;
            """,

            "INSPECTING":
            """
            background-color:orange;
            color:black;
            font-weight:bold;
            """,

            "PASS":
            """
            background-color:limegreen;
            color:white;
            font-weight:bold;
            """,

            "FAIL":
            """
            background-color:red;
            color:white;
            font-weight:bold;
            """,

            "NO_PART":
            """
            background-color:yellow;
            color:black;
            font-weight:bold;
            """,

            "ALARM":
            """
            background-color:darkred;
            color:white;
            font-weight:bold;
            """
        }

        self.lbl_machine_state.setStyleSheet(
            styles.get(
                state,
                ""
            )
        )

        self.lbl_machine_state.setText(
            state
        )

    # -----------------------------------------
    # Camera Status
    # -----------------------------------------
    def set_camera_status(
            self,
            connected
    ):

        if connected:

            self.lbl_camera_status.setText(
                "CONNECTED"
            )

            self.lbl_camera_status.setStyleSheet(
                "color:green;"
            )

        else:

            self.lbl_camera_status.setText(
                "DISCONNECTED"
            )

            self.lbl_camera_status.setStyleSheet(
                "color:red;"
            )

    # -----------------------------------------
    # Serial Status
    # -----------------------------------------
    def set_serial_status(
            self,
            connected
    ):

        if connected:

            self.lbl_serial_status.setText(
                "CONNECTED"
            )

            self.lbl_serial_status.setStyleSheet(
                "color:green;"
            )

        else:

            self.lbl_serial_status.setText(
                "DISCONNECTED"
            )

            self.lbl_serial_status.setStyleSheet(
                "color:red;"
            )