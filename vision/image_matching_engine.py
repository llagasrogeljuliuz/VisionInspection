# vision/image_matching_engine.py

import cv2
import numpy as np

from vision.master_image_manager import (
    master_image_manager
)


class ImageMatchingEngine:

    def __init__(self):

        self.sift = cv2.SIFT_create(
            nfeatures=2000
        )

        self.matcher = cv2.BFMatcher(
            cv2.NORM_L2
        )

    # ------------------------------------
    # ROI Crop
    # ------------------------------------
    def crop_roi(
            self,
            image,
            roi,
            reference_size=None
    ):

        if image is None or image.size == 0:

            return None

        scale_x = 1
        scale_y = 1

        if reference_size is not None:
            reference_width, reference_height = reference_size
            scale_x = image.shape[1] / max(1, reference_width)
            scale_y = image.shape[0] / max(1, reference_height)

        x = int(roi.get("x", 0) * scale_x)
        y = int(roi.get("y", 0) * scale_y)
        w = int(roi.get("width", image.shape[1]) * scale_x)
        h = int(roi.get("height", image.shape[0]) * scale_y)

        x = max(0, x)
        y = max(0, y)

        w = min(w, image.shape[1] - x)
        h = min(h, image.shape[0] - y)

        if w <= 0 or h <= 0:
            return None

        cropped = image[
            y:y+h,
            x:x+w
        ]

        if cropped.size == 0:

            return None

        return cropped

    # ------------------------------------
    # Convert to Gray
    # ------------------------------------
    def to_gray(
            self,
            image
    ):

        if len(image.shape) == 3:

            return cv2.cvtColor(
                image,
                cv2.COLOR_BGR2GRAY
            )

        return image

    # ------------------------------------
    # Match Two Images
    # ------------------------------------
    def compare_images(
            self,
            image1,
            image2
    ):

        try:

            img1 = self.to_gray(
                image1
            )

            img2 = self.to_gray(
                image2
            )

            kp1, des1 = self.sift.detectAndCompute(
                img1,
                None
            )

            kp2, des2 = self.sift.detectAndCompute(
                img2,
                None
            )

            if des1 is None or des2 is None:
                return 0

            if len(des1) < 2 or len(des2) < 2:
                return 0

            matches = self.matcher.knnMatch(
                des1,
                des2,
                k=2
            )

            good_matches = []

            for neighbors in matches:
                if len(neighbors) == 2:
                    best_match, second_match = neighbors
                    if best_match.distance < 0.75 * second_match.distance:
                        good_matches.append(best_match)

            confidence = (
                len(good_matches)
                /
                max(
                    len(kp1),
                    len(kp2)
                )
            ) * 100

            confidence = min(
                confidence,
                100
            )

            return confidence

        except Exception as e:

            print(e)

            return 0

    # ------------------------------------
    # Compare Against Multiple Masters
    # ------------------------------------
    def compare_against_folder(
            self,
            image,
            image_list,
            roi,
            reference_size
    ):

        best_score = 0
        best_image = None

        for image_path in image_list:

            master = cv2.imread(
                image_path
            )

            if master is None:

                continue

            master_roi = self.crop_roi(
                master,
                roi,
                reference_size
            )

            if master_roi is None:
                continue

            score = self.compare_images(
                image,
                master_roi
            )

            if score > best_score:

                best_score = score

                best_image = image_path

        return {

            "score": best_score,
            "master": best_image
        }

    # ------------------------------------
    # Main Inspection
    # ------------------------------------
    def inspect(
            self,
            recipe_name,
            frame,
            roi,
            min_confidence=0
    ):

        roi_image = self.crop_roi(
            frame,
            roi
        )

        if roi_image is None:
            return {
                "result": "FAIL",
                "confidence": 0,
                "pass_score": 0,
                "fail_score": 0,
                "pass_master": None,
                "fail_master": None
            }

        reference_size = (frame.shape[1], frame.shape[0])

        pass_images = (
            master_image_manager
            .get_pass_images(
                recipe_name
            )
        )

        fail_images = (
            master_image_manager
            .get_fail_images(
                recipe_name
            )
        )

        pass_result = (
            self.compare_against_folder(
                roi_image,
                pass_images,
                roi,
                reference_size
            )
        )

        fail_result = (
            self.compare_against_folder(
                roi_image,
                fail_images,
                roi,
                reference_size
            )
        )

        pass_score = pass_result[
            "score"
        ]

        fail_score = fail_result[
            "score"
        ]

        result = "FAIL"

        confidence = 0

        if pass_score > fail_score and pass_score >= min_confidence:

            result = "PASS"

            confidence = pass_score

        else:

            result = "FAIL"

            confidence = max(
                pass_score,
                fail_score
            )

        return {

            "result": result,

            "confidence": round(
                confidence,
                2
            ),

            "pass_score": round(
                pass_score,
                2
            ),

            "fail_score": round(
                fail_score,
                2
            ),

            "pass_master":
                pass_result["master"],

            "fail_master":
                fail_result["master"]
        }

    # ------------------------------------
    # Presence Detection
    # ------------------------------------
    def part_present(
            self,
            image,
            threshold=15
    ):

        gray = self.to_gray(
            image
        )

        mean_value = np.mean(
            gray
        )

        return mean_value > threshold

    # ------------------------------------
    # Full Inspection
    # ------------------------------------
    def full_inspection(
            self,
            recipe_name,
            frame,
            roi,
            min_confidence=0
    ):

        roi_image = self.crop_roi(
            frame,
            roi
        )

        if roi_image is None or not self.part_present(
                roi_image
        ):

            return {

                "result": "NO_PART",

                "confidence": 0,

                "pass_score": 0,

                "fail_score": 0
            }

        return self.inspect(
            recipe_name,
            frame,
            roi,
            min_confidence
        )


image_matching_engine = (
    ImageMatchingEngine()
)