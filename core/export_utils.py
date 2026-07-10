from io import BytesIO
from PIL import Image


def image_to_png_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    image.save(buffer, format="PNG", optimize=True)
    buffer.seek(0)
    return buffer.getvalue()


def image_to_jpg_bytes(image: Image.Image, quality: int = 95) -> bytes:
    buffer = BytesIO()
    if image.mode != "RGB":
        image = image.convert("RGB")
    image.save(buffer, format="JPEG", quality=quality, optimize=True)
    buffer.seek(0)
    return buffer.getvalue()


def image_to_pdf_bytes(image: Image.Image, page_size: str = "A4", margin: int = 40) -> bytes:
    if image.mode != "RGB":
        image = image.convert("RGB")
    if page_size == "A3":
        page_width, page_height = 3508, 4961
    elif page_size == "Original":
        buffer = BytesIO()
        image.save(buffer, format="PDF", resolution=300.0)
        buffer.seek(0)
        return buffer.getvalue()
    else:
        page_width, page_height = 2480, 3508
    available_width = page_width - margin * 2
    available_height = page_height - margin * 2
    img_width, img_height = image.size
    scale = min(available_width / img_width, available_height / img_height)
    new_width = int(img_width * scale)
    new_height = int(img_height * scale)
    resized_image = image.resize((new_width, new_height), Image.LANCZOS)
    pdf_page = Image.new("RGB", (page_width, page_height), "white")
    x = (page_width - new_width) // 2
    y = (page_height - new_height) // 2
    pdf_page.paste(resized_image, (x, y))
    buffer = BytesIO()
    pdf_page.save(buffer, format="PDF", resolution=300.0)
    buffer.seek(0)
    return buffer.getvalue()
