# Floor Plan Handwriting to Clean Font Tool (V5)

This Streamlit app is for annotated floor-plan images.

## What it does

- Upload the original annotated image.
- Detect likely colored handwritten/markup text areas.
- Prefill text using OCR.
- Let the user correct the detected text.
- Replace the handwritten text with clean typed font.
- Download the result as JPG or A4 PDF.

## Important limitation

This app works best for **colored handwriting/markups** on top of a floor plan.
If the handwriting is already black and merged with the plan lines, automatic separation will be poor.

## Deploy on Streamlit Community Cloud

1. Upload all project files to GitHub.
2. Make sure these files exist in the repo root:
   - `app.py`
   - `requirements.txt`
   - `packages.txt`
   - `core/`
3. In Streamlit Community Cloud, create/redeploy the app.
4. Main file path: `app.py`

`packages.txt` installs the Tesseract OCR system package used by `pytesseract`.
