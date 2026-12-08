# vision/master_image_manager.py

import os
import cv2
import glob

from datetime import datetime

from recipe_manager import recipe_manager


class MasterImageManager:

    def __init__(self):

        pass

    # -----------------------------------
    # Save PASS Master
    # -----------------------------------
    def save_pass_image(
            self,
            recipe_name,
            frame
    ):

        folder = recipe_manager.get_pass_folder(
            recipe_name
        )

        os.makedirs(
            folder,
            exist_ok=True
        )

        filename = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f.jpg"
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

    # -----------------------------------
    # Save FAIL Master
    # -----------------------------------
    def save_fail_image(
            self,
            recipe_name,
            frame
    ):

        folder = recipe_manager.get_fail_folder(
            recipe_name
        )

        os.makedirs(
            folder,
            exist_ok=True
        )

        filename = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f.jpg"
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

    # -----------------------------------
    # List PASS Images
    # -----------------------------------
    def get_pass_images(
            self,
            recipe_name
    ):

        folder = recipe_manager.get_pass_folder(
            recipe_name
        )

        extensions = (
            "*.jpg",
            "*.jpeg",
            "*.png",
            "*.bmp"
        )

        image_list = []

        for ext in extensions:

            image_list.extend(
                glob.glob(
                    os.path.join(
                        folder,
                        ext
                    )
                )
            )

        image_list.sort()

        return image_list

    # -----------------------------------
    # List FAIL Images
    # -----------------------------------
    def get_fail_images(
            self,
            recipe_name
    ):

        folder = recipe_manager.get_fail_folder(
            recipe_name
        )

        extensions = (
            "*.jpg",
            "*.jpeg",
            "*.png",
            "*.bmp"
        )

        image_list = []

        for ext in extensions:

            image_list.extend(
                glob.glob(
                    os.path.join(
                        folder,
                        ext
                    )
                )
            )

        image_list.sort()

        return image_list

    # -----------------------------------
    # Count PASS Images
    # -----------------------------------
    def count_pass_images(
            self,
            recipe_name
    ):

        return len(
            self.get_pass_images(
                recipe_name
            )
        )

    # -----------------------------------
    # Count FAIL Images
    # -----------------------------------
    def count_fail_images(
            self,
            recipe_name
    ):

        return len(
            self.get_fail_images(
                recipe_name
            )
        )

    # -----------------------------------
    # Delete Image
    # -----------------------------------
    def delete_image(
            self,
            filepath
    ):

        if os.path.exists(
                filepath
        ):

            os.remove(
                filepath
            )

            return True

        return False

    # -----------------------------------
    # Delete All PASS Images
    # -----------------------------------
    def clear_pass_images(
            self,
            recipe_name
    ):

        images = self.get_pass_images(
            recipe_name
        )

        for image in images:

            try:

                os.remove(
                    image
                )

            except:

                pass

    # -----------------------------------
    # Delete All FAIL Images
    # -----------------------------------
    def clear_fail_images(
            self,
            recipe_name
    ):

        images = self.get_fail_images(
            recipe_name
        )

        for image in images:

            try:

                os.remove(
                    image
                )

            except:

                pass

    # -----------------------------------
    # Load Image
    # -----------------------------------
    def load_image(
            self,
            filepath
    ):

        if not os.path.exists(
                filepath
        ):

            return None

        return cv2.imread(
            filepath
        )

    # -----------------------------------
    # Create Thumbnail
    # -----------------------------------
    def create_thumbnail(
            self,
            image_path,
            width=200,
            height=200
    ):

        image = cv2.imread(
            image_path
        )

        if image is None:

            return None

        thumb = cv2.resize(
            image,
            (
                width,
                height
            )
        )

        return thumb

    # -----------------------------------
    # Verify Recipe
    # -----------------------------------
    def verify_recipe(
            self,
            recipe_name
    ):

        pass_count = self.count_pass_images(
            recipe_name
        )

        fail_count = self.count_fail_images(
            recipe_name
        )

        return {

            "pass_count": pass_count,
            "fail_count": fail_count,
            "valid": (
                pass_count > 0 and
                fail_count > 0
            )
        }

    # -----------------------------------
    # Export Summary
    # -----------------------------------
    def recipe_summary(
            self,
            recipe_name
    ):

        return {

            "recipe": recipe_name,

            "pass_images":
                self.count_pass_images(
                    recipe_name
                ),

            "fail_images":
                self.count_fail_images(
                    recipe_name
                )
        }


master_image_manager = MasterImageManager()