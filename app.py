import hashlib
import streamlit as st

from core.image_processor import (
    load_image,
    auto_process_image,
    apply_manual_adjustments,
)

from core.export_utils import (
    image_to_jpg_bytes,
    image_to_pdf_bytes,
)


st.set_page_config(
    page_title="Floor Plan Cleaner",
    page_icon="🏠",
    layout="wide",
)


def init_session_state():
    defaults = {
        "uploaded_image": None,
        "processed_images": None,
        "final_image": None,
        "uploaded_file_hash": None,
        "selected_version": "Clean Plan",
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def process_uploaded_image(uploaded_file, remove_colored_annotations=True):
    image = load_image(uploaded_file)
    processed_images = auto_process_image(
        image,
        remove_colored_annotations=remove_colored_annotations,
    )

    st.session_state.uploaded_image = image
    st.session_state.processed_images = processed_images
    st.session_state.final_image = processed_images["final"]


def reset_to_auto():
    if st.session_state.processed_images is not None:
        st.session_state.final_image = st.session_state.processed_images["final"]


def get_version_key(label):
    mapping = {
        "Clean Plan": "clean_plan",
        "Markup Removed": "annotation_removed",
        "Black & White": "black_white",
        "Grayscale": "grayscale",
        "Enhanced": "enhanced",
        "Cropped": "cropped",
    }
    return mapping[label]


init_session_state()

st.title("🏠 Floor Plan Cleaner")
st.caption("Upload → Auto clean → Preview → Optional quick edit → Download JPG or A4 PDF")

with st.sidebar:
    st.header("1. Upload")

    remove_colored_annotations = st.toggle(
        "Remove colored handwriting/markups",
        value=True,
        help="Turn this on for red, green, blue, purple, yellow or orange annotations.",
    )

    uploaded_file = st.file_uploader(
        "Upload image",
        type=["jpg", "jpeg", "png"],
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        current_file_hash = hashlib.md5(
            file_bytes + str(remove_colored_annotations).encode("utf-8")
        ).hexdigest()

        if current_file_hash != st.session_state.uploaded_file_hash:
            process_uploaded_image(
                uploaded_file,
                remove_colored_annotations=remove_colored_annotations,
            )
            st.session_state.uploaded_file_hash = current_file_hash

    st.divider()

    st.header("2. Output Type")

    if st.session_state.processed_images is not None:
        output_label = st.radio(
            "Choose preview",
            [
                "Clean Plan",
                "Markup Removed",
                "Black & White",
                "Grayscale",
                "Enhanced",
                "Cropped",
            ],
            index=0,
            help="Clean Plan is the recommended default output.",
        )

        if output_label != st.session_state.selected_version:
            st.session_state.selected_version = output_label
            st.session_state.final_image = st.session_state.processed_images[
                get_version_key(output_label)
            ]

        if st.button("Reset to Auto Clean", use_container_width=True):
            st.session_state.selected_version = "Clean Plan"
            reset_to_auto()

        st.divider()

        st.header("3. Quick Edit")
        st.caption("Use only if the auto result needs small correction.")

        with st.expander("Open quick edit controls", expanded=False):
            brightness = st.slider("Brightness", 0.5, 2.0, 1.0, 0.05)
            contrast = st.slider("Contrast", 0.5, 2.0, 1.0, 0.05)
            sharpness = st.slider("Sharpness", 0.5, 3.0, 1.0, 0.05)
            threshold_value = st.slider("B/W Threshold", 80, 240, 180, 1)

            edit_mode = st.selectbox(
                "Final style",
                ["Black & White", "Grayscale", "Enhanced"],
                index=0,
            )

            edit_base = st.selectbox(
                "Apply edit on",
                [
                    "Current Preview",
                    "Clean Plan",
                    "Markup Removed",
                    "Black & White",
                    "Grayscale",
                    "Enhanced",
                    "Cropped",
                ],
                index=0,
            )

            if st.button("Apply Quick Edit", use_container_width=True):
                if edit_base == "Current Preview":
                    base_image = st.session_state.final_image
                else:
                    base_image = st.session_state.processed_images[
                        get_version_key(edit_base)
                    ]

                mode_map = {
                    "Black & White": "black_white",
                    "Grayscale": "grayscale",
                    "Enhanced": "enhanced",
                }

                st.session_state.final_image = apply_manual_adjustments(
                    image=base_image,
                    brightness=brightness,
                    contrast=contrast,
                    sharpness=sharpness,
                    threshold_value=threshold_value,
                    output_mode=mode_map[edit_mode],
                )

            if st.button("Undo Quick Edit", use_container_width=True):
                st.session_state.final_image = st.session_state.processed_images[
                    get_version_key(st.session_state.selected_version)
                ]

    else:
        st.info("Upload an image to start.")


if st.session_state.uploaded_image is None:
    st.info("Upload a floor plan image from the left side to start.")
    st.stop()


st.divider()

preview_col, action_col = st.columns([3, 1], gap="large")

with preview_col:
    st.subheader("Preview")
    preview_tabs = st.tabs(["Final Output", "Original", "Before / After"])

    with preview_tabs[0]:
        st.image(
            st.session_state.final_image,
            use_container_width=True,
        )

    with preview_tabs[1]:
        st.image(
            st.session_state.uploaded_image,
            use_container_width=True,
        )

    with preview_tabs[2]:
        before_col, after_col = st.columns(2)
        with before_col:
            st.caption("Original")
            st.image(st.session_state.uploaded_image, use_container_width=True)
        with after_col:
            st.caption("Final")
            st.image(st.session_state.final_image, use_container_width=True)

with action_col:
    st.subheader("Download")

    final_image = st.session_state.final_image
    jpg_bytes = image_to_jpg_bytes(final_image)
    pdf_bytes = image_to_pdf_bytes(final_image, page_size="A4")

    st.download_button(
        label="⬇️ Download Image",
        data=jpg_bytes,
        file_name="processed_floor_plan.jpg",
        mime="image/jpeg",
        use_container_width=True,
    )

    st.download_button(
        label="⬇️ Download PDF",
        data=pdf_bytes,
        file_name="processed_floor_plan.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

    st.caption("PDF export is always A4 size.")

    st.divider()

    st.subheader("Tips")
    st.write(
        "- Use original colored image for best markup removal.\n"
        "- If text becomes too dark, try **Markup Removed** or **Enhanced**.\n"
        "- For final clean draft, use **Clean Plan**."
    )
