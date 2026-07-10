import cv2
import numpy as np
from PIL import Image, ImageOps, ImageEnhance


def pil_to_cv(image: Image.Image) -> np.ndarray:
    image = image.convert("RGB")
    return cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)


def cv_to_pil(image: np.ndarray) -> Image.Image:
    if len(image.shape) == 2:
        return Image.fromarray(image)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return Image.fromarray(image)


def load_image(uploaded_file) -> Image.Image:
    image = Image.open(uploaded_file)
    image = ImageOps.exif_transpose(image)
    return image.convert("RGB")


def resize_for_processing(image: Image.Image, max_width: int = 1800) -> Image.Image:
    width, height = image.size
    if width <= max_width:
        return image
    ratio = max_width / width
    return image.resize((max_width, int(height * ratio)), Image.LANCZOS)


def auto_crop_border(image: Image.Image, padding: int = 16) -> Image.Image:
    cv_img = pil_to_cv(image)
    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
    _, threshold = cv2.threshold(gray, 248, 255, cv2.THRESH_BINARY_INV)
    coords = cv2.findNonZero(threshold)
    if coords is None:
        return image
    x, y, w, h = cv2.boundingRect(coords)
    x = max(x - padding, 0)
    y = max(y - padding, 0)
    x2 = min(x + w + padding * 2, image.size[0])
    y2 = min(y + h + padding * 2, image.size[1])
    return image.crop((x, y, x2, y2))


def _remove_huge_components(mask: np.ndarray, max_area_ratio: float = 0.025) -> np.ndarray:
    """Protect the drawing from accidental huge masks."""
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    h, w = mask.shape[:2]
    max_area = h * w * max_area_ratio
    safe = np.zeros_like(mask)
    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]
        if 6 <= area <= max_area:
            safe[labels == i] = 255
    return safe


def colored_markup_mask(image: Image.Image) -> np.ndarray:
    """
    Detect strong colored handwritten markups, but do not treat beige/yellow paper
    background as markup.
    """
    cv_img = pil_to_cv(image)
    hsv = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)

    # Red / pink / magenta
    red1 = cv2.inRange(hsv, np.array([0, 70, 70]), np.array([12, 255, 255]))
    red2 = cv2.inRange(hsv, np.array([165, 55, 65]), np.array([179, 255, 255]))

    # Green annotations
    green = cv2.inRange(hsv, np.array([38, 55, 55]), np.array([92, 255, 255]))

    # Blue / cyan / purple annotations
    blue_purple = cv2.inRange(hsv, np.array([92, 45, 45]), np.array([164, 255, 255]))

    mask = cv2.bitwise_or(red1, red2)
    mask = cv2.bitwise_or(mask, green)
    mask = cv2.bitwise_or(mask, blue_purple)

    # Extra safety: keep black/gray plan lines untouched.
    value = hsv[:, :, 2]
    saturation = hsv[:, :, 1]
    mask[value < 55] = 0
    mask[saturation < 45] = 0

    # Avoid deleting broad background regions.
    mask = _remove_huge_components(mask, max_area_ratio=0.03)

    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
    mask = cv2.dilate(mask, kernel, iterations=1)
    return mask


def remove_colored_markups(image: Image.Image) -> Image.Image:
    cv_img = pil_to_cv(image)
    mask = colored_markup_mask(image)
    if cv2.countNonZero(mask) == 0:
        return image
    cleaned = cv2.inpaint(cv_img, mask, 3, cv2.INPAINT_TELEA)
    return cv_to_pil(cleaned)


def mild_enhance(image: Image.Image) -> Image.Image:
    # Mild enhancement only. This preserves the drawing and avoids destructive output.
    image = ImageEnhance.Brightness(image).enhance(1.03)
    image = ImageEnhance.Contrast(image).enhance(1.10)
    image = ImageEnhance.Sharpness(image).enhance(1.12)
    return image


def grayscale(image: Image.Image) -> Image.Image:
    return image.convert("L")


def black_white(image: Image.Image, threshold_value: int = 185, method: str = "adaptive") -> Image.Image:
    gray = image.convert("L")
    arr = np.array(gray)
    if method == "manual":
        _, out = cv2.threshold(arr, threshold_value, 255, cv2.THRESH_BINARY)
    else:
        out = cv2.adaptiveThreshold(
            arr,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            51,
            10,
        )
    return Image.fromarray(out)


def apply_manual_adjustments(
    image: Image.Image,
    brightness: float = 1.0,
    contrast: float = 1.0,
    sharpness: float = 1.0,
    threshold_value: int = 185,
    output_mode: str = "color",
) -> Image.Image:
    adjusted = image.copy()
    adjusted = ImageEnhance.Brightness(adjusted).enhance(brightness)
    adjusted = ImageEnhance.Contrast(adjusted).enhance(contrast)
    adjusted = ImageEnhance.Sharpness(adjusted).enhance(sharpness)
    if output_mode == "grayscale":
        return grayscale(adjusted)
    if output_mode == "black_white":
        return black_white(adjusted, threshold_value=threshold_value, method="manual")
    return adjusted


def auto_process_image(image: Image.Image, remove_markups: bool = True) -> dict:
    original = image.copy()
    resized = resize_for_processing(original)
    cropped = auto_crop_border(resized)

    if remove_markups:
        markup_removed = remove_colored_markups(cropped)
    else:
        markup_removed = cropped

    enhanced_original = mild_enhance(cropped)
    clean_readable = mild_enhance(markup_removed)
    gray = grayscale(clean_readable)
    bw = black_white(clean_readable)

    return {
        "original": original,
        "cropped": cropped,
        "markup_removed": markup_removed,
        "enhanced_original": enhanced_original,
        "clean_readable": clean_readable,
        "grayscale": gray,
        "black_white": bw,
        "final": clean_readable,
    }
