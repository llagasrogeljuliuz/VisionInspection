# ui/parameter_page.py

import serial.tools.list_ports
import cv2
from PySide6.QtCore import (
    Qt,
    Signal,
    QTimer
)

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QTabWidget,
    QPushButton,
    QComboBox,
    QSlider,
    QCheckBox,
    QLabel,
    QLineEdit,
    QSpinBox,
    QTextEdit,
    QGroupBox,
    QGridLayout,
    QMessageBox
)

from PySide6.QtCore import Qt

from settings_manager import settings_manager


class ParameterPage(QWidget):
    
    camera_settings_changed = Signal()
    inspection_settings_changed = Signal(int)
    motor_settings_changed = Signal()

    def __init__(self):

        super().__init__()

        self.settings = settings_manager.load()

        self.serial_manager = None

        self.camera_update_timer = QTimer(self)

        self.camera_update_timer.setSingleShot(True)

        self.camera_update_timer.setInterval(150)

        self.camera_update_timer.timeout.connect(
            self.save_camera_settings
        )

        self.motor_update_timer = QTimer(self)
        self.motor_update_timer.setSingleShot(True)
        self.motor_update_timer.setInterval(250)
        self.motor_update_timer.timeout.connect(
            self.motor_settings_changed.emit
        )

        self.setup_ui()

        self.load_settings()

        self.enable_autosave()

    # --------------------------------------------------
    # UI
    # --------------------------------------------------
    def setup_ui(self):

        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()

        self.tabs.addTab(
            self.create_camera_tab(),
            "Camera"
        )

        self.tabs.addTab(
            self.create_serial_tab(),
            "Serial"
        )

        self.tabs.addTab(
            self.create_motor_tab(),
            "Motors"
        )

        self.tabs.addTab(
            self.create_inspection_tab(),
            "Inspection"
        )

        layout.addWidget(self.tabs)

    # --------------------------------------------------
    # CAMERA TAB
    # --------------------------------------------------
    def create_camera_tab(self):

        widget = QWidget()

        form = QFormLayout(widget)

        self.cmb_camera_port = QComboBox()

        self.cmb_camera_port.clear()

        for i in range(10):
            cap = cv2.VideoCapture(
                i,
                cv2.CAP_DSHOW
            )
            if cap.isOpened():
                self.cmb_camera_port.addItem(
                    f"Camera {i}",
                    i
            )
            cap.release()

        self.sl_brightness = self._slider()
        self.sl_contrast = self._slider()
        self.sl_exposure = self._slider(-20, 20)
        self.chk_auto_exposure = QCheckBox("Automatic Exposure")
        self.sl_gain = self._slider()
        self.sl_saturation = self._slider()
        self.sl_sharpness = self._slider()
        self.sl_gamma = self._slider()
        self.sl_focus = self._slider(0, 255)
        self.sl_zoom = self._slider(0, 500)

        self.cmb_resolution = QComboBox()

        self.cmb_resolution.addItems([

            "640x480",
            "1280x720",
            "1920x1080",
            "3840x2160"
        ])

        self.sp_fps = QSpinBox()
        self.sp_fps.setRange(1, 120)

        self.btn_apply_camera = QPushButton(
            "Apply Camera Settings"
        )

        form.addRow(
            "Camera Port",
            self.cmb_camera_port
        )

        form.addRow(
            "Brightness",
            self.sl_brightness
        )

        form.addRow(
            "Contrast",
            self.sl_contrast
        )

        form.addRow(
            "Exposure",
            self.sl_exposure
        )

        form.addRow(
            "",
            self.chk_auto_exposure
        )

        form.addRow(
            "Gain",
            self.sl_gain
        )

        form.addRow(
            "Saturation",
            self.sl_saturation
        )

        form.addRow(
            "Sharpness",
            self.sl_sharpness
        )

        form.addRow(
            "Gamma",
            self.sl_gamma
        )

        form.addRow(
            "Focus",
            self.sl_focus
        )

        form.addRow(
            "Zoom",
            self.sl_zoom
        )

        form.addRow(
            "Resolution",
            self.cmb_resolution
        )

        form.addRow(
            "FPS",
            self.sp_fps
        )

        form.addRow(
            self.btn_apply_camera
        )

        return widget

    # --------------------------------------------------
    # SERIAL TAB
    # --------------------------------------------------
    def create_serial_tab(self):

        widget = QWidget()

        layout = QVBoxLayout(widget)

        form = QFormLayout()

        self.cmb_com_ports = QComboBox()

        self.refresh_ports()

        self.cmb_baudrate = QComboBox()

        self.cmb_baudrate.addItems([

            "9600",
            "19200",
            "38400",
            "57600",
            "115200",
            "230400"
        ])

        self.btn_refresh_ports = QPushButton(
            "Refresh Ports"
        )

        self.btn_serial_connect = QPushButton(
            "Connect"
        )

        self.btn_serial_disconnect = QPushButton(
            "Disconnect"
        )

        form.addRow(
            "COM Port",
            self.cmb_com_ports
        )

        form.addRow(
            "Baud Rate",
            self.cmb_baudrate
        )

        layout.addLayout(form)

        layout.addWidget(
            self.btn_refresh_ports
        )

        layout.addWidget(
            self.btn_serial_connect
        )

        layout.addWidget(
            self.btn_serial_disconnect
        )

        layout.addWidget(
            QLabel("Debug Command")
        )

        self.txt_command = QLineEdit()

        self.btn_send_command = QPushButton(
            "Send"
        )

        self.serial_monitor = QTextEdit()

        self.serial_monitor.setReadOnly(
            True
        )

        serial_monitor_header = QHBoxLayout()
        serial_monitor_header.addWidget(
            QLabel("Serial Monitor")
        )
        serial_monitor_header.addStretch()
        self.btn_clear_serial_monitor = QPushButton("Clear")
        serial_monitor_header.addWidget(
            self.btn_clear_serial_monitor
        )

        layout.addWidget(
            self.txt_command
        )

        layout.addWidget(
            self.btn_send_command
        )

        layout.addLayout(serial_monitor_header)

        layout.addWidget(
            self.serial_monitor
        )

        self.btn_clear_serial_monitor.clicked.connect(
            self.serial_monitor.clear
        )

        self.btn_refresh_ports.clicked.connect(
            self.refresh_ports
        )

        return widget

    def append_serial_monitor(self, text):

        self.serial_monitor.append(text)
        scrollbar = self.serial_monitor.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    # --------------------------------------------------
    # MOTOR TAB
    # --------------------------------------------------
    def create_motor_tab(self):

        widget = QWidget()

        layout = QVBoxLayout(widget)

        self.servo_controls = {}

        for servo in range(1, 5):

            group = QGroupBox(
                f"Servo {servo}"
            )

            grid = QGridLayout()

            pos1 = QSpinBox()
            pos1.setRange(0, 180)

            pos2 = QSpinBox()
            pos2.setRange(0, 180)

            btn1 = QPushButton(
                "Test Position 1"
            )

            btn2 = QPushButton(
                "Test Position 2"
            )

            grid.addWidget(
                QLabel("Position 1"),
                0,
                0
            )

            grid.addWidget(
                pos1,
                0,
                1
            )

            grid.addWidget(
                btn1,
                0,
                2
            )

            grid.addWidget(
                QLabel("Position 2"),
                1,
                0
            )

            grid.addWidget(
                pos2,
                1,
                1
            )

            grid.addWidget(
                btn2,
                1,
                2
            )

            group.setLayout(grid)

            layout.addWidget(group)

            self.servo_controls[
                f"servo{servo}"
            ] = {

                "pos1": pos1,
                "pos2": pos2,
                "btn1": btn1,
                "btn2": btn2
            }

        # ---------------------------------

        stepper_group = QGroupBox(
            "Stepper Motor"
        )

        stepper_layout = QGridLayout()

        self.btn_home = QPushButton(
            "HOME"
        )

        self.sp_stepper_home = QSpinBox()
        self.sp_stepper_home.setRange(-100000, 100000)

        stepper_layout.addWidget(
            QLabel("Home Position"),
            1,
            0
        )
        stepper_layout.addWidget(
            self.sp_stepper_home,
            1,
            1
        )

        stepper_layout.addWidget(
            self.btn_home,
            1,
            2
        )

        self.stepper_positions = []
        self.stepper_test_buttons = []

        for i in range(6):

            spin = QSpinBox()

            spin.setRange(
                -100000,
                100000
            )

            test_button = QPushButton("Move")

            self.stepper_positions.append(
                spin
            )
            self.stepper_test_buttons.append(
                test_button
            )

            stepper_layout.addWidget(
                QLabel(
                    f"Position {i+1}"
                ),
                i + 2,
                0
            )

            stepper_layout.addWidget(
                spin,
                i + 2,
                1
            )

            stepper_layout.addWidget(
                test_button,
                i + 2,
                2
            )

        stepper_group.setLayout(
            stepper_layout
        )

        layout.addWidget(
            stepper_group
        )

        return widget

    def create_inspection_tab(self):

        widget = QWidget()
        form = QFormLayout(widget)

        self.sp_min_confidence = QSpinBox()
        self.sp_min_confidence.setRange(0, 100)
        self.sp_min_confidence.setSuffix("%")

        form.addRow("Minimum Match Confidence", self.sp_min_confidence)

        return widget

    # --------------------------------------------------
    # Helper Slider
    # --------------------------------------------------
    def _slider(
            self,
            minimum=0,
            maximum=100
    ):

        slider = QSlider(
            Qt.Horizontal
        )

        slider.setRange(
            minimum,
            maximum
        )

        return slider

    # --------------------------------------------------
    # Refresh COM Ports
    # --------------------------------------------------
    def refresh_ports(self):

        selected_port = self.cmb_com_ports.currentText()

        self.cmb_com_ports.clear()

        ports = (
            serial.tools.list_ports
            .comports()
        )

        for port in ports:

            self.cmb_com_ports.addItem(
                port.device
            )

        if selected_port and self.cmb_com_ports.findText(selected_port) < 0:
            self.cmb_com_ports.addItem(selected_port)
        if selected_port:
            self.cmb_com_ports.setCurrentText(selected_port)

    # --------------------------------------------------
    # Load Settings
    # --------------------------------------------------
    def load_settings(self):

        self.sp_min_confidence.setValue(
            self.settings.get("min_confidence", 60)
        )

        camera = self.settings["camera"]

        port_index = self.cmb_camera_port.findData(
            camera.get("port", 0)
        )

        if port_index >= 0:

            self.cmb_camera_port.setCurrentIndex(
                port_index
            )

        resolution = (
            f'{camera.get("width", 1280)}'
            f'x{camera.get("height", 720)}'
        )

        resolution_index = self.cmb_resolution.findText(resolution)

        if resolution_index >= 0:

            self.cmb_resolution.setCurrentIndex(
                resolution_index
            )

        self.sl_brightness.setValue(
            camera["brightness"]
        )

        self.sl_contrast.setValue(
            camera["contrast"]
        )

        self.sl_exposure.setValue(
            camera["exposure"]
        )

        self.chk_auto_exposure.setChecked(
            camera.get("auto_exposure", True)
        )

        self.sl_gain.setValue(
            camera["gain"]
        )

        self.sl_saturation.setValue(
            camera["saturation"]
        )

        self.sl_sharpness.setValue(
            camera["sharpness"]
        )

        self.sl_gamma.setValue(
            camera["gamma"]
        )

        self.sl_focus.setValue(
            camera["focus"]
        )

        self.sl_zoom.setValue(
            camera["zoom"]
        )

        self.sp_fps.setValue(
            camera["fps"]
        )

        serial_settings = self.settings.get("serial", {})

        saved_port = serial_settings.get("port", "")
        if saved_port and self.cmb_com_ports.findText(saved_port) < 0:
            self.cmb_com_ports.addItem(saved_port)
        self.cmb_com_ports.setCurrentText(saved_port)

        self.cmb_baudrate.setCurrentText(
            str(serial_settings.get("baudrate", 9600))
        )

        # Servo settings

        for servo in range(1, 5):

            key = f"servo{servo}"

            self.servo_controls[key][
                "pos1"
            ].setValue(
                self.settings[key][
                    "position1"
                ]
            )

            self.servo_controls[key][
                "pos2"
            ].setValue(
                self.settings[key][
                    "position2"
                ]
            )

        stepper = self.settings.get("stepper", {})
        self.sp_stepper_home.setValue(stepper.get("home", 0))

        for i in range(6):

            self.stepper_positions[
                i
            ].setValue(
                stepper.get(f"position{i+1}", i * 1000)
            )

    # --------------------------------------------------
    # Save Settings
    # --------------------------------------------------
    def save_settings(self):

        self.settings = settings_manager.load()

        resolution_text = self.cmb_resolution.currentText()

        try:

            resolution_width, resolution_height = (
                resolution_text.split("x")
            )

            resolution_width = int(resolution_width)

            resolution_height = int(resolution_height)

        except Exception:

            resolution_width = 1280

            resolution_height = 720

        self.settings["camera"] = {

            "port":
                self.cmb_camera_port.currentData(),

            "width":
                resolution_width,

            "height":
                resolution_height,

            "brightness":
                self.sl_brightness.value(),

            "contrast":
                self.sl_contrast.value(),

            "exposure":
                self.sl_exposure.value(),

            "auto_exposure":
                self.chk_auto_exposure.isChecked(),

            "gain":
                self.sl_gain.value(),

            "saturation":
                self.sl_saturation.value(),

            "sharpness":
                self.sl_sharpness.value(),

            "gamma":
                self.sl_gamma.value(),

            "focus":
                self.sl_focus.value(),

            "zoom":
                self.sl_zoom.value(),

            "fps":
                self.sp_fps.value()
        }

        self.settings["serial"] = {

            "port":
                self.cmb_com_ports.currentText(),

            "baudrate":
                int(
                    self.cmb_baudrate
                    .currentText()
                )
        }

        for servo in range(1, 5):

            key = f"servo{servo}"

            self.settings[key] = {

                "position1":
                    self.servo_controls[key]
                    ["pos1"].value(),

                "position2":
                    self.servo_controls[key]
                    ["pos2"].value()
            }

        self.settings["stepper"] = {

            "home": self.sp_stepper_home.value(),

            "position1":
                self.stepper_positions[0].value(),

            "position2":
                self.stepper_positions[1].value(),

            "position3":
                self.stepper_positions[2].value(),

            "position4":
                self.stepper_positions[3].value(),

            "position5":
                self.stepper_positions[4].value(),

            "position6":
                self.stepper_positions[5].value()
        }

        settings_manager.save(
            self.settings
        )

        print("Settings Saved")
        self.camera_settings_changed.emit()

    def save_serial_settings(self):
        self.settings = settings_manager.load()
        self.settings["serial"] = {
            "port": self.cmb_com_ports.currentText(),
            "baudrate": int(self.cmb_baudrate.currentText())
        }
        settings_manager.save(self.settings)

    def save_motor_settings(self):
        self.settings = settings_manager.load()

        for servo in range(1, 5):
            key = f"servo{servo}"
            self.settings[key] = {
                "position1": self.servo_controls[key]["pos1"].value(),
                "position2": self.servo_controls[key]["pos2"].value()
            }

        self.settings["stepper"] = {
            "home": self.sp_stepper_home.value(),
            **{
                f"position{index + 1}": spin.value()
                for index, spin in enumerate(self.stepper_positions)
            }
        }

        settings_manager.save(self.settings)
        self.motor_update_timer.start()

    def save_camera_settings(self):

        self.settings = settings_manager.load()

        resolution_text = self.cmb_resolution.currentText()

        try:

            resolution_width, resolution_height = (
                resolution_text.split("x")
            )

            resolution_width = int(resolution_width)

            resolution_height = int(resolution_height)

        except Exception:

            resolution_width = 1280

            resolution_height = 720

        camera = {

            "port": self.cmb_camera_port.currentData(),

            "width": resolution_width,

            "height": resolution_height,

            "brightness": self.sl_brightness.value(),

            "contrast": self.sl_contrast.value(),

            "exposure": self.sl_exposure.value(),

            "auto_exposure": self.chk_auto_exposure.isChecked(),

            "gain": self.sl_gain.value(),

            "saturation": self.sl_saturation.value(),

            "sharpness": self.sl_sharpness.value(),

            "gamma": self.sl_gamma.value(),

            "focus": self.sl_focus.value(),

            "zoom": self.sl_zoom.value(),

            "fps": self.sp_fps.value()
        }

        self.settings["camera"] = camera

        settings_manager.save(self.settings)

        self.camera_settings_changed.emit()

    def schedule_camera_update(self):

        self.camera_update_timer.start()

    # --------------------------------------------------
    # Bind Autosave
    # --------------------------------------------------
    def enable_autosave(self):

        self.sp_min_confidence.valueChanged.connect(
            self.save_min_confidence
        )

        widgets = [

            self.cmb_baudrate

        ]

        for widget in widgets:

            widget.currentIndexChanged.connect(
                self.save_serial_settings
            )

        self.cmb_com_ports.currentIndexChanged.connect(
            self.save_serial_settings
        )

        self.sp_stepper_home.valueChanged.connect(
            self.save_motor_settings
        )

        for controls in self.servo_controls.values():
            controls["pos1"].valueChanged.connect(self.save_motor_settings)
            controls["pos2"].valueChanged.connect(self.save_motor_settings)

        for spin in self.stepper_positions:
            spin.valueChanged.connect(self.save_motor_settings)

        self.cmb_camera_port.currentIndexChanged.connect(
            self.schedule_camera_update
        )

        self.cmb_resolution.currentIndexChanged.connect(
            self.schedule_camera_update
        )

        sliders = [

            self.sl_brightness,
            self.sl_contrast,
            self.sl_exposure,
            self.sl_gain,
            self.sl_saturation,
            self.sl_sharpness,
            self.sl_gamma,
            self.sl_focus,
            self.sl_zoom

        ]

        for slider in sliders:

            slider.valueChanged.connect(
                self.schedule_camera_update
            )

        self.sp_fps.valueChanged.connect(
            self.schedule_camera_update
        )

        self.chk_auto_exposure.toggled.connect(
            self.schedule_camera_update
        )

        self.sl_exposure.valueChanged.connect(
            self.disable_auto_exposure
        )

    def save_min_confidence(self, value):

        self.settings = settings_manager.load()
        self.settings["min_confidence"] = value
        settings_manager.save(self.settings)
        self.inspection_settings_changed.emit(value)

    def disable_auto_exposure(self):

        if self.chk_auto_exposure.isChecked():
            self.chk_auto_exposure.setChecked(False)