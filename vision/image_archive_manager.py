# vision/image_archive_manager.py

import os
import cv2
import shutil

from datetime import datetime
from datetime import timedelta


class ImageArchiveManager:

    def __init__(self):

        self.root_folder = "captured"

        os.makedirs(
            self.root_folder,
            exist_ok=True
        )

    # ----------------------------------
    # Get Daily Folder
    # ----------------------------------
    def get_daily_folder(
            self,
            recipe_name,
            result_type
    ):

        date_folder = datetime.now().strftime(
            "%Y-%m-%d"
        )

        folder = os.path.join(
            self.root_folder,
            recipe_name,
            date_folder,
            result_type
        )

        os.makedirs(
            folder,
            exist_ok=True
        )

        return folder

    # ----------------------------------
    # Generate Filename
    # ----------------------------------
    def generate_filename(
            self,
            result,
            confidence=None
    ):

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        if confidence is not None:

            return (
                f"{timestamp}_"
                f"{result}_"
                f"{confidence:.1f}.jpg"
            )

        return f"{timestamp}_{result}.jpg"

    # ----------------------------------
    # Save PASS Image
    # ----------------------------------
    def save_pass_image(
            self,
            recipe_name,
            frame,
            confidence
    ):

        folder = self.get_daily_folder(
            recipe_name,
            "PASS"
        )

        filename = self.generate_filename(
            "PASS",
            confidence
        )

        filepath = os.path.join(
            folder,
            filename
        )

        cv2.imwrite(
            filepath,
            frame
        )

        return filepath

    # ----------------------------------
    # Save FAIL Image
    # ----------------------------------
    def save_fail_image(
            self,
            recipe_name,
            frame,
            confidence
    ):

        folder = self.get_daily_folder(
            recipe_name,
            "FAIL"
        )

        filename = self.generate_filename(
            "FAIL",
            confidence
        )

        filepath = os.path.join(
            folder,
            filename
        )

        cv2.imwrite(
            filepath,
            frame
        )

        return filepath

    # ----------------------------------
    # Save NO PART Image
    # ----------------------------------
    def save_no_part_image(
            self,
            recipe_name,
            frame
    ):

        folder = self.get_daily_folder(
            recipe_name,
            "NO_PART"
        )

        filename = self.generate_filename(
            "NO_PART"
        )

        filepath = os.path.join(
            folder,
            filename
        )

        cv2.imwrite(
            filepath,
            frame
        )

        return filepath

    # ----------------------------------
    # General Save
    # ----------------------------------
    def save_image(
            self,
            recipe_name,
            result,
            frame,
            confidence=None
    ):

        result = result.upper()

        if result == "PASS":

            return self.save_pass_image(
                recipe_name,
                frame,
                confidence
            )

        elif result == "FAIL":

            return self.save_fail_image(
                recipe_name,
                frame,
                confidence
            )

        elif result == "NO_PART":

            return self.save_no_part_image(
                recipe_name,
                frame
            )

        return None

    # ----------------------------------
    # Count Images
    # ----------------------------------
    def count_images(
            self,
            recipe_name
    ):

        recipe_folder = os.path.join(
            self.root_folder,
            recipe_name
        )

        total = 0

        for root, dirs, files in os.walk(
                recipe_folder
        ):

            total += len(
                [
                    file for file in files
                    if file.lower().endswith(
                        (
                            ".jpg",
                            ".jpeg",
                            ".png",
                            ".bmp"
                        )
                    )
                ]
            )

        return total

    # ----------------------------------
    # Get Folder Size
    # ----------------------------------
    def folder_size_mb(
            self,
            recipe_name
    ):

        total_size = 0

        recipe_folder = os.path.join(
            self.root_folder,
            recipe_name
        )

        if not os.path.exists(
                recipe_folder
        ):

            return 0

        for root, dirs, files in os.walk(
                recipe_folder
        ):

            for file in files:

                path = os.path.join(
                    root,
                    file
                )

                total_size += os.path.getsize(
                    path
                )

        return round(
            total_size /
            (1024 * 1024),
            2
        )

    # ----------------------------------
    # Cleanup Older Files
    # ----------------------------------
    def cleanup_old_images(
            self,
            retention_days=30
    ):

        cutoff_date = (
            datetime.now() -
            timedelta(days=retention_days)
        )

        deleted_count = 0

        for root, dirs, files in os.walk(
                self.root_folder
        ):

            for filename in files:

                filepath = os.path.join(
                    root,
                    filename
                )

                try:

                    modified_time = datetime.fromtimestamp(
                        os.path.getmtime(
                            filepath
                        )
                    )

                    if modified_time < cutoff_date:

                        os.remove(
                            filepath
                        )

                        deleted_count += 1

                except:

                    pass

        return deleted_count

    # ----------------------------------
    # Delete Entire Recipe Archive
    # ----------------------------------
    def clear_recipe_archive(
            self,
            recipe_name
    ):

        recipe_folder = os.path.join(
            self.root_folder,
            recipe_name
        )

        if os.path.exists(
                recipe_folder
        ):

            shutil.rmtree(
                recipe_folder
            )

            return True

        return False

    # ----------------------------------
    # Archive Summary
    # ----------------------------------
    def get_summary(
            self,
            recipe_name
    ):

        return {

            "recipe": recipe_name,

            "image_count":
                self.count_images(
                    recipe_name
                ),

            "folder_size_mb":
                self.folder_size_mb(
                    recipe_name
                )
        }


image_archive_manager = ImageArchiveManager()