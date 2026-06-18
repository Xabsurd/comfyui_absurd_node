import math
import os

import numpy as np
import torch
from PIL import Image, ImageOps


ASPECT_RATIO_PRESETS = {
    "Custom": None,
    "1:1 (Square)": (1, 1),
    "4:3 (Landscape)": (4, 3),
    "3:4 (Portrait)": (3, 4),
    "3:2 (Landscape)": (3, 2),
    "2:3 (Portrait)": (2, 3),
    "16:9 (Landscape)": (16, 9),
    "9:16 (Portrait)": (9, 16),
    "21:9 (Wide)": (21, 9),
    "9:21 (Tall)": (9, 21),
}

IMAGE_EXTENSIONS = {
    ".avif",
    ".bmp",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
}


def list_image_files(directory):
    if not directory:
        return []

    expanded_dir = os.path.abspath(os.path.expanduser(directory))
    if not os.path.isdir(expanded_dir):
        return []

    files = []
    for name in os.listdir(expanded_dir):
        path = os.path.join(expanded_dir, name)
        if os.path.isfile(path) and os.path.splitext(name)[1].lower() in IMAGE_EXTENSIONS:
            files.append(path)

    return sorted(files, key=lambda path: os.path.basename(path).lower())


def load_image_tensor(path):
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img)
        img = img.convert("RGB")
        width, height = img.size
        image = np.array(img).astype(np.float32) / 255.0

    try:
        import comfy.model_management

        dtype = comfy.model_management.intermediate_dtype()
        device = comfy.model_management.intermediate_device()
    except Exception:
        dtype = torch.float32
        device = "cpu"

    tensor = torch.from_numpy(image)[None,].to(device=device, dtype=dtype)

    return tensor, width, height

class SmartResolutionCalculator:
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                # 常用的基准分辨率（总像素面积）
                "base_resolution": (["512x512 (SD 1.5)", 
                                     "768x768 (SD 2.0)", 
                                     "1024x1024 (SDXL)", 
                                     "1280x1280", 
                                     "1440x1440 (1080p)", 
                                     "1536x1536",
                                     "2048x2048"], {"default": "1024x1024 (SDXL)"}),
                # 常用比例下拉框；Custom 时使用下面的手动比例
                "aspect_ratio": (list(ASPECT_RATIO_PRESETS.keys()), {"default": "16:9 (Landscape)"}),
                # 宽度比例
                "ratio_width": ("INT", {"default": 16, "min": 1, "max": 9999}),
                # 高度比例
                "ratio_height": ("INT", {"default": 9, "min": 1, "max": 9999}),
                # 一键翻转比例
                "swap_dimensions": ("BOOLEAN", {"default": False, "label_on": "Yes (Reverse)", "label_off": "No"}),
                # 格式化倍数（对齐）
                "alignment": (["8", "16", "32", "64"], {"default": "64"}),
            }
        }

    RETURN_TYPES = ("INT", "INT")
    RETURN_NAMES = ("width", "height")
    FUNCTION = "calculate_resolution"
    CATEGORY = "utils/image"

    def calculate_resolution(self, base_resolution, aspect_ratio, ratio_width, ratio_height, swap_dimensions, alignment):
        # 1. 解析基准面积
        # 提取 "1024x1024" 这部分并计算总面积
        res_str = base_resolution.split()[0]
        base_w, base_h = map(int, res_str.split('x'))
        target_area = base_w * base_h

        preset_ratio = ASPECT_RATIO_PRESETS.get(aspect_ratio)
        if preset_ratio is not None:
            ratio_width, ratio_height = preset_ratio

        # 2. 一键翻转比例判断
        if swap_dimensions:
            ratio_width, ratio_height = ratio_height, ratio_width

        # 3. 计算原始长宽 (保持面积不变的情况下应用比例)
        # 数学推导: W * H = Area, W / H = ratio_width / ratio_height
        aspect_ratio = ratio_width / ratio_height
        
        raw_height = math.sqrt(target_area / aspect_ratio)
        raw_width = raw_height * aspect_ratio

        # 4. 按照指定的倍数(8/16/32/64)格式化对齐
        align_val = int(alignment)
        
        def align_dimension(val, step):
            # 四舍五入到最近的倍数
            return int(round(val / step) * step)
            
        final_width = align_dimension(raw_width, align_val)
        final_height = align_dimension(raw_height, align_val)

        return (final_width, final_height)



class DirectoryImageSliceLoader:
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "directory": ("STRING", {"default": "", "multiline": False}),
                "start_index": ("INT", {"default": 0, "min": 0, "max": 999999999}),
                "count": ("INT", {"default": 1, "min": 1, "max": 999999}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "INT", "INT", "INT", "INT")
    RETURN_NAMES = ("images", "filenames", "stems", "indices", "widths", "heights", "total_count")
    OUTPUT_IS_LIST = (True, True, True, True, True, True, False)
    FUNCTION = "load_images"
    CATEGORY = "utils/image"

    def load_images(self, directory, start_index, count):
        files = list_image_files(directory)
        total_count = len(files)
        selected_files = files[start_index:start_index + count]

        if not selected_files:
            raise ValueError(
                f"No images selected from directory '{directory}'. "
                f"Found {total_count} image(s), start_index={start_index}, count={count}."
            )

        images = []
        filenames = []
        stems = []
        indices = []
        widths = []
        heights = []

        for index, path in enumerate(selected_files, start=start_index):
            image, width, height = load_image_tensor(path)
            filename = os.path.basename(path)
            stem = os.path.splitext(filename)[0]

            images.append(image)
            filenames.append(filename)
            stems.append(stem)
            indices.append(index)
            widths.append(width)
            heights.append(height)

        return (images, filenames, stems, indices, widths, heights, total_count)

    @classmethod
    def IS_CHANGED(s, directory, start_index, count):
        files = list_image_files(directory)
        selected_files = files[start_index:start_index + count]
        parts = [os.path.abspath(os.path.expanduser(directory)), str(start_index), str(count), str(len(files))]

        for path in selected_files:
            try:
                stat = os.stat(path)
            except OSError:
                parts.append(f"{path}:missing")
            else:
                parts.append(f"{path}:{stat.st_mtime_ns}:{stat.st_size}")

        return "|".join(parts)

    @classmethod
    def VALIDATE_INPUTS(s, directory, start_index, count):
        expanded_dir = os.path.abspath(os.path.expanduser(directory))
        if not os.path.isdir(expanded_dir):
            return f"Invalid directory: {directory}"

        if len(list_image_files(directory)) == 0:
            return f"No supported image files found in directory: {directory}"

        return True


# 注册节点类
NODE_CLASS_MAPPINGS = {
    "SmartResolutionCalculator": SmartResolutionCalculator,
    "DirectoryImageSliceLoader": DirectoryImageSliceLoader,
}

# 注册节点UI显示名称
NODE_DISPLAY_NAME_MAPPINGS = {
    "SmartResolutionCalculator": "📐 Smart Resolution Calculator",
    "DirectoryImageSliceLoader": "🖼️ Directory Image Slice Loader",
}

WEB_DIRECTORY = "./js"
__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
