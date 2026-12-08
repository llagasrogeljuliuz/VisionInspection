# communication/serial_manager.py

import serial
import threading
import time

from PySide6.QtCore import QObject
from PySide6.QtCore import Signal

from logger import Logger


class SerialManager(QObject):

    received = Signal(str)

    connected = Signal(bool)

    def __init__(self):

        super().__init__()

        self.serial_port = None

        self.running = False
        self.write_lock = threading.Lock()

    def connect_port(
            self,
            port,
            baudrate
    ):

        try:

            self.serial_port = serial.Serial(
                port,
                baudrate,
                timeout=1
            )

            self.running = True

            threading.Thread(
                target=self.read_loop,
                daemon=True
            ).start()

            self.connected.emit(True)

            Logger.write(
                f"SERIAL CONNECTED {port}"
            )

            return True

        except Exception as e:

            print(e)

            return False

    def disconnect(self):

        self.running = False

        serial_port = self.serial_port
        self.serial_port = None

        if serial_port and serial_port.is_open:

            serial_port.close()

        self.connected.emit(False)

    def send(self, text):

        serial_port = self.serial_port
        if not serial_port or not serial_port.is_open:

            return False

        try:
            with self.write_lock:
                serial_port.write(f"{text}\n".encode())
        except Exception as error:
            Logger.write(f"SERIAL TX ERROR {error}")
            return False

        Logger.write(
            f"TX -> {text}"
        )
        return True

    def read_loop(self):

        while self.running:

            try:

                serial_port = self.serial_port
                if serial_port and serial_port.in_waiting:

                    line = (
                        serial_port
                        .readline()
                        .decode()
                        .strip()
                    )

                    self.received.emit(line)

                    Logger.write(
                        f"RX <- {line}"
                    )

            except:

                pass

            time.sleep(0.05)