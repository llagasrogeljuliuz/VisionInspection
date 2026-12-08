# recipe_manager.py

import os
import json
import shutil
from pathlib import Path

from app_paths import APP_ROOT


class RecipeManager:

    ROOT_FOLDER = "recipes"

    DEFAULT_RECIPE = "Default"

    def __init__(self):

        os.makedirs(
            self.ROOT_FOLDER,
            exist_ok=True
        )

        self._create_default_recipe()

    # ---------------------------------------
    # Create Default Recipe
    # ---------------------------------------
    def _create_default_recipe(self):

        recipe_path = os.path.join(
            self.ROOT_FOLDER,
            self.DEFAULT_RECIPE
        )

        if os.path.exists(recipe_path):
            return

        os.makedirs(
            os.path.join(recipe_path, "pass"),
            exist_ok=True
        )

        os.makedirs(
            os.path.join(recipe_path, "fail"),
            exist_ok=True
        )

        default_settings = {

            "camera": {
                "port": 0,
                "brightness": 50,
                "contrast": 50,
                "exposure": -6,
                "gain": 10
            },

            "roi": {
                "x": 0,
                "y": 0,
                "width": 300,
                "height": 300
            },
            "model_path": ""
        }

        settings_file = os.path.join(
            recipe_path,
            "settings.json"
        )

        with open(
            settings_file,
            "w"
        ) as file:

            json.dump(
                default_settings,
                file,
                indent=4
            )

    # ---------------------------------------
    # Create Recipe
    # ---------------------------------------
    def create_recipe(
            self,
            recipe_name
    ):

        recipe_path = os.path.join(
            self.ROOT_FOLDER,
            recipe_name
        )

        if os.path.exists(recipe_path):

            return False

        os.makedirs(
            os.path.join(recipe_path, "pass"),
            exist_ok=True
        )

        os.makedirs(
            os.path.join(recipe_path, "fail"),
            exist_ok=True
        )

        settings_file = os.path.join(
            recipe_path,
            "settings.json"
        )

        settings = {

            "camera": {
                "port": 0,
                "brightness": 50,
                "contrast": 50,
                "exposure": -6,
                "gain": 10
            },

            "roi": {
                "x": 0,
                "y": 0,
                "width": 300,
                "height": 300
            },
            "model_path": ""
        }

        with open(
            settings_file,
            "w"
        ) as file:

            json.dump(
                settings,
                file,
                indent=4
            )

        return True

    # ---------------------------------------
    # Delete Recipe
    # ---------------------------------------
    def delete_recipe(
            self,
            recipe_name
    ):

        if recipe_name == self.DEFAULT_RECIPE:

            return False

        recipe_path = os.path.join(
            self.ROOT_FOLDER,
            recipe_name
        )

        if not os.path.exists(recipe_path):

            return False

        shutil.rmtree(recipe_path)

        return True

    # ---------------------------------------
    # List Recipes
    # ---------------------------------------
    def list_recipes(self):

        recipe_list = []

        folders = os.listdir(
            self.ROOT_FOLDER
        )

        for folder in folders:

            full_path = os.path.join(
                self.ROOT_FOLDER,
                folder
            )

            if os.path.isdir(full_path):

                recipe_list.append(
                    folder
                )

        recipe_list.sort()

        return recipe_list

    # ---------------------------------------
    # Save Recipe Settings
    # ---------------------------------------
    def save_recipe_settings(
            self,
            recipe_name,
            settings
    ):

        recipe_path = os.path.join(
            self.ROOT_FOLDER,
            recipe_name
        )

        settings_file = os.path.join(
            recipe_path,
            "settings.json"
        )

        with open(
            settings_file,
            "w"
        ) as file:

            json.dump(
                settings,
                file,
                indent=4
            )

    # ---------------------------------------
    # Load Recipe Settings
    # ---------------------------------------
    def load_recipe_settings(
            self,
            recipe_name
    ):

        recipe_path = os.path.join(
            self.ROOT_FOLDER,
            recipe_name
        )

        settings_file = os.path.join(
            recipe_path,
            "settings.json"
        )

        if not os.path.exists(
                settings_file
        ):

            return None

        with open(
            settings_file,
            "r"
        ) as file:

            try:
                return json.load(file)
            except (OSError, json.JSONDecodeError):
                return None

    def get_recipe_folder(self, recipe_name):

        return str(APP_ROOT / self.ROOT_FOLDER / recipe_name)

    def get_recipe_model_path(self, recipe_name):

        settings = self.load_recipe_settings(recipe_name) or {}
        model_path = settings.get("model_path", "").strip()
        if model_path:
            path = Path(model_path)
            if not path.is_absolute():
                return str((APP_ROOT / path).resolve())
            if path.is_file():
                return str(path)

            parts = path.parts
            for index, part in enumerate(parts):
                if part.casefold() == self.ROOT_FOLDER.casefold():
                    relocated_path = APP_ROOT.joinpath(*parts[index:])
                    if relocated_path.is_file():
                        return str(relocated_path)

        return str(
            APP_ROOT
            / "YOLOv8-Eggs-Fertile-And-Infertile-main"
            / "best.pt"
        )

    # ---------------------------------------
    # Get Pass Folder
    # ---------------------------------------
    def get_pass_folder(
            self,
            recipe_name
    ):

        return os.path.join(
            self.ROOT_FOLDER,
            recipe_name,
            "pass"
        )

    # ---------------------------------------
    # Get Fail Folder
    # ---------------------------------------
    def get_fail_folder(
            self,
            recipe_name
    ):

        return os.path.join(
            self.ROOT_FOLDER,
            recipe_name,
            "fail"
        )

    # ---------------------------------------
    # Copy Current Settings
    # ---------------------------------------
    def clone_recipe(
            self,
            source_recipe,
            new_recipe
    ):

        source_path = os.path.join(
            self.ROOT_FOLDER,
            source_recipe
        )

        new_path = os.path.join(
            self.ROOT_FOLDER,
            new_recipe
        )

        if not os.path.exists(source_path):

            return False

        if os.path.exists(new_path):

            return False

        shutil.copytree(
            source_path,
            new_path
        )

        return True


recipe_manager = RecipeManager()