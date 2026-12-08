# ui/master_image_page.py

import os

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QInputDialog,
    QMessageBox,
    QGroupBox,
    QComboBox,
    QLineEdit
)

from PySide6.QtGui import (
    QPixmap,
    QIcon
)

from PySide6.QtCore import (
    QSize
)

from recipe_manager import (
    recipe_manager
)

from vision.master_image_manager import (
    master_image_manager
)


class MasterImagePage(QWidget):

    def __init__(self):

        super().__init__()

        self.current_recipe = "Default"

        self.setup_ui()

        self.load_recipes()

        self.refresh_images()

        self.load_recipe_model()

    # -----------------------------------------
    # UI
    # -----------------------------------------
    def setup_ui(self):

        root_layout = QVBoxLayout(self)

        # ====================================
        # RECIPE SECTION
        # ====================================

        recipe_group = QGroupBox(
            "Recipe Management"
        )

        recipe_layout = QHBoxLayout()

        self.cmb_recipe = QComboBox()

        self.btn_new_recipe = QPushButton(
            "Create Recipe"
        )

        self.btn_delete_recipe = QPushButton(
            "Delete Recipe"
        )

        self.btn_clone_recipe = QPushButton(
            "Clone Recipe"
        )

        recipe_layout.addWidget(
            QLabel("Current Recipe")
        )

        recipe_layout.addWidget(
            self.cmb_recipe
        )

        recipe_layout.addWidget(
            self.btn_new_recipe
        )

        recipe_layout.addWidget(
            self.btn_clone_recipe
        )

        recipe_layout.addWidget(
            self.btn_delete_recipe
        )

        recipe_group.setLayout(
            recipe_layout
        )

        root_layout.addWidget(
            recipe_group
        )

        model_layout = QHBoxLayout()
        self.txt_model_path = QLineEdit()
        self.txt_model_path.setReadOnly(True)
        self.btn_select_model = QPushButton("Select .pt Model")
        model_layout.addWidget(QLabel("Recipe Model"))
        model_layout.addWidget(self.txt_model_path, 1)
        model_layout.addWidget(self.btn_select_model)
        root_layout.addLayout(model_layout)

        # ====================================
        # IMAGE MANAGEMENT AREA
        # ====================================

        image_layout = QHBoxLayout()

        # ------------------------------------
        # PASS
        # ------------------------------------

        pass_group = QGroupBox(
            "PASS Masters"
        )

        pass_layout = QVBoxLayout()

        self.lbl_pass_count = QLabel(
            "Images: 0"
        )

        self.btn_add_pass = QPushButton(
            "Import PASS Image"
        )

        self.btn_capture_pass = QPushButton(
            "Teach PASS from Live Feed"
        )

        self.btn_delete_pass = QPushButton(
            "Delete Selected"
        )

        self.pass_list = QListWidget()

        self.pass_list.setIconSize(
            QSize(150, 150)
        )

        pass_layout.addWidget(
            self.lbl_pass_count
        )

        pass_layout.addWidget(
            self.btn_add_pass
        )

        pass_layout.addWidget(
            self.btn_capture_pass
        )

        pass_layout.addWidget(
            self.btn_delete_pass
        )

        pass_layout.addWidget(
            self.pass_list
        )

        pass_group.setLayout(
            pass_layout
        )

        image_layout.addWidget(
            pass_group
        )

        # ------------------------------------
        # FAIL
        # ------------------------------------

        fail_group = QGroupBox(
            "FAIL Masters"
        )

        fail_layout = QVBoxLayout()

        self.lbl_fail_count = QLabel(
            "Images: 0"
        )

        self.btn_add_fail = QPushButton(
            "Import FAIL Image"
        )

        self.btn_capture_fail = QPushButton(
            "Teach FAIL from Live Feed"
        )

        self.btn_delete_fail = QPushButton(
            "Delete Selected"
        )

        self.fail_list = QListWidget()

        self.fail_list.setIconSize(
            QSize(150, 150)
        )

        fail_layout.addWidget(
            self.lbl_fail_count
        )

        fail_layout.addWidget(
            self.btn_add_fail
        )

        fail_layout.addWidget(
            self.btn_capture_fail
        )

        fail_layout.addWidget(
            self.btn_delete_fail
        )

        fail_layout.addWidget(
            self.fail_list
        )

        fail_group.setLayout(
            fail_layout
        )

        image_layout.addWidget(
            fail_group
        )

        root_layout.addLayout(
            image_layout
        )

        # ====================================
        # EVENTS
        # ====================================

        self.btn_new_recipe.clicked.connect(
            self.create_recipe
        )

        self.btn_delete_recipe.clicked.connect(
            self.delete_recipe
        )

        self.btn_clone_recipe.clicked.connect(
            self.clone_recipe
        )

        self.cmb_recipe.currentTextChanged.connect(
            self.recipe_changed
        )

        self.btn_select_model.clicked.connect(
            self.select_recipe_model
        )

        self.btn_add_pass.clicked.connect(
            self.import_pass_image
        )

        self.btn_add_fail.clicked.connect(
            self.import_fail_image
        )

        self.btn_delete_pass.clicked.connect(
            self.delete_pass_image
        )

        self.btn_delete_fail.clicked.connect(
            self.delete_fail_image
        )

    # -----------------------------------------
    # Recipe Load
    # -----------------------------------------
    def load_recipes(self):

        self.cmb_recipe.blockSignals(
            True
        )

        self.cmb_recipe.clear()

        recipes = recipe_manager.list_recipes()

        self.cmb_recipe.addItems(
            recipes
        )

        self.cmb_recipe.setCurrentText(
            self.current_recipe
        )

        self.cmb_recipe.blockSignals(
            False
        )

    # -----------------------------------------
    # Create Recipe
    # -----------------------------------------
    def create_recipe(self):

        name, ok = QInputDialog.getText(
            self,
            "Recipe",
            "Enter Recipe Name"
        )

        if not ok:
            return

        if not name.strip():
            return

        result = recipe_manager.create_recipe(
            name
        )

        if result:

            self.load_recipes()

            self.cmb_recipe.setCurrentText(
                name
            )

    # -----------------------------------------
    # Clone Recipe
    # -----------------------------------------
    def clone_recipe(self):

        name, ok = QInputDialog.getText(
            self,
            "Clone Recipe",
            "New Recipe Name"
        )

        if not ok:
            return

        if not name:
            return

        recipe_manager.clone_recipe(
            self.current_recipe,
            name
        )

        self.load_recipes()

    # -----------------------------------------
    # Delete Recipe
    # -----------------------------------------
    def delete_recipe(self):

        if self.current_recipe == "Default":

            QMessageBox.warning(
                self,
                "Warning",
                "Default Recipe Cannot Be Deleted"
            )

            return

        answer = QMessageBox.question(

            self,

            "Delete",

            f"Delete Recipe "
            f"{self.current_recipe} ?"
        )

        if answer != QMessageBox.Yes:
            return

        recipe_manager.delete_recipe(
            self.current_recipe
        )

        self.current_recipe = "Default"

        self.load_recipes()

        self.refresh_images()

    # -----------------------------------------
    # Recipe Changed
    # -----------------------------------------
    def recipe_changed(
            self,
            recipe
    ):

        self.current_recipe = recipe

        self.refresh_images()
        self.load_recipe_model()

    def load_recipe_model(self):

        if not self.current_recipe:
            self.txt_model_path.clear()
            return

        self.txt_model_path.setText(
            recipe_manager.get_recipe_model_path(self.current_recipe)
        )

    def select_recipe_model(self):

        model_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select YOLO Model",
            self.txt_model_path.text(),
            "YOLO weights (*.pt)"
        )
        if model_path:
            self.set_recipe_model_path(model_path)

    def set_recipe_model_path(self, model_path, recipe_name=None):

        recipe_name = recipe_name or self.current_recipe
        settings = recipe_manager.load_recipe_settings(recipe_name) or {}
        settings["model_path"] = os.path.abspath(model_path)
        recipe_manager.save_recipe_settings(recipe_name, settings)
        if recipe_name == self.current_recipe:
            self.load_recipe_model()

    # -----------------------------------------
    # Import PASS
    # -----------------------------------------
    def import_pass_image(self):

        files, _ = QFileDialog.getOpenFileNames(

            self,

            "Select PASS Images",

            "",

            "Images (*.jpg *.png *.bmp)"
        )

        for file in files:

            folder = (
                recipe_manager
                .get_pass_folder(
                    self.current_recipe
                )
            )

            target = os.path.join(

                folder,

                os.path.basename(
                    file
                )
            )

            with open(file, "rb") as src:

                with open(
                        target,
                        "wb"
                ) as dst:

                    dst.write(
                        src.read()
                    )

        self.refresh_images()

    # -----------------------------------------
    # Import FAIL
    # -----------------------------------------
    def import_fail_image(self):

        files, _ = QFileDialog.getOpenFileNames(

            self,

            "Select FAIL Images",

            "",

            "Images (*.jpg *.png *.bmp)"
        )

        for file in files:

            folder = (
                recipe_manager
                .get_fail_folder(
                    self.current_recipe
                )
            )

            target = os.path.join(

                folder,

                os.path.basename(
                    file
                )
            )

            with open(file, "rb") as src:

                with open(
                        target,
                        "wb"
                ) as dst:

                    dst.write(
                        src.read()
                    )

        self.refresh_images()

    # -----------------------------------------
    # Refresh
    # -----------------------------------------
    def refresh_images(self):

        self.pass_list.clear()

        self.fail_list.clear()

        pass_images = (
            master_image_manager
            .get_pass_images(
                self.current_recipe
            )
        )

        fail_images = (
            master_image_manager
            .get_fail_images(
                self.current_recipe
            )
        )

        for image_path in pass_images:

            item = QListWidgetItem()

            icon = QIcon(
                QPixmap(
                    image_path
                )
            )

            item.setIcon(
                icon
            )

            item.setText(
                os.path.basename(
                    image_path
                )
            )

            item.setData(
                1000,
                image_path
            )

            self.pass_list.addItem(
                item
            )

        for image_path in fail_images:

            item = QListWidgetItem()

            icon = QIcon(
                QPixmap(
                    image_path
                )
            )

            item.setIcon(
                icon
            )

            item.setText(
                os.path.basename(
                    image_path
                )
            )

            item.setData(
                1000,
                image_path
            )

            self.fail_list.addItem(
                item
            )

        self.lbl_pass_count.setText(
            f"Images: {len(pass_images)}"
        )

        self.lbl_fail_count.setText(
            f"Images: {len(fail_images)}"
        )

    # -----------------------------------------
    # Delete PASS
    # -----------------------------------------
    def delete_pass_image(self):

        item = self.pass_list.currentItem()

        if item is None:
            return

        path = item.data(
            1000
        )

        master_image_manager.delete_image(
            path
        )

        self.refresh_images()

    # -----------------------------------------
    # Delete FAIL
    # -----------------------------------------
    def delete_fail_image(self):

        item = self.fail_list.currentItem()

        if item is None:
            return

        path = item.data(
            1000
        )

        master_image_manager.delete_image(
            path
        )

        self.refresh_images()