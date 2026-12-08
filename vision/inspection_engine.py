# vision/inspection_engine.py

import time
import cv2

from PySide6.QtCore import QObject, QThread, Signal, Slot

from logger import Logger

from statistics_manager import (
    StatisticsManager
)

from vision.image_archive_manager import (
    image_archive_manager
)

from vision.yolo_detector import (
    yolo_detector
)


class InspectionWorker(QObject):

    completed = Signal(dict, float, object)
    failed = Signal(str)

    def __init__(self):

        super().__init__()

    @Slot(object, str, object, int)
    def inspect(self, frame, recipe_name, roi, min_confidence):

        started = time.perf_counter()

        try:

            result = yolo_detector.full_inspection(
                recipe_name,
                frame,
                roi,
                min_confidence
            )

            cycle_time = time.perf_counter() - started

            self.completed.emit(
                result,
                cycle_time,
                frame
            )

        except Exception as error:

            self.failed.emit(
                str(error)
            )


class InspectionEngine(QObject):

    inspection_complete = Signal(dict)

    log_message = Signal(str)

    inspection_requested = Signal(object, str, object, int)

    state_changed = Signal(str)

    statistics_changed = Signal(dict)

    OFFLINE = "OFFLINE"
    CAMERA_READY = "CAMERA_READY"
    IDLE = "IDLE"
    READY = "READY"
    WAIT_PART = "WAIT_PART"
    INSPECTING = "INSPECTING"
    PASS = "PASS"
    FAIL = "FAIL"
    NO_PART = "NO_PART"
    ALARM = "ALARM"

    def __init__(self):

        super().__init__()

        self.running = False

        self.recipe_name = "Default"

        self.min_confidence = 60

        self.roi = {

            "x": 0,
            "y": 0,
            "width": 300,
            "height": 300
        }

        self.stats = StatisticsManager()

        self.serial_manager = None

        self.current_state = self.OFFLINE

        self.last_cycle_time = 0

        self.total_runtime_start = None

        self._inspection_in_progress = False
        self._inspection_thread = None
        self._inspection_worker = None

    # ----------------------------------------
    # Attach Serial Manager
    # ----------------------------------------
    def set_serial_manager(
            self,
            serial_manager
    ):

        self.serial_manager = serial_manager

    # ----------------------------------------
    # Set Recipe
    # ----------------------------------------
    def set_recipe(
            self,
            recipe_name
    ):

        self.recipe_name = recipe_name

    # ----------------------------------------
    # Set ROI
    # ----------------------------------------
    def set_roi(
            self,
            roi
    ):

        self.roi = roi

    def set_min_confidence(self, value):

        self.min_confidence = max(0, min(100, int(value)))

    # ----------------------------------------
    # Change State
    # ----------------------------------------
    def set_state(
            self,
            state
    ):

        self.current_state = state

        self.state_changed.emit(
            state
        )

        self.log(
            f"STATE -> {state}"
        )

    # ----------------------------------------
    # Start
    # ----------------------------------------
    def start(self):

        self.running = True

        self.total_runtime_start = time.time()

        self.set_state(
            self.READY
        )

    # ----------------------------------------
    # Stop
    # ----------------------------------------
    def stop(self):

        self.running = False

        self.set_state(
            self.IDLE
        )

    # ----------------------------------------
    # Logger Wrapper
    # ----------------------------------------
    def log(
            self,
            message
    ):

        Logger.write(
            message
        )

        self.log_message.emit(
            message
        )

    # ----------------------------------------
    # Runtime
    # ----------------------------------------
    def machine_runtime(self):

        if self.total_runtime_start is None:

            return 0

        return (
            time.time()
            -
            self.total_runtime_start
        )

    # ----------------------------------------
    # Units Per Hour
    # ----------------------------------------
    def units_per_hour(self):

        runtime = self.machine_runtime()

        if runtime <= 0:

            return 0

        hours = runtime / 3600

        return int(
            self.stats.total_parts /
            hours
        )

    # ----------------------------------------
    # Inspect Frame
    # ----------------------------------------
    def inspect_frame(
            self,
            frame
    ):

        if not self.running:

            return None

        if self._inspection_in_progress:

            self.log(
                "Inspection skipped: previous cycle is still running"
            )

            return None

        if self._inspection_thread is None:

            self._inspection_thread = QThread(self)
            self._inspection_worker = InspectionWorker()
            self._inspection_worker.moveToThread(
                self._inspection_thread
            )

            self.inspection_requested.connect(
                self._inspection_worker.inspect
            )

            self._inspection_worker.completed.connect(
                self._inspection_completed
            )

            self._inspection_worker.failed.connect(
                self._inspection_failed
            )

            self._inspection_thread.start()

        self._inspection_in_progress = True

        self.log(
            "INSPECTION STARTED"
        )

        self.set_state(
            self.INSPECTING
        )

        self.inspection_requested.emit(
            frame.copy(),
            self.recipe_name,
            self.roi.copy(),
            self.min_confidence
        )

        return None

    @Slot(dict, float, object)
    def _inspection_completed(self, result, cycle_time, frame):

        self._inspection_in_progress = False

        self.last_cycle_time = cycle_time

        outcome = result[
            "result"
        ]

        if outcome == "PASS":
            self.set_state(
                self.PASS
            )
        elif outcome == "FAIL":
            self.set_state(
                self.FAIL
            )
        elif outcome == "NO_PART":
            self.set_state(
                self.NO_PART
            )

        confidence = result[
            "confidence"
        ]

        # --------------------------
        # Update Statistics
        # --------------------------

        if outcome == "PASS":

            self.stats.add_result(
                True,
                cycle_time
            )

        elif outcome == "FAIL":

            self.stats.add_result(
                False,
                cycle_time
            )

        # --------------------------
        # Save Image
        # --------------------------

        if outcome in [
            "PASS",
            "FAIL",
            "NO_PART"
        ]:

            image_archive_manager.save_image(
                self.recipe_name,
                outcome,
                frame,
                confidence
            )

        # --------------------------
        # Write Log
        # --------------------------

        Logger.inspection(
            outcome,
            confidence,
            cycle_time
        )

        self.log(
            f"INSPECTION COMPLETE -> {outcome} "
            f"({cycle_time:.3f}s)"
        )

        # --------------------------
        # Arduino Communication
        # --------------------------

        self.send_result_to_arduino(
            outcome
        )

        # --------------------------
        # Emit Statistics
        # --------------------------

        self.statistics_changed.emit(
            self.get_statistics()
        )

        self.inspection_complete.emit(
            result
        )

        self.set_state(
            "READY" if self.running else self.IDLE
        )

        return result

    @Slot(str)
    def _inspection_failed(self, error):

        self._inspection_in_progress = False

        self.log(
            f"INSPECTION ERROR -> {error}"
        )

        self.set_state(
            "READY" if self.running else self.IDLE
        )

    # ----------------------------------------
    # Arduino Result
    # ----------------------------------------
    def send_result_to_arduino(
            self,
            result
    ):

        if self.serial_manager is None:

            return

        try:

            self.serial_manager.send(
                result
            )

        except Exception as e:

            self.log(
                str(e)
            )

    # ----------------------------------------
    # Manual Trigger
    # ----------------------------------------
    def test_frame(self, frame):

        return yolo_detector.full_inspection(
            self.recipe_name,
            frame,
            self.roi,
            self.min_confidence
        )

    # ----------------------------------------
    # Manual Trigger
    # ----------------------------------------
    def trigger_inspection(
            self,
            frame
    ):
        if not self.running:

            return

        self.log(
            "MANUAL INSPECTION"
        )

        return self.inspect_frame(
            frame
        )

    def shutdown(self):

        if self._inspection_thread is None:

            return

        self._inspection_thread.quit()
        self._inspection_thread.wait()

        self._inspection_thread = None
        self._inspection_worker = None

    # ----------------------------------------
    # Arduino Trigger
    # ----------------------------------------
    def process_serial_message(
            self,
            message
    ):

        if not self.running:

            return

        self.log(
            f"RX <- {message}"
        )

        message = message.strip().upper()

        if message == "PART_READY":

            self.set_state(
                self.WAIT_PART
            )

        elif message == "INDEX_DONE":

            self.set_state(
                self.READY
            )

        elif message == "HOME_DONE":

            self.set_state(
                "HOME_COMPLETE"
            )

        elif message == "READY":

            self.set_state(
                self.READY
            )

    # ----------------------------------------
    # Statistics
    # ----------------------------------------
    def get_statistics(self):

        return {

            "total_parts":
                self.stats.total_parts,

            "pass_count":
                self.stats.pass_count,

            "fail_count":
                self.stats.fail_count,

            "yield_percent":
                round(
                    self.stats.yield_percent(),
                    2
                ),

            "average_cycle":
                round(
                    self.stats.average_cycle_time(),
                    3
                ),

            "last_cycle":
                round(
                    self.last_cycle_time,
                    3
                ),

            "uph":
                self.units_per_hour(),

            "runtime":
                round(
                    self.machine_runtime(),
                    1
                )
        }

    # ----------------------------------------
    # Reset Statistics
    # ----------------------------------------
    def reset_statistics(self):

        self.stats.reset()

        self.statistics_changed.emit(
            self.get_statistics()
        )

        self.log(
            "STATISTICS RESET"
        )

    # ----------------------------------------
    # Machine Status
    # ----------------------------------------
    def machine_status(self):

        return {

            "state":
                self.current_state,

            "running":
                self.running,

            "recipe":
                self.recipe_name,

            "runtime":
                self.machine_runtime(),

            "uph":
                self.units_per_hour()
        }