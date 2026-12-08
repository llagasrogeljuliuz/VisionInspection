# camera/camera_manager.py

import cv2
from threading import Lock

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from PySide6.QtGui import QImage

from settings_manager import (
    settings_manager
)

class CameraThread(QThread):

    frame_ready = Signal(QImage)

    status_changed = Signal(bool)

    frame_cv = Signal(object)

    def __init__(self):

        super().__init__()

        self.running = False

        self.camera_port = 0

        self.cap = None

        self.camera_settings = settings_manager.load()["camera"]

        self._settings_lock = Lock()

        self._pending_camera_settings = None

    def set_camera(self, port):

        self.camera_port = port

    def apply_camera_settings(
        self,
        settings
    ):
        camera_settings = settings.copy()

        with self._settings_lock:
            self.camera_settings = camera_settings
            self._pending_camera_settings = camera_settings

    def _apply_settings_to_capture(
        self,
        cap,
        settings
    ):
        print("Applying Camera Settings")
        print(settings)

        try:
            auto_exposure = settings.get("auto_exposure", True)
            auto_exposure_value = 0.75 if auto_exposure else 0.25
            auto_exposure_applied = cap.set(
                cv2.CAP_PROP_AUTO_EXPOSURE,
                auto_exposure_value
            )
            print(
                f"Auto Exposure: requested={'auto' if auto_exposure else 'manual'}, "
                f"accepted={auto_exposure_applied}, "
                f"readback={cap.get(cv2.CAP_PROP_AUTO_EXPOSURE)}"
            )

            properties = [
                ("Brightness", cv2.CAP_PROP_BRIGHTNESS, settings["brightness"]),
                ("Contrast", cv2.CAP_PROP_CONTRAST, settings["contrast"]),
                ("Gain", cv2.CAP_PROP_GAIN, settings["gain"]),
                ("Saturation", cv2.CAP_PROP_SATURATION, settings["saturation"]),
                ("Sharpness", cv2.CAP_PROP_SHARPNESS, settings["sharpness"]),
                ("Gamma", cv2.CAP_PROP_GAMMA, settings["gamma"]),
                ("Focus", cv2.CAP_PROP_FOCUS, settings["focus"]),
                ("Zoom", cv2.CAP_PROP_ZOOM, settings["zoom"]),
                ("Width", cv2.CAP_PROP_FRAME_WIDTH, settings.get("width", 1280)),
                ("Height", cv2.CAP_PROP_FRAME_HEIGHT, settings.get("height", 720)),
                ("FPS", cv2.CAP_PROP_FPS, settings.get("fps", 30)),
            ]

            if not auto_exposure:
                properties.append(
                    ("Exposure", cv2.CAP_PROP_EXPOSURE, settings["exposure"])
                )

            for name, property_id, value in properties:
                accepted = cap.set(property_id, value)
                actual = cap.get(property_id)
                print(
                    f"{name}: requested={value}, accepted={accepted}, "
                    f"readback={actual}"
                )

        except Exception as e:

            print(
                "Camera Settings Error:",
                e
            )


    def stop(self):

        self.running = False

        if self.isRunning():
            self.wait()

    def run(self):

        print("Camera Thread Started")

        self.running = True

        cap = cv2.VideoCapture(
            self.camera_port,
            cv2.CAP_DSHOW
        )

        self.cap = cap

        try:

            settings = settings_manager.load()["camera"]

            with self._settings_lock:
                if self._pending_camera_settings is not None:
                    settings = self._pending_camera_settings
                    self._pending_camera_settings = None

            self.camera_settings = settings.copy()

            self._apply_settings_to_capture(
                cap,
                settings
            )

            opened = cap.isOpened()

            print(
                "Camera Open:",
                opened
            )

            self.status_changed.emit(opened)

            if not opened:
                return

            while self.running:

                with self._settings_lock:
                    pending_settings = self._pending_camera_settings
                    self._pending_camera_settings = None

                if pending_settings is not None:
                    self._apply_settings_to_capture(
                        cap,
                        pending_settings
                    )

                ret, frame = cap.read()

                if not ret or frame is None:
                    continue

                rgb = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                h, w, ch = rgb.shape

                image = QImage(
                    rgb.data,
                    w,
                    h,
                    ch * w,
                    QImage.Format_RGB888
                ).copy()

                self.frame_ready.emit(image)

                self.frame_cv.emit(frame.copy())

        finally:
            self.running = False
            cap.release()

            if self.cap is cap:
                self.cap = None