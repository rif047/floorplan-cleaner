import hashlib
from io import BytesIO

import streamlit as st
from PIL import Image

from core.annotation_tool import (
    load_image,
    detect_annotations,
    render_output,
    get_numbered_preview,
)
from core.export_utils import image_to_jpg_bytes, image_to_pdf_bytes

st.set_page_config(page_title="Handwriting to Clean Font", page_icon="📝", layout="wide")


def init_state():
    defaults = {
        "file_hash": None,
        "original_image": None,
        "clean_base_image": None,
        "preview_numbered": None,
        "detections": [],
        "final_image": None,
        "font_scale": 1.0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def process_file(uploaded_file):
    image = load_image(uploaded_file)
    clean_base, detections = detect_annotations(image)
    preview_numbered = get_numbered_preview(image, detections)
    final_image = render_output(clean_base, detections, font_scale=1.0)

    st.session_state.original_image = image
    st.session_state.clean_base_image = clean_base
    st.session_state.preview_numbered = preview_numbered
    st.session_state.detections = detections
    st.session_state.final_image = final_image
    st.session_state.font_scale = 1.0


init_state()

st.title("📝 Handwriting to Clean Font Draft Tool")
st.caption(
    "Upload original annotated plan → review detected text → correct if needed → generate clean typed output → download JPG or A4 PDF"
)

with st.sidebar:
    st.header("1. Upload")
    uploaded_file = st.file_uploader("Upload image", type=["jpg", "jpeg", "png"], label_visibility="collapsed")

    if uploaded_file is not None:
        file_hash = hashlib.md5(uploaded_file.getvalue()).hexdigest()
        if file_hash != st.session_state.file_hash:
            process_file(uploaded_file)
            st.session_state.file_hash = file_hash

    st.divider()
    st.header("2. Text Style")
    font_scale = st.slider("Font size", 0.7, 2.0, st.session_state.font_scale, 0.05)
    st.session_state.font_scale = font_scale

    if st.button("Generate Clean Output", use_container_width=True):
        st.session_state.final_image = render_output(
            st.session_state.clean_base_image,
            st.session_state.detections,
            font_scale=st.session_state.font_scale,
        )

    st.divider()
    st.header("3. Download")
    if st.session_state.final_image is not None:
        st.download_button(
            "⬇️ Download Image",
            data=image_to_jpg_bytes(st.session_state.final_image),
            file_name="clean_typed_floor_plan.jpg",
            mime="image/jpeg",
            use_container_width=True,
        )
        st.download_button(
            "⬇️ Download PDF",
            data=image_to_pdf_bytes(st.session_state.final_image),
            file_name="clean_typed_floor_plan.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
        st.caption("PDF is always exported in A4 size.")
    else:
        st.info("Upload an image first.")

if st.session_state.original_image is None:
    st.info("Please upload the original annotated image to start.")
    st.stop()

left, right = st.columns([2.1, 1.2], gap="large")

with left:
    st.subheader("Preview")
    tab1, tab2, tab3 = st.tabs(["Final Output", "Original + Detected Areas", "Clean Base"])

    with tab1:
        st.image(st.session_state.final_image, use_container_width=True)

    with tab2:
        st.image(st.session_state.preview_numbered, use_container_width=True)
        st.caption("Red boxes show detected handwritten/colored annotation text areas.")

    with tab3:
        st.image(st.session_state.clean_base_image, use_container_width=True)
        st.caption("This is the base image after removing the colored handwriting area, before adding clean typed text.")

with right:
    st.subheader("Detected Text Review")
    st.caption("Check the small crop image and correct the text if needed. Uncheck items you do not want to place.")

    if not st.session_state.detections:
        st.warning("No annotation text was detected. Try another original image.")
    else:
        with st.form("detections_form"):
            for i, det in enumerate(st.session_state.detections):
                with st.container(border=True):
                    c1, c2 = st.columns([1, 2])
                    with c1:
                        st.image(det["snippet"], use_container_width=True)
                    with c2:
                        det["enabled"] = st.checkbox(
                            f"Use item {i+1}",
                            value=det.get("enabled", True),
                            key=f"enabled_{i}",
                        )
                        det["text"] = st.text_input(
                            f"Text {i+1}",
                            value=det.get("text", ""),
                            key=f"text_{i}",
                        )
                        st.caption(f"Detected: {det.get('ocr_text','')} | Confidence: {det.get('confidence', 0):.0f}%")
            submitted = st.form_submit_button("Save Text Changes & Regenerate", use_container_width=True)
            if submitted:
                st.session_state.final_image = render_output(
                    st.session_state.clean_base_image,
                    st.session_state.detections,
                    font_scale=st.session_state.font_scale,
                )
                st.success("Output regenerated.")
