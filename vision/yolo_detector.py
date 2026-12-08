from pathlib import Path
from threading import Lock

from ultralytics import YOLO

from app_paths import APP_ROOT
from recipe_manager import recipe_manager


class YOLODetector:

    def __init__(self):

        self.model_path = APP_ROOT / "YOLOv8-Eggs-Fertile-And-Infertile-main" / "best.pt"
        self.model = None
        self._loaded_model_path = None
        self._model_lock = Lock()

    def _load_model(self, recipe_name):

        model_path = Path(
            recipe_manager.get_recipe_model_path(recipe_name)
        ).resolve()

        if self.model is not None and self._loaded_model_path == model_path:
            return

        if not model_path.is_file():
            raise FileNotFoundError(
                f"YOLO model not found: {model_path}"
            )

        self.model = YOLO(str(model_path))
        labels = self.model.names.values() if isinstance(
            self.model.names,
            dict
        ) else self.model.names
        normalized_labels = {
            self._normalize_label(label)
            for label in labels
        }

        if not any("fertile" in label for label in normalized_labels):
            raise ValueError("YOLO model is missing the fertile class")

        if not any("infertile" in label for label in normalized_labels):
            raise ValueError("YOLO model is missing the infertile class")
        self._loaded_model_path = model_path

    @staticmethod
    def _normalize_label(label):

        return str(label).strip().casefold().replace("_", " ").replace("-", " ")

    @staticmethod
    def _class_outcome(label):

        normalized_label = YOLODetector._normalize_label(label)

        if "infertile" in normalized_label:
            return "PASS"

        if "fertile" in normalized_label:
            return "FAIL"

        raise ValueError(f"Unsupported YOLO class: {label}")

    @staticmethod
    def _crop_roi(frame, roi):

        if frame is None or getattr(frame, "size", 0) == 0:
            return None, 0, 0

        image_height, image_width = frame.shape[:2]
        x = max(0, min(image_width, int(roi.get("x", 0))))
        y = max(0, min(image_height, int(roi.get("y", 0))))
        width = min(
            max(0, int(roi.get("width", image_width))),
            image_width - x
        )
        height = min(
            max(0, int(roi.get("height", image_height))),
            image_height - y
        )

        if width == 0 or height == 0:
            return None, x, y

        return frame[y:y + height, x:x + width], x, y

    def full_inspection(self, recipe_name, frame, roi, min_confidence=0):

        roi_image, offset_x, offset_y = self._crop_roi(frame, roi or {})
        if roi_image is None:
            return self._empty_result("NO_PART")

        confidence_threshold = max(
            0.0,
            min(1.0, float(min_confidence) / 100)
        )

        with self._model_lock:
            self._load_model(recipe_name)
            prediction = self.model.predict(
                source=roi_image,
                conf=confidence_threshold,
                verbose=False
            )[0]
            detections = self._read_detections(
                prediction,
                offset_x,
                offset_y
            )

        if not detections:
            return self._empty_result("NO_PART")

        fail_score = max(
            (item["confidence"] for item in detections if item["result"] == "FAIL"),
            default=0.0
        )
        pass_score = max(
            (item["confidence"] for item in detections if item["result"] == "PASS"),
            default=0.0
        )
        outcome = "FAIL" if fail_score else "PASS"
        confidence = fail_score if outcome == "FAIL" else pass_score
        class_name = "fertile" if outcome == "FAIL" else "infertile"

        return {
            "result": outcome,
            "confidence": round(confidence, 2),
            "pass_score": round(pass_score, 2),
            "fail_score": round(fail_score, 2),
            "pass_master": None,
            "fail_master": None,
            "class_name": class_name,
            "detections": detections
        }

    def _read_detections(self, prediction, offset_x, offset_y):

        detections = []
        names = prediction.names

        if prediction.boxes is None:
            return detections

        for box in prediction.boxes:
            class_id = int(box.cls.item())
            label = names[class_id]
            outcome = self._class_outcome(label)
            confidence = float(box.conf.item()) * 100
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            detections.append({
                "class_name": str(label),
                "result": outcome,
                "confidence": confidence,
                "bbox": [
                    int(x1) + offset_x,
                    int(y1) + offset_y,
                    int(x2) + offset_x,
                    int(y2) + offset_y
                ]
            })

        return detections

    @staticmethod
    def _empty_result(outcome):

        return {
            "result": outcome,
            "confidence": 0,
            "pass_score": 0,
            "fail_score": 0,
            "pass_master": None,
            "fail_master": None,
            "class_name": None,
            "detections": []
        }


yolo_detector = YOLODetector()