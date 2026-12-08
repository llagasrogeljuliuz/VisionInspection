import argparse
import json
import random
import shutil
import sys
import traceback
from datetime import datetime
from pathlib import Path

import cv2
import yaml
from ultralytics import YOLO


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
CLASS_FOLDERS = (("fail", "fertile"), ("pass", "infertile"))
ANNOTATIONS_FILENAME = "training_annotations.json"


def detect_object_bbox(image):
    if image is None or image.size == 0:
        return None

    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 40, 120)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)
    contours, _ = cv2.findContours(
        edges,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    image_area = width * height
    valid_contours = [
        contour for contour in contours
        if image_area * 0.001 <= cv2.contourArea(contour) <= image_area * 0.95
    ]
    if not valid_contours:
        return None

    x, y, box_width, box_height = cv2.boundingRect(
        max(valid_contours, key=cv2.contourArea)
    )
    padding_x = max(2, int(box_width * 0.02))
    padding_y = max(2, int(box_height * 0.02))
    x1 = max(0, x - padding_x)
    y1 = max(0, y - padding_y)
    x2 = min(width, x + box_width + padding_x)
    y2 = min(height, y + box_height + padding_y)
    return x1, y1, x2, y2


def load_annotations(recipe_folder):
    annotation_file = Path(recipe_folder) / ANNOTATIONS_FILENAME
    if not annotation_file.is_file():
        return {}
    try:
        content = json.loads(annotation_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return content.get("images", {})


def save_image_annotation(recipe_folder, image_path, bbox=None, excluded=None):
    recipe_folder = Path(recipe_folder).resolve()
    image_path = Path(image_path).resolve()
    try:
        relative_path = image_path.relative_to(recipe_folder).as_posix()
    except ValueError as error:
        raise ValueError("Training annotations must belong to this recipe.") from error

    annotations = load_annotations(recipe_folder)
    entry = annotations.get(relative_path, {})
    if bbox is not None:
        entry["bbox"] = [int(value) for value in bbox]
    if excluded is not None:
        entry["excluded"] = bool(excluded)
    annotations[relative_path] = entry
    annotation_file = recipe_folder / ANNOTATIONS_FILENAME
    annotation_file.write_text(
        json.dumps({"images": annotations}, indent=2),
        encoding="utf-8"
    )


def delete_image_annotation(recipe_folder, image_path):
    recipe_folder = Path(recipe_folder).resolve()
    relative_path = Path(image_path).resolve().relative_to(recipe_folder).as_posix()
    annotations = load_annotations(recipe_folder)
    if relative_path in annotations:
        del annotations[relative_path]
        (recipe_folder / ANNOTATIONS_FILENAME).write_text(
            json.dumps({"images": annotations}, indent=2),
            encoding="utf-8"
        )


def prepare_dataset(recipe_folder, run_folder):
    recipe_folder = Path(recipe_folder)
    dataset_folder = Path(run_folder) / "dataset"
    annotations = load_annotations(recipe_folder)
    samples_by_class = {}

    for class_id, (folder_name, class_name) in enumerate(CLASS_FOLDERS):
        image_paths = sorted(
            path for path in (recipe_folder / folder_name).glob("*")
            if path.is_file() and path.suffix.casefold() in IMAGE_EXTENSIONS
        )
        if len(image_paths) < 2:
            raise ValueError(
                f"Recipe needs at least 2 {folder_name.upper()} images; "
                f"found {len(image_paths)}."
            )

        samples = []
        for image_path in image_paths:
            relative_path = image_path.relative_to(recipe_folder).as_posix()
            annotation = annotations.get(relative_path, {})
            if annotation.get("excluded", False):
                continue
            image = cv2.imread(str(image_path))
            if image is None:
                raise ValueError(f"Could not read training image: {image_path}")
            bbox = annotation.get("bbox") or detect_object_bbox(image)
            if bbox is not None:
                height, width = image.shape[:2]
                x1, y1, x2, y2 = (int(value) for value in bbox)
                bbox = (
                    max(0, min(width, x1)),
                    max(0, min(height, y1)),
                    max(0, min(width, x2)),
                    max(0, min(height, y2))
                )
                if bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
                    bbox = None
            if bbox is None:
                raise ValueError(
                    f"Edge detection could not find an object in {image_path.name}."
                )
            samples.append((image_path, bbox, class_id))

        random.Random(42).shuffle(samples)
        validation_count = max(1, round(len(samples) * 0.2))
        validation_count = min(validation_count, len(samples) - 1)
        samples_by_class[class_name] = {
            "train": samples[validation_count:],
            "val": samples[:validation_count]
        }

    for split in ("train", "val"):
        for folder_name in ("images", "labels"):
            (dataset_folder / folder_name / split).mkdir(
                parents=True,
                exist_ok=True
            )

    for class_name, splits in samples_by_class.items():
        for split, samples in splits.items():
            for index, (source_path, bbox, class_id) in enumerate(samples):
                image = cv2.imread(str(source_path))
                height, width = image.shape[:2]
                x1, y1, x2, y2 = bbox
                center_x = ((x1 + x2) / 2) / width
                center_y = ((y1 + y2) / 2) / height
                box_width = (x2 - x1) / width
                box_height = (y2 - y1) / height
                label = (
                    f"{class_id} {center_x:.6f} {center_y:.6f} "
                    f"{box_width:.6f} {box_height:.6f}\n"
                )
                filename = f"{class_name}_{index:05d}{source_path.suffix.lower()}"
                shutil.copy2(
                    source_path,
                    dataset_folder / "images" / split / filename
                )
                (dataset_folder / "labels" / split / f"{Path(filename).stem}.txt").write_text(
                    label,
                    encoding="utf-8"
                )

    data_file = dataset_folder / "data.yaml"
    data_file.write_text(
        yaml.safe_dump({
            "path": str(dataset_folder.resolve()),
            "train": "images/train",
            "val": "images/val",
            "names": {0: "fertile", 1: "infertile"}
        }, sort_keys=False),
        encoding="utf-8"
    )
    return dataset_folder, data_file


def train_and_validate(recipe_folder, base_model, epochs, image_size):
    recipe_folder = Path(recipe_folder).resolve()
    run_folder = recipe_folder / "training_runs" / datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )
    run_folder.mkdir(parents=True, exist_ok=False)
    print(f"Preparing labeled data for {recipe_folder.name}...", flush=True)
    dataset_folder, data_file = prepare_dataset(recipe_folder, run_folder)
    print(f"Generated edge-box labels in {dataset_folder}", flush=True)

    model = YOLO(str(Path(base_model).resolve()))
    model.train(
        data=str(data_file),
        epochs=epochs,
        imgsz=image_size,
        project=str(run_folder / "training"),
        name="model",
        exist_ok=True,
        verbose=True
    )

    best_model_path = Path(model.trainer.best).resolve()
    if not best_model_path.is_file():
        raise FileNotFoundError(f"Training did not produce best.pt: {best_model_path}")

    print("Running validation on the held-out images...", flush=True)
    validation = YOLO(str(best_model_path)).val(
        data=str(data_file),
        imgsz=image_size,
        verbose=True
    )
    metrics = {
        "precision": float(validation.box.mp),
        "recall": float(validation.box.mr),
        "map50": float(validation.box.map50),
        "map50_95": float(validation.box.map)
    }
    print(
        "TRAIN_COMPLETE:" + json.dumps({
            "model_path": str(best_model_path),
            "metrics": metrics
        }),
        flush=True
    )
    return best_model_path, metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--recipe-folder", required=True)
    parser.add_argument("--base-model", required=True)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--image-size", type=int, default=640)
    args = parser.parse_args()

    try:
        train_and_validate(
            args.recipe_folder,
            args.base_model,
            args.epochs,
            args.image_size
        )
    except Exception as error:
        traceback.print_exc()
        print(f"TRAIN_ERROR:{error}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())