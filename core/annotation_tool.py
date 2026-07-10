import re
from typing import List, Tuple

import cv2
import numpy as np
import pytesseract
from pytesseract import Output
from PIL import Image, ImageOps, ImageDraw, ImageFont


FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_image(uploaded_file) -> Image.Image:
    image = Image.open(uploaded_file)
    image = ImageOps.exif_transpose(image)
    return image.convert("RGB")


def pil_to_cv(image: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)


def cv_to_pil(image: np.ndarray) -> Image.Image:
    if len(image.shape) == 2:
        return Image.fromarray(image)
    return Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))


def resize_for_processing(image: Image.Image, max_width: int = 1800) -> Image.Image:
    width, height = image.size
    if width <= max_width:
        return image
    ratio = max_width / width
    return image.resize((max_width, int(height * ratio)), Image.LANCZOS)


def build_color_mask(cv_img: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)
    mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
    ranges = [
        ((0, 50, 40), (10, 255, 255)),
        ((160, 50, 40), (179, 255, 255)),
        ((35, 45, 40), (95, 255, 255)),
        ((95, 45, 40), (150, 255, 255)),
    ]
    for lo, hi in ranges:
        mask |= cv2.inRange(hsv, np.array(lo, np.uint8), np.array(hi, np.uint8))
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    return mask


def clean_text(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9./()\- ]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text.strip("-_.")


def should_keep_text(text: str, conf: float) -> bool:
    digits = sum(c.isdigit() for c in text)
    letters = sum(c.isalpha() for c in text)
    if digits >= 3:
        return True
    if letters >= 4 and conf >= 35:
        return True
    if digits >= 1 and conf >= 55:
        return True
    return False


def try_load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def auto_crop_border(image: Image.Image, padding: int = 18) -> Image.Image:
    cv_img = pil_to_cv(image)
    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
    _, threshold = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY_INV)
    coords = cv2.findNonZero(threshold)
    if coords is None:
        return image
    x, y, w, h = cv2.boundingRect(coords)
    x1 = max(0, x - padding)
    y1 = max(0, y - padding)
    x2 = min(image.width, x + w + padding)
    y2 = min(image.height, y + h + padding)
    return image.crop((x1, y1, x2, y2))


def detect_annotations(image: Image.Image):
    image = resize_for_processing(image)
    image = auto_crop_border(image)
    cv_img = pil_to_cv(image)
    color_mask = build_color_mask(cv_img)

    clean_bgr = cv2.inpaint(cv_img, color_mask, 3, cv2.INPAINT_TELEA)
    clean_base = cv_to_pil(clean_bgr)

    data = pytesseract.image_to_data(image, output_type=Output.DATAFRAME, config="--psm 11")
    data = data.dropna(subset=["text"])

    hsv = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)
    detections = []

    for _, row in data.iterrows():
        text = clean_text(str(row["text"]))
        if not text:
            continue
        conf = float(row["conf"]) if row["conf"] != -1 else -1
        x = int(row["left"])
        y = int(row["top"])
        w = int(row["width"])
        h = int(row["height"])
        if w < 6 or h < 6:
            continue

        sub_mask = color_mask[y:y+h, x:x+w]
        color_fraction = float((sub_mask > 0).mean()) if sub_mask.size else 0.0
        avg_sat = float(hsv[y:y+h, x:x+w, 1].mean()) if sub_mask.size else 0.0

        if not (color_fraction > 0.08 or avg_sat > 55):
            continue
        if not should_keep_text(text, conf):
            continue

        pad = 8
        x1 = max(0, x - pad)
        y1 = max(0, y - pad)
        x2 = min(image.width, x + w + pad)
        y2 = min(image.height, y + h + pad)
        snippet = image.crop((x1, y1, x2, y2))

        detections.append(
            {
                "bbox": [x, y, w, h],
                "text": text,
                "ocr_text": text,
                "confidence": max(conf, 0.0),
                "enabled": True,
                "snippet": snippet,
            }
        )

    detections = deduplicate_detections(detections)
    detections.sort(key=lambda d: (d["bbox"][1], d["bbox"][0]))
    return clean_base, detections


def boxes_close(a, b, pad=10):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw + pad < bx or bx + bw + pad < ax or ay + ah + pad < by or by + bh + pad < ay)


def deduplicate_detections(detections: List[dict]) -> List[dict]:
    out = []
    for det in detections:
        keep = True
        for existing in out:
            if boxes_close(det["bbox"], existing["bbox"], pad=5):
                ex_area = existing["bbox"][2] * existing["bbox"][3]
                dt_area = det["bbox"][2] * det["bbox"][3]
                # keep the better confidence / larger useful box
                if det["confidence"] > existing["confidence"] or dt_area > ex_area * 1.15:
                    existing.update(det)
                keep = False
                break
        if keep:
            out.append(det)
    return out


def get_numbered_preview(image: Image.Image, detections: List[dict]) -> Image.Image:
    canvas = image.copy()
    draw = ImageDraw.Draw(canvas)
    for idx, det in enumerate(detections, start=1):
        x, y, w, h = det["bbox"]
        draw.rectangle((x, y, x + w, y + h), outline=(255, 0, 0), width=2)
        font = try_load_font(max(14, int(h * 0.9)))
        draw.rectangle((x, max(0, y - 18), x + 24, y), fill=(255, 255, 255))
        draw.text((x + 2, max(0, y - 18)), str(idx), fill=(255, 0, 0), font=font)
    return canvas


def render_output(clean_base: Image.Image, detections: List[dict], font_scale: float = 1.0) -> Image.Image:
    canvas = clean_base.copy()
    draw = ImageDraw.Draw(canvas)
    for det in detections:
        if not det.get("enabled", True):
            continue
        text = (det.get("text") or "").strip()
        if not text:
            continue
        x, y, w, h = det["bbox"]
        font_size = max(12, int(h * 0.95 * font_scale))
        font = try_load_font(font_size)
        # white patch under text for readability
        bbox = draw.textbbox((x, y), text, font=font)
        patch_pad = 2
        px1 = max(0, bbox[0] - patch_pad)
        py1 = max(0, bbox[1] - patch_pad)
        px2 = min(canvas.width, bbox[2] + patch_pad)
        py2 = min(canvas.height, bbox[3] + patch_pad)
        draw.rectangle((px1, py1, px2, py2), fill=(255, 255, 255))
        draw.text((x, y), text, fill=(0, 0, 0), font=font)
    return canvas
