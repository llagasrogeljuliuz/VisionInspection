# settings_manager.py

import json
import os


class SettingsManager:

    def __init__(self):

        self.file_name = "config/settings.json"

        self.default_settings = {

            "camera": {
                "port": 0,
                "brightness": 50,
                "contrast": 50,
                "exposure": -6,
                "auto_exposure": True,
                "gain": 10,
                "saturation": 50,
                "sharpness": 50,
                "gamma": 50,
                "focus": 0,
                "zoom": 100,
                "width": 1280,
                "height": 720,
                "fps": 30
            },

            "serial": {
                "port": "",
                "baudrate": 9600
            },

            "stepper": {
                "home": 0,
                "position1": 0,
                "position2": 1000,
                "position3": 2000,
                "position4": 3000,
                "position5": 4000,
                "position6": 5000
            },

            "servo1": {
                "position1": 90,
                "position2": 180
            },

            "servo2": {
                "position1": 90,
                "position2": 180
            },

            "servo3": {
                "position1": 90,
                "position2": 180
            },

            "servo4": {
                "position1": 90,
                "position2": 180
            },

            "roi": {
                "x": 0,
                "y": 0,
                "width": 300,
                "height": 300
            },

            "min_confidence": 60,

            "recipe": {
                "current": "Default"
            }
        }

    def load(self):

        if not os.path.exists(self.file_name):

            self.save(self.default_settings)

            return self.default_settings

        try:

            with open(self.file_name, "r") as file:

                return json.load(file)

        except Exception as e:

            print(e)

            return self.default_settings

    def save(self, data):

        os.makedirs("config", exist_ok=True)

        with open(self.file_name, "w") as file:

            json.dump(
                data,
                file,
                indent=4
            )


settings_manager = SettingsManager()