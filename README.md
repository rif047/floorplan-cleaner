# Floor Plan Image Cleaner

A simple Streamlit web app for cleaning floor plan images and exporting them as PDF, PNG, or JPG.

## Features

- Upload JPG, JPEG, or PNG floor plan images
- Auto crop and border trim
- Auto brightness and contrast enhancement
- Noise reduction
- Line sharpening
- Black and white enhanced output
- Optional manual fine-tuning
- Export as PDF, PNG, or JPG

## Project Structure

```text
floorplan-cleaner/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── core/
    ├── image_processor.py
    └── export_utils.py
```

## Deploy on Streamlit Community Cloud

1. Create a new GitHub repository.
2. Upload all files from this project.
3. Go to Streamlit Community Cloud.
4. Click **New app**.
5. Select your GitHub repository.
6. Set the main file path to:

```text
app.py
```

7. In Advanced settings, choose Python 3.12 or newer if the option appears.
8. Click **Deploy**.

## Local Run Optional

You do not need local Python if you deploy on Streamlit Cloud.

If you want to test locally later:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Notes

This app exports cleaned image/PDF files. It does not export AutoCAD DXF or DWG.

## Tested

The core image-processing and export functions were tested with a sample floor plan image. PNG, JPG, A4 PDF, A3 PDF, and original-size PDF export all generated valid files.
