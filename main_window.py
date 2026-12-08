# main_window.py

import cv2
from PySide6.QtCore import QTimer

from PySide6.QtWidgets import (
    QMainWindow,
    QTabWidget,
    QMessageBox
)

from camera.camera_manager import (
    CameraThread
)

from communication.serial_manager import (
    SerialManager
)

from vision.inspection_engine import (
    InspectionEngine
)

from vision.master_image_manager import (
    master_image_manager
)

from ui.main_page import (
    MainPage
)

from ui.parameter_page import (
    ParameterPage
)

from ui.master_image_page import (
    MasterImagePage
)

from ui.test_image_page import (
    TestImagePage
)

from ui.training_page import (
    TrainingPage
)

from settings_manager import (
    settings_manager
)


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Rotary Index Visual Inspection System"
        )

        self.resize(
            1800,
            1000
        )

        self.current_frame = None

        self.settings = settings_manager.load()

        self.initialize_managers()

        self.create_ui()

        self.connect_signals()

        self.load_initial_settings()

        self.start_camera()

    # ------------------------------------------------
    # Start Camera
    # ------------------------------------------------
    def start_camera(self):

        if self.camera.isRunning():
            return

        self.camera.start()

        self.main_page.add_log(
            "Camera Started"
        )

    def apply_camera_settings(self):

        settings = settings_manager.load()

        self.camera.apply_camera_settings(
            settings["camera"]
        )

        self.main_page.add_log(
            "Camera Settings Applied"
        )

        print("Camera Settings Applied")

    def change_camera_port(self):
        self.parameter_page.save_camera_settings()

        new_port = (
            self.parameter_page
            .cmb_camera_port
            .currentData()
        )

        self.main_page.add_log(
            f"Changing Camera Port to {new_port}"
        )

        if new_port != self.camera.camera_port:
            self.camera.stop()
            self.camera.set_camera(new_port)

        if not self.camera.isRunning():
            self.camera.start()
    # ------------------------------------------------
    # Managers
    # ------------------------------------------------
    def initialize_managers(self):

        self.camera = CameraThread()

        self.serial = SerialManager()

        self.inspection_engine = (
            InspectionEngine()
        )

        self.inspection_engine.set_serial_manager(
            self.serial
        )

    # ------------------------------------------------
    # UI
    # ------------------------------------------------
    def create_ui(self):

        self.tabs = QTabWidget()

        self.main_page = MainPage()

        self.parameter_page = ParameterPage()

        self.parameter_page.camera_settings_changed.connect(
            self.apply_camera_settings
        )
        self.parameter_page.btn_apply_camera.clicked.connect(
            self.change_camera_port
        )
        
        self.master_page = MasterImagePage()

        self.test_image_page = TestImagePage()

        self.training_page = TrainingPage()

        self.master_page.cmb_recipe.currentTextChanged.connect(
            self.inspection_engine.set_recipe
        )
        self.master_page.cmb_recipe.currentTextChanged.connect(
            self.training_page.set_recipe
        )
        self.training_page.model_trained.connect(
            self.set_trained_recipe_model
        )

        self.parameter_page.inspection_settings_changed.connect(
            self.inspection_engine.set_min_confidence
        )

        self.tabs.addTab(
            self.main_page,
            "Main"
        )

        self.tabs.addTab(
            self.parameter_page,
            "Parameters"
        )

        self.tabs.addTab(
            self.master_page,
            "Master Images"
        )

        self.tabs.addTab(
            self.test_image_page,
            "Test Image"
        )

        self.tabs.addTab(
            self.training_page,
            "Model Training"
        )

        self.setCentralWidget(
            self.tabs
        )

    def set_trained_recipe_model(self, recipe_name, model_path):

        self.master_page.set_recipe_model_path(model_path, recipe_name)
        self.main_page.add_log(
            f"Recipe {recipe_name} now uses trained model {model_path}"
        )

    # ------------------------------------------------
    # Signal Wiring
    # ------------------------------------------------
    def camera_status_changed(
        self,
        connected
    ):
        
        self.main_page.set_camera_status(
            connected
        )

        if connected:

            self.inspection_engine.set_state(
                self.inspection_engine.CAMERA_READY
            )

        else:

            self.inspection_engine.set_state(
                self.inspection_engine.OFFLINE
            )

    def connect_signals(self):

        # ====================================
        # Camera
        # ====================================

        self.camera.frame_ready.connect(
            self.main_page.update_frame
        )

        self.camera.status_changed.connect(
            self.camera_status_changed
        )

        self.camera.frame_cv.connect(
            self.update_cv_frame
        )

        # ====================================
        # Main Buttons
        # ====================================

        self.main_page.btn_start.clicked.connect(
            self.start_machine
        )

        self.main_page.btn_stop.clicked.connect(
            self.stop_machine
        )

        self.main_page.btn_trigger.clicked.connect(
            self.manual_inspection
        )

        self.main_page.btn_reset_stats.clicked.connect(
            self.inspection_engine
            .reset_statistics
        )

        # ====================================
        # Inspection Engine
        # ====================================

        self.inspection_engine.log_message.connect(
            self.main_page.add_log
        )

        self.inspection_engine.inspection_complete.connect(
            self.main_page.update_result
        )

        self.inspection_engine.state_changed.connect(
            self.main_page.update_state
        )

        self.inspection_engine.statistics_changed.connect(
            self.main_page.update_statistics
        )

        # ====================================
        # Serial
        # ====================================

        self.serial.connected.connect(
            self.main_page.set_serial_status
        )

        self.serial.connected.connect(
            self.handle_serial_connection
        )

        self.serial.received.connect(
            self.parameter_page.append_serial_monitor
        )

        self.serial.received.connect(
            self.inspection_engine
            .process_serial_message
        )

        # ====================================
        # Serial Buttons
        # ====================================

        self.parameter_page.btn_serial_connect.clicked.connect(
            self.connect_serial
        )

        self.parameter_page.btn_serial_disconnect.clicked.connect(
            self.disconnect_serial
        )

        self.parameter_page.btn_send_command.clicked.connect(
            self.send_debug_command
        )

        self.parameter_page.motor_settings_changed.connect(
            self.sync_motor_settings
        )

        self.parameter_page.btn_home.clicked.connect(
            self.home_stepper
        )

        for servo_id, controls in enumerate(
                self.parameter_page.servo_controls.values(),
                start=1
        ):
            controls["btn1"].clicked.connect(
                lambda checked=False, servo=servo_id:
                    self.test_servo_position(servo, 1)
            )
            controls["btn2"].clicked.connect(
                lambda checked=False, servo=servo_id:
                    self.test_servo_position(servo, 2)
            )

        for position, button in enumerate(
                self.parameter_page.stepper_test_buttons,
                start=1
        ):
            button.clicked.connect(
                lambda checked=False, slot=position:
                    self.move_stepper_to_position(slot)
            )

        # ====================================
        # Master Images
        # ====================================

        self.master_page.btn_capture_pass.clicked.connect(
            self.capture_pass_image
        )

        self.master_page.btn_capture_fail.clicked.connect(
            self.capture_fail_image
        )

        # ====================================
        # ROI
        # ====================================

        self.main_page.video_label.roi_changed.connect(
            self.update_roi
        )

        self.test_image_page.test_requested.connect(
            self.test_uploaded_image
        )

    # ------------------------------------------------
    # Initial Settings
    # ------------------------------------------------
    def load_initial_settings(self):

        camera_settings = self.settings[
            "camera"
        ]

        self.camera.set_camera(
            camera_settings["port"]
        )

        self.inspection_engine.set_roi(
            self.settings["roi"]
        )

        self.inspection_engine.set_min_confidence(
            self.settings.get("min_confidence", 60)
        )

        self.inspection_engine.set_recipe(
            self.master_page.current_recipe
        )

    # ------------------------------------------------
    # Start
    # ------------------------------------------------
    def start_machine(self):

        self.inspection_engine.start()

        self.main_page.add_log(
            "Inspection Enabled"
        )

    # ------------------------------------------------
    # Stop
    # ------------------------------------------------
    def stop_machine(self):

        self.inspection_engine.stop()

        self.main_page.add_log(
            "Inspection Disabled"
        )

    # ------------------------------------------------
    # Manual Inspection
    # ------------------------------------------------
    def manual_inspection(self):

        if self.current_frame is None:

            QMessageBox.warning(

                self,

                "Inspection",

                "No Camera Frame Available"
            )

            return

        self.inspection_engine.trigger_inspection(
            self.current_frame
        )

    def test_uploaded_image(self, image):

        result = self.inspection_engine.test_frame(image)
        self.test_image_page.show_test_result(result)

    # ------------------------------------------------
    # Camera Frame
    # ------------------------------------------------
    def update_cv_frame(self, frame):
        self.current_frame = frame
        
    # ------------------------------------------------
    # ROI Update
    # ------------------------------------------------
    def update_roi(
            self,
            roi
    ):

        self.inspection_engine.set_roi(
            roi
        )

        self.main_page.add_log(
            f"ROI Changed {roi}"
        )

    # ------------------------------------------------
    # Connect Serial
    # ------------------------------------------------
    def handle_serial_connection(self, connected):
        if connected:
            QTimer.singleShot(2000, self.sync_motor_settings)

    def sync_motor_settings(self):
        if not self.serial.serial_port or not self.serial.serial_port.is_open:
            return

        settings = settings_manager.load()
        stepper = settings.get("stepper", {})
        stepper_values = [stepper.get("home", 0)]
        stepper_values.extend(
            stepper.get(f"position{index}", index * 1000)
            for index in range(1, 7)
        )
        self.serial.send(
            "CFG,STEPPER," + ",".join(str(value) for value in stepper_values)
        )

        for servo_id in range(1, 5):
            servo = settings.get(f"servo{servo_id}", {})
            position1 = servo.get("position1", 90)
            position2 = servo.get("position2", 180)
            self.serial.send(
                f"CFG,SERVO,{servo_id},{position1},{position2}"
            )

        self.serial.send("PING")

    def send_motor_command(self, command):
        if not self.serial.serial_port or not self.serial.serial_port.is_open:
            self.parameter_page.append_serial_monitor(
                "Arduino is not connected; command not sent."
            )
            return

        self.sync_motor_settings()
        self.serial.send(command)

    def home_stepper(self):
        self.parameter_page.save_motor_settings()
        self.send_motor_command("HOME")

    def move_stepper_to_position(self, position):
        self.parameter_page.save_motor_settings()
        self.send_motor_command(f"MOVE,{position}")

    def test_servo_position(self, servo_id, position):
        self.parameter_page.save_motor_settings()
        self.send_motor_command(f"TEST,SERVO,{servo_id},{position}")

    def connect_serial(self):

        self.parameter_page.save_serial_settings()

        port = (
            self.parameter_page
            .cmb_com_ports
            .currentText()
        )

        baud = int(
            self.parameter_page
            .cmb_baudrate
            .currentText()
        )

        success = self.serial.connect_port(
            port,
            baud
        )

        if success:

            self.main_page.add_log(
                f"Connected "
                f"{port}"
            )

        else:

            QMessageBox.warning(

                self,

                "COM",

                "Unable to Connect"
            )

    # ------------------------------------------------
    # Disconnect Serial
    # ------------------------------------------------
    def disconnect_serial(self):

        self.serial.disconnect()

        self.main_page.add_log(
            "Serial Disconnected"
        )

    # ------------------------------------------------
    # Send Debug Command
    # ------------------------------------------------
    def send_debug_command(self):

        text = (
            self.parameter_page
            .txt_command
            .text()
            .strip()
        )

        if not text:

            return

        self.serial.send(
            text
        )

        self.parameter_page.append_serial_monitor(
            f"TX -> {text}"
        )

    # ------------------------------------------------
    # Capture PASS
    # ------------------------------------------------
    def capture_pass_image(self):

        if self.current_frame is None:

            return

        recipe = (
            self.master_page
            .current_recipe
        )

        try:

            master_image_manager.save_pass_image(
                recipe,
                self.current_frame
            )

            self.master_page.refresh_images()

            self.main_page.add_log(
                "PASS Master Saved"
            )

        except Exception as e:

            QMessageBox.warning(

                self,

                "PASS",

                str(e)
            )

    # ------------------------------------------------
    # Capture FAIL
    # ------------------------------------------------
    def capture_fail_image(self):

        if self.current_frame is None:

            return

        recipe = (
            self.master_page
            .current_recipe
        )

        try:

            master_image_manager.save_fail_image(
                recipe,
                self.current_frame
            )

            self.master_page.refresh_images()

            self.main_page.add_log(
                "FAIL Master Saved"
            )

        except Exception as e:

            QMessageBox.warning(

                self,

                "FAIL",

                str(e)
            )

    # ------------------------------------------------
    # Close Event
    # ------------------------------------------------
    def closeEvent(
            self,
            event
    ):

        try:

            self.camera.stop()

        except:
            pass

        try:

            self.serial.disconnect()

        except:
            pass

        self.inspection_engine.stop()

        self.inspection_engine.shutdown()

        event.accept()