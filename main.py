# main.py

import sys
import os
import traceback

from app_paths import APP_ROOT

os.chdir(APP_ROOT)


def attach_training_output():
    try:
        import ctypes
        import io
        import msvcrt

        get_std_handle = ctypes.windll.kernel32.GetStdHandle
        get_std_handle.argtypes = [ctypes.c_ulong]
        get_std_handle.restype = ctypes.c_void_p
        handle = get_std_handle(ctypes.c_ulong(-11).value)
        if handle in (None, ctypes.c_void_p(-1).value):
            raise OSError("Training output pipe is unavailable")
        descriptor = msvcrt.open_osfhandle(handle, os.O_WRONLY)
        stream = io.TextIOWrapper(
            os.fdopen(descriptor, "wb", buffering=0),
            encoding="utf-8",
            line_buffering=True
        )
        sys.stdout = stream
        sys.stderr = stream
    except (AttributeError, OSError, ValueError):
        stream = open(os.devnull, "w", encoding="utf-8")
        sys.stdout = stream
        sys.stderr = stream


if (
    __name__ == "__main__"
    and len(sys.argv) > 1
    and sys.argv[1] == "--train-yolo"
):
    if getattr(sys, "frozen", False) and sys.stdout is None:
        attach_training_output()
    from vision.yolo_training import main as training_main

    sys.argv = [sys.argv[0], *sys.argv[2:]]
    raise SystemExit(training_main())

from PySide6.QtWidgets import (
    QApplication,
    QMessageBox
)

from main_window import MainWindow

from logger import Logger

from settings_manager import (
    settings_manager
)

# ------------------------------------------------
# Create Required Folders
# ------------------------------------------------

REQUIRED_FOLDERS = [

    "config",

    "logs",

    "recipes",

    "captured",

    "vision",

    "camera",

    "communication",

    "ui"
]


def create_folders():

    for folder in REQUIRED_FOLDERS:

        os.makedirs(
            folder,
            exist_ok=True
        )


# ------------------------------------------------
# Global Exception Handler
# ------------------------------------------------

def exception_handler(
        exc_type,
        exc_value,
        exc_traceback
):

    error_text = "".join(

        traceback.format_exception(

            exc_type,
            exc_value,
            exc_traceback
        )
    )

    Logger.write(
        "APPLICATION ERROR"
    )

    Logger.write(
        error_text
    )

    print(error_text)

    try:

        QMessageBox.critical(

            None,

            "Application Error",

            error_text
        )

    except:

        pass


# ------------------------------------------------
# Load Settings
# ------------------------------------------------

def initialize_system():

    settings = settings_manager.load()

    Logger.write(
        "System Initialization"
    )

    Logger.write(
        "Settings Loaded"
    )

    return settings


# ------------------------------------------------
# Splash Log
# ------------------------------------------------

def startup_information():

    Logger.write(
        "=================================="
    )

    Logger.write(
        "Rotary Visual Inspection Started"
    )

    Logger.write(
        "Version 1.0"
    )

    Logger.write(
        "=================================="
    )


# ------------------------------------------------
# Main
# ------------------------------------------------

def main():

    sys.excepthook = exception_handler

    create_folders()

    startup_information()

    initialize_system()

    app = QApplication(
        sys.argv
    )

    app.setApplicationName(
        "Visual Inspection System"
    )

    app.setOrganizationName(
        "Manufacturing Automation"
    )

    window = MainWindow()

    window.show()

    Logger.write(
        "Main Window Opened"
    )

    return app.exec()


# ------------------------------------------------
# Entry Point
# ------------------------------------------------

if __name__ == "__main__":

    sys.exit(
        main()
    )