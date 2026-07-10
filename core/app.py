import hashlib
import streamlit as st

from core.image_processor import (
    load_image,
    auto_process_image,
    apply_manual_adjustments,
)
from core.export_utils import image_to_jpg_bytes, image_to_pdf_bytes

st.set_page_config(
    page_title="Floor Plan Cleaner",
    page_icon="🏠",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.2rem; padding-bottom: 1.2rem;}
    div[data-testid="stImage"] img {max-height: 72vh; object-fit: contain;}
    .stDownloadButton button {height: 3rem; font-weight: 700;}
    </style>
    """,
    unsafe_allow_html=True,
)


def init_session_state():
    defaults = {
        "uploaded_image": None,
        "processed_images": None,
        "final_image": None,
        "uploaded_file_hash": None,
        "selected_version": "Clean Readable",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def process_uploaded_image(uploaded_file, remove_markups=True):
    image = load_image(uploaded_file)
    processed = auto_process_image(image, remove_markups=remove_markups)
    st.session_state.uploaded_image = image
    st.session_state.processed_images = processed
    st.session_state.final_image = processed["final"]


def version_key(label):
    return {
        "Clean Readable": "clean_readable",
        "Markup Removed": "markup_removed",
        "Original Enhanced": "enhanced_original",
        "Black & White": "black_white",
        "Grayscale": "grayscale",
        "Cropped Original": "cropped",
    }[label]


init_session_state()

st.title("🏠 Floor Plan Cleaner")
st.caption("Upload → auto clean → preview → optional quick edit → download JPG or A4 PDF")

with st.sidebar:
    st.header("1. Upload")
    remove_markups = st.toggle(
        "Remove colored handwriting/markups",
        value=True,
        help="Safe removal for red, green, blue and purple markups. Yellow/beige background is preserved.",
    )

    uploaded_file = st.file_uploader(
        "Upload image",
        type=["jpg", "jpeg", "png"],
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        current_hash = hashlib.md5(file_bytes + str(remove_markups).encode()).hexdigest()
        if current_hash != st.session_state.uploaded_file_hash:
            process_uploaded_image(uploaded_file, remove_markups=remove_markups)
            st.session_state.uploaded_file_hash = current_hash
            st.session_state.selected_version = "Clean Readable"

    st.divider()

    if st.session_state.processed_images is not None:
        st.header("2. Output")
        label = st.radio(
            "Choose version",
            [
                "Clean Readable",
                "Markup Removed",
                "Original Enhanced",
                "Black & White",
                "Grayscale",
                "Cropped Original",
            ],
            index=[
                "Clean Readable",
                "Markup Removed",
                "Original Enhanced",
                "Black & White",
                "Grayscale",
                "Cropped Original",
            ].index(st.session_state.selected_version),
            help="Clean Readable is recommended. Black & White is optional and more aggressive.",
        )

        if label != st.session_state.selected_version:
            st.session_state.selected_version = label
            st.session_state.final_image = st.session_state.processed_images[version_key(label)]

        if st.button("Reset to Clean Readable", use_container_width=True):
            st.session_state.selected_version = "Clean Readable"
            st.session_state.final_image = st.session_state.processed_images["clean_readable"]

        st.divider()
        st.header("3. Quick Edit")
        with st.expander("Open edit controls", expanded=False):
            st.caption("Use this only when the preview needs small correction.")
            brightness = st.slider("Brightness", 0.70, 1.50, 1.00, 0.05)
            contrast = st.slider("Contrast", 0.70, 1.80, 1.00, 0.05)
            sharpness = st.slider("Sharpness", 0.70, 2.50, 1.00, 0.05)
            threshold = st.slider("B/W threshold", 80, 240, 185, 1)
            style = st.selectbox("Final style", ["Keep Color", "Grayscale", "Black & White"], index=0)

            if st.button("Apply Edit", use_container_width=True):
                mode = {"Keep Color": "color", "Grayscale": "grayscale", "Black & White": "black_white"}[style]
                st.session_state.final_image = apply_manual_adjustments(
                    st.session_state.final_image,
                    brightness=brightness,
                    contrast=contrast,
                    sharpness=sharpness,
                    threshold_value=threshold,
                    output_mode=mode,
                )

            if st.button("Undo Edit", use_container_width=True):
                st.session_state.final_image = st.session_state.processed_images[
                    version_key(st.session_state.selected_version)
                ]
    else:
        st.info("Upload an image to start.")

if st.session_state.uploaded_image is None:
    st.info("Upload a floor plan image from the left side to start.")
    st.stop()

st.divider()

preview_col, download_col = st.columns([3.4, 1.1], gap="large")

with preview_col:
    st.subheader("Preview")
    tab_final, tab_original, tab_compare = st.tabs(["Final", "Original", "Before / After"])
    with tab_final:
        st.image(st.session_state.final_image, use_container_width=True)
    with tab_original:
        st.image(st.session_state.uploaded_image, use_container_width=True)
    with tab_compare:
        c1, c2 = st.columns(2)
        with c1:
            st.caption("Original")
            st.image(st.session_state.uploaded_image, use_container_width=True)
        with c2:
            st.caption("Final")
            st.image(st.session_state.final_image, use_container_width=True)

with download_col:
    st.subheader("Download")
    final_image = st.session_state.final_image

    st.download_button(
        "⬇️ Download Image",
        data=image_to_jpg_bytes(final_image),
        file_name="processed_floor_plan.jpg",
        mime="image/jpeg",
        use_container_width=True,
    )

    st.download_button(
        "⬇️ Download PDF",
        data=image_to_pdf_bytes(final_image),
        file_name="processed_floor_plan.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

    st.caption("PDF is always A4. Image is always JPG.")

    st.divider()
    st.subheader("Best setting")
    st.write("Use **Clean Readable** for normal export. Use **Black & White** only when needed.")
