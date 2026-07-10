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
    image = image.convert("RGB")
    return image


def resize_for_processing(image: Image.Image, max_width: int = 2200) -> Image.Image:
    width, height = image.size
    if width <= max_width:
        return image
    ratio = max_width / width
    new_height = int(height * ratio)
    return image.resize((max_width, new_height), Image.LANCZOS)


def auto_crop_border(image: Image.Image, padding: int = 20) -> Image.Image:
    cv_img = pil_to_cv(image)
    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
    _, threshold = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY_INV)
    coords = cv2.findNonZero(threshold)
    if coords is None:
        return image
    x, y, w, h = cv2.boundingRect(coords)
    x = max(x - padding, 0)
    y = max(y - padding, 0)
    x2 = min(x + w + padding * 2, image.size[0])
    y2 = min(y + h + padding * 2, image.size[1])
    return image.crop((x, y, x2, y2))


def auto_brightness_contrast(image: Image.Image) -> Image.Image:
    cv_img = pil_to_cv(image)
    lab = cv2.cvtColor(cv_img, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced_l = clahe.apply(l_channel)
    merged = cv2.merge((enhanced_l, a_channel, b_channel))
    enhanced = cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
    return cv_to_pil(enhanced)


def reduce_noise(image: Image.Image, strength: int = 7) -> Image.Image:
    cv_img = pil_to_cv(image)
    denoised = cv2.fastNlMeansDenoisingColored(cv_img, None, strength, strength, 7, 21)
    return cv_to_pil(denoised)


def sharpen_image(image: Image.Image, strength: float = 1.4) -> Image.Image:
    enhancer = ImageEnhance.Sharpness(image)
    return enhancer.enhance(strength)


def convert_to_grayscale(image: Image.Image) -> Image.Image:
    return image.convert("L")


def create_black_white(image: Image.Image, threshold_value: int = 180, method: str = "adaptive") -> Image.Image:
    gray = image.convert("L")
    gray_np = np.array(gray)
    if method == "manual":
        _, bw = cv2.threshold(gray_np, threshold_value, 255, cv2.THRESH_BINARY)
    else:
        bw = cv2.adaptiveThreshold(
            gray_np,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            35,
            11,
        )
    return Image.fromarray(bw)


def enhance_lines(image: Image.Image) -> Image.Image:
    gray = image.convert("L")
    img_np = np.array(gray)
    kernel = np.ones((2, 2), np.uint8)
    processed = cv2.morphologyEx(img_np, cv2.MORPH_CLOSE, kernel, iterations=1)
    return Image.fromarray(processed)


def apply_manual_adjustments(
    image: Image.Image,
    brightness: float = 1.0,
    contrast: float = 1.0,
    sharpness: float = 1.0,
    threshold_value: int = 180,
    output_mode: str = "enhanced",
) -> Image.Image:
    adjusted = image.copy()
    adjusted = ImageEnhance.Brightness(adjusted).enhance(brightness)
    adjusted = ImageEnhance.Contrast(adjusted).enhance(contrast)
    adjusted = ImageEnhance.Sharpness(adjusted).enhance(sharpness)
    if output_mode == "grayscale":
        return adjusted.convert("L")
    if output_mode == "black_white":
        return create_black_white(adjusted, threshold_value=threshold_value, method="manual")
    return adjusted


def auto_process_image(image: Image.Image) -> dict:
    original = image.copy()
    resized = resize_for_processing(original)
    cropped = auto_crop_border(resized)
    enhanced = auto_brightness_contrast(cropped)
    denoised = reduce_noise(enhanced)
    sharpened = sharpen_image(denoised, strength=1.5)
    grayscale = convert_to_grayscale(sharpened)
    line_enhanced = enhance_lines(grayscale)
    black_white = create_black_white(line_enhanced)
    return {
        "original": original,
        "cropped": cropped,
        "enhanced": enhanced,
        "sharpened": sharpened,
        "grayscale": grayscale,
        "black_white": black_white,
        "final": black_white,
    }
