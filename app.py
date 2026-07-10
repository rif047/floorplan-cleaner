import hashlib
import streamlit as st

from core.image_processor import (
    load_image,
    auto_process_image,
    apply_manual_adjustments,
)

from core.export_utils import (
    image_to_png_bytes,
    image_to_jpg_bytes,
    image_to_pdf_bytes,
)


st.set_page_config(
    page_title="Floor Plan Image Cleaner",
    page_icon="🏠",
    layout="wide",
)


def init_session_state():
    if "uploaded_image" not in st.session_state:
        st.session_state.uploaded_image = None
    if "processed_images" not in st.session_state:
        st.session_state.processed_images = None
    if "final_image" not in st.session_state:
        st.session_state.final_image = None
    if "manual_mode" not in st.session_state:
        st.session_state.manual_mode = False
    if "uploaded_file_hash" not in st.session_state:
        st.session_state.uploaded_file_hash = None


def reset_adjustments():
    if st.session_state.processed_images:
        st.session_state.final_image = st.session_state.processed_images["final"]
    st.session_state.manual_mode = False


def process_uploaded_image(uploaded_file):
    image = load_image(uploaded_file)
    processed_images = auto_process_image(image)
    st.session_state.uploaded_image = image
    st.session_state.processed_images = processed_images
    st.session_state.final_image = processed_images["final"]
    st.session_state.manual_mode = False


init_session_state()

st.title("🏠 Floor Plan Image Cleaner")
st.write(
    "Upload a floor plan image. The app will automatically clean, sharpen, enhance it, "
    "and prepare it for PDF, PNG, or JPG export."
)

with st.sidebar:
    st.header("Upload")
    uploaded_file = st.file_uploader(
        "Upload floor plan image",
        type=["jpg", "jpeg", "png"],
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        current_file_hash = hashlib.md5(file_bytes).hexdigest()
        if current_file_hash != st.session_state.uploaded_file_hash:
            process_uploaded_image(uploaded_file)
            st.session_state.uploaded_file_hash = current_file_hash

    st.divider()
    st.header("Processing Mode")

    if st.session_state.processed_images is not None:
        st.success("Image processed successfully.")
        auto_version = st.selectbox(
            "Choose auto output version",
            ["black_white", "grayscale", "sharpened", "enhanced", "cropped"],
            index=0,
        )
        if st.button("Use Selected Auto Version"):
            st.session_state.final_image = st.session_state.processed_images[auto_version]
            st.session_state.manual_mode = False
        if st.button("Reset to Auto"):
            reset_adjustments()
    else:
        st.info("Upload an image to start.")


if st.session_state.uploaded_image is None:
    st.info("Please upload a JPG, JPEG, or PNG floor plan image from the left sidebar.")
    st.stop()

st.divider()
left_col, right_col = st.columns(2)

with left_col:
    st.subheader("Original Image")
    st.image(st.session_state.uploaded_image, width="stretch")

with right_col:
    st.subheader("Auto Processed Preview")
    st.image(st.session_state.final_image, width="stretch")

st.divider()
st.subheader("Optional Adjustments")

with st.expander("Fine-tune image manually", expanded=False):
    st.write("Use these only if the automatic result needs small correction.")
    col1, col2, col3 = st.columns(3)
    with col1:
        brightness = st.slider("Brightness", 0.5, 2.0, 1.0, 0.05)
    with col2:
        contrast = st.slider("Contrast", 0.5, 2.0, 1.0, 0.05)
    with col3:
        sharpness = st.slider("Sharpness", 0.5, 3.0, 1.0, 0.05)

    col4, col5 = st.columns(2)
    with col4:
        threshold_value = st.slider("Black & White Threshold", 80, 240, 180, 1)
    with col5:
        output_mode = st.selectbox("Output Mode", ["enhanced", "grayscale", "black_white"], index=2)

    base_image_choice = st.selectbox(
        "Apply adjustment on",
        ["final", "black_white", "grayscale", "sharpened", "enhanced", "cropped"],
        index=0,
    )

    if st.button("Apply Adjustments"):
        if base_image_choice == "final":
            base_image = st.session_state.final_image
        else:
            base_image = st.session_state.processed_images[base_image_choice]
        adjusted_image = apply_manual_adjustments(
            image=base_image,
            brightness=brightness,
            contrast=contrast,
            sharpness=sharpness,
            threshold_value=threshold_value,
            output_mode=output_mode,
        )
        st.session_state.final_image = adjusted_image
        st.session_state.manual_mode = True

    if st.button("Reset Adjustments"):
        reset_adjustments()

st.divider()
st.subheader("Final Output Preview")
st.image(st.session_state.final_image, width="stretch")

st.divider()
st.subheader("Download")

download_col1, download_col2, download_col3 = st.columns(3)
final_image = st.session_state.final_image
png_bytes = image_to_png_bytes(final_image)
jpg_bytes = image_to_jpg_bytes(final_image)

with download_col1:
    st.download_button(
        label="Download PNG",
        data=png_bytes,
        file_name="processed_floor_plan.png",
        mime="image/png",
        width="stretch",
    )

with download_col2:
    st.download_button(
        label="Download JPG",
        data=jpg_bytes,
        file_name="processed_floor_plan.jpg",
        mime="image/jpeg",
        width="stretch",
    )

with download_col3:
    pdf_page_size = st.selectbox("PDF Page Size", ["A4", "A3", "Original"], index=0)
    pdf_bytes = image_to_pdf_bytes(final_image, page_size=pdf_page_size)
    st.download_button(
        label="Download PDF",
        data=pdf_bytes,
        file_name="processed_floor_plan.pdf",
        mime="application/pdf",
        width="stretch",
    )
