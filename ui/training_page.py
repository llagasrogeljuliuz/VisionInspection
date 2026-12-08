import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PySide6.QtCore import QProcess, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget
)

from recipe_manager import recipe_manager
from app_paths import APP_ROOT
from vision.master_image_manager import master_image_manager
from vision.yolo_training import (
    delete_image_annotation,
    detect_object_bbox,
    load_annotations,
    save_image_annotation
)
from ui.bbox_editor import BoundingBoxEditor


class TrainingPage(QWidget):

    model_trained = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.current_recipe = "Default"
        self.training_recipe = None
        self.current_image_path = None
        self.annotation_dirty = False
        self.output_buffer = ""
        self.completion_payload = None
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(APP_ROOT))
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.process_finished)
        self.process.errorOccurred.connect(self.process_error)
        self.setup_ui()
        self.refresh_image_list()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        controls = QGroupBox("Recipe Training")
        controls_layout = QVBoxLayout(controls)
        self.recipe_label = QLabel("Recipe: Default")
        controls_layout.addWidget(self.recipe_label)

        form = QFormLayout()
        self.epochs = QSpinBox()
        self.epochs.setRange(1, 1000)
        self.epochs.setValue(50)
        self.image_size = QSpinBox()
        self.image_size.setRange(320, 1280)
        self.image_size.setSingleStep(32)
        self.image_size.setValue(640)
        form.addRow("Epochs", self.epochs)
        form.addRow("Image Size", self.image_size)
        controls_layout.addLayout(form)

        actions = QHBoxLayout()
        self.btn_train = QPushButton("Train and Validate")
        actions.addWidget(self.btn_train)
        controls_layout.addLayout(actions)
        layout.addWidget(controls)

        review_layout = QHBoxLayout()
        image_controls = QVBoxLayout()
        self.class_selector = QComboBox()
        self.class_selector.addItem("Fertile (FAIL)", "fail")
        self.class_selector.addItem("Non-fertile (PASS)", "pass")
        self.image_list = QListWidget()
        self.btn_exclude = QPushButton("Exclude from Training")
        self.btn_delete_image = QPushButton("Delete Image")
        image_controls.addWidget(QLabel("Image Class"))
        image_controls.addWidget(self.class_selector)
        image_controls.addWidget(QLabel("Recipe Images"))
        image_controls.addWidget(self.image_list, 1)
        image_controls.addWidget(self.btn_exclude)
        image_controls.addWidget(self.btn_delete_image)
        review_layout.addLayout(image_controls, 1)

        editor_layout = QVBoxLayout()
        self.editor = BoundingBoxEditor()
        self.editor.setMinimumHeight(340)
        editor_layout.addWidget(self.editor, 1)
        editor_actions = QHBoxLayout()
        self.btn_detect_box = QPushButton("Detect Box")
        self.btn_save_box = QPushButton("Save Box")
        editor_actions.addWidget(self.btn_detect_box)
        editor_actions.addWidget(self.btn_save_box)
        editor_actions.addStretch(1)
        editor_layout.addLayout(editor_actions)
        editor_layout.addWidget(QLabel("Drag the box to move it; drag a corner to resize."))
        review_layout.addLayout(editor_layout, 3)
        layout.addLayout(review_layout, 3)

        self.status = QLabel("Ready")
        layout.addWidget(self.status)
        layout.addWidget(QLabel("Training Output"))
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.document().setMaximumBlockCount(3000)
        layout.addWidget(self.output, 1)

        self.class_selector.currentIndexChanged.connect(self.refresh_image_list)
        self.image_list.currentItemChanged.connect(self.load_selected_image)
        self.btn_detect_box.clicked.connect(self.detect_selected_box)
        self.btn_save_box.clicked.connect(self.save_current_annotation)
        self.btn_exclude.clicked.connect(self.toggle_excluded)
        self.btn_delete_image.clicked.connect(self.delete_selected_image)
        self.editor.bbox_changed.connect(self.box_edited)
        self.btn_train.clicked.connect(self.start_training)

    def set_recipe(self, recipe_name):
        if self.annotation_dirty:
            self.save_current_annotation()
        self.current_recipe = recipe_name
        self.recipe_label.setText(f"Recipe: {recipe_name}")
        self.refresh_image_list()

    def refresh_image_list(self, *args):
        selected_path = self.current_image_path
        if self.annotation_dirty:
            self.save_current_annotation()
        class_folder = self.class_selector.currentData()
        image_paths = (
            master_image_manager.get_fail_images(self.current_recipe)
            if class_folder == "fail"
            else master_image_manager.get_pass_images(self.current_recipe)
        )
        annotations = load_annotations(recipe_manager.get_recipe_folder(self.current_recipe))
        self.image_list.blockSignals(True)
        self.image_list.clear()
        selected_item = None
        for image_path in image_paths:
            relative_path = Path(image_path).resolve().relative_to(
                Path(recipe_manager.get_recipe_folder(self.current_recipe)).resolve()
            ).as_posix()
            excluded = annotations.get(relative_path, {}).get("excluded", False)
            label = Path(image_path).name
            if excluded:
                label += " [Excluded]"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, image_path)
            self.image_list.addItem(item)
            if image_path == selected_path:
                selected_item = item
        self.image_list.blockSignals(False)
        if selected_item is None and self.image_list.count():
            selected_item = self.image_list.item(0)
        self.image_list.setCurrentItem(selected_item)
        if selected_item is None:
            self.current_image_path = None
            self.editor.set_image(None)
            self.editor.set_bbox(None)
            self.status.setText("No images in this class folder.")
            self.btn_exclude.setEnabled(False)
            self.btn_delete_image.setEnabled(False)
            self.btn_save_box.setEnabled(False)

    def load_selected_image(self, current, previous=None):
        del previous
        if self.annotation_dirty:
            self.save_current_annotation()
        if current is None:
            return
        image_path = current.data(Qt.UserRole)
        image = cv2.imread(image_path)
        if image is None:
            self.status.setText(f"Could not read {Path(image_path).name}.")
            return
        self.current_image_path = image_path
        self.editor.set_image(image)
        recipe_folder = recipe_manager.get_recipe_folder(self.current_recipe)
        relative_path = Path(image_path).resolve().relative_to(
            Path(recipe_folder).resolve()
        ).as_posix()
        annotation = load_annotations(recipe_folder).get(relative_path, {})
        bbox = annotation.get("bbox") or detect_object_bbox(image)
        self.editor.set_bbox(bbox)
        self.annotation_dirty = False
        self.btn_exclude.setEnabled(True)
        self.btn_delete_image.setEnabled(True)
        self.btn_save_box.setEnabled(bbox is not None)
        self._update_exclude_button(annotation.get("excluded", False))
        class_name = "fertile" if self.class_selector.currentData() == "fail" else "non-fertile"
        self.status.setText(f"{class_name}: {Path(image_path).name}")

    def box_edited(self, bbox):
        del bbox
        self.annotation_dirty = True
        self.btn_save_box.setEnabled(True)
        self.status.setText("Box edited. Save Box or select another image to keep the change.")

    def detect_selected_box(self):
        if not self.current_image_path:
            return
        image = cv2.imread(self.current_image_path)
        bbox = detect_object_bbox(image)
        if bbox is None:
            QMessageBox.warning(self, "Edge Detection", "No object boundary was detected.")
            return
        self.editor.set_bbox(bbox)
        self.box_edited(bbox)

    def save_current_annotation(self):
        if not self.current_image_path or not self.editor.bbox:
            return False
        save_image_annotation(
            recipe_manager.get_recipe_folder(self.current_recipe),
            self.current_image_path,
            bbox=self.editor.bbox
        )
        self.annotation_dirty = False
        self.btn_save_box.setEnabled(True)
        self.status.setText(f"Saved box for {Path(self.current_image_path).name}.")
        return True

    def _update_exclude_button(self, excluded):
        self.btn_exclude.setText(
            "Include in Training" if excluded else "Exclude from Training"
        )

    def toggle_excluded(self):
        if not self.current_image_path:
            return
        recipe_folder = recipe_manager.get_recipe_folder(self.current_recipe)
        relative_path = Path(self.current_image_path).resolve().relative_to(
            Path(recipe_folder).resolve()
        ).as_posix()
        current = load_annotations(recipe_folder).get(relative_path, {})
        excluded = not current.get("excluded", False)
        save_image_annotation(
            recipe_folder,
            self.current_image_path,
            bbox=self.editor.bbox,
            excluded=excluded
        )
        self.annotation_dirty = False
        self.status.setText(
            "Image excluded from training." if excluded else "Image included in training."
        )
        self._update_exclude_button(excluded)
        self.refresh_image_list()

    def delete_selected_image(self):
        if not self.current_image_path:
            return
        answer = QMessageBox.question(
            self,
            "Delete Training Image",
            f"Permanently delete {Path(self.current_image_path).name} from this recipe?"
        )
        if answer != QMessageBox.Yes:
            return
        deleted_path = self.current_image_path
        recipe_folder = recipe_manager.get_recipe_folder(self.current_recipe)
        master_image_manager.delete_image(deleted_path)
        delete_image_annotation(recipe_folder, deleted_path)
        self.current_image_path = None
        self.annotation_dirty = False
        self.refresh_image_list()
        self.status.setText(f"Deleted {Path(deleted_path).name}.")

    def start_training(self):
        if self.process.state() != QProcess.NotRunning:
            return

        if self.annotation_dirty:
            self.save_current_annotation()

        base_model = recipe_manager.get_recipe_model_path(self.current_recipe)
        if not os.path.isfile(base_model):
            QMessageBox.warning(
                self,
                "Training",
                f"Selected YOLO model does not exist:\n{base_model}"
            )
            return

        self.training_recipe = self.current_recipe
        self.completion_payload = None
        self.output_buffer = ""
        self.output.clear()
        self.status.setText(f"Training {self.training_recipe}...")
        self.btn_train.setEnabled(False)
        training_arguments = [
                "--recipe-folder",
                recipe_manager.get_recipe_folder(self.training_recipe),
                "--base-model",
                base_model,
                "--epochs",
                str(self.epochs.value()),
                "--image-size",
                str(self.image_size.value())
        ]
        if getattr(sys, "frozen", False):
            training_arguments.insert(0, "--train-yolo")
        else:
            training_arguments[:0] = ["-u", "-m", "vision.yolo_training"]
        self.process.start(sys.executable, training_arguments)

    def read_output(self):
        text = bytes(self.process.readAllStandardOutput()).decode(
            "utf-8",
            errors="replace"
        )
        self.output_buffer += text
        lines = self.output_buffer.replace("\r", "\n").split("\n")
        self.output_buffer = lines.pop()
        for line in lines:
            self._append_line(line)

    def _append_line(self, line):
        if not line:
            return
        if line.startswith("TRAIN_COMPLETE:"):
            try:
                self.completion_payload = json.loads(line.split(":", 1)[1])
            except json.JSONDecodeError:
                self.completion_payload = None
        self.output.appendPlainText(line)

    def process_finished(self, exit_code, exit_status):
        del exit_status
        self.read_output()
        if self.output_buffer:
            self._append_line(self.output_buffer)
            self.output_buffer = ""
        self.btn_train.setEnabled(True)
        if exit_code == 0 and self.completion_payload:
            model_path = self.completion_payload["model_path"]
            metrics = self.completion_payload["metrics"]
            self.status.setText(
                "Validation: "
                f"precision {metrics['precision']:.3f}, "
                f"recall {metrics['recall']:.3f}, "
                f"mAP50 {metrics['map50']:.3f}, "
                f"mAP50-95 {metrics['map50_95']:.3f}"
            )
            self.model_trained.emit(self.training_recipe, model_path)
        else:
            self.status.setText(
                f"Training failed (exit code {exit_code}). See output above."
            )

    def process_error(self, error):
        self._append_line(f"Process error: {error}")
        if self.process.state() == QProcess.NotRunning:
            self.btn_train.setEnabled(True)
            self.status.setText("Could not start training process.")