# Floor Plan Cleaner V3

A user-friendly Streamlit app for cleaning floor plan images and exporting them as JPG or A4 PDF.

## Features

- Upload JPG, JPEG, or PNG image
- Remove colored handwriting/markups
- Cleaner and smaller preview layout
- Simple output type selector
- Optional quick edit controls hidden inside an expander
- Download Image as JPG
- Download PDF as A4 by default

## Important

For best markup removal, upload the original colored image. The app can remove colored markups such as red, green, blue, purple, pink, yellow, and orange.

Black handwriting cannot be safely removed because it looks the same as black floor-plan lines.

## Deploy on Streamlit Community Cloud

1. Create or open your GitHub repository.
2. Upload/replace all files from this project.
3. Open Streamlit Community Cloud.
4. Select the repository.
5. Main file path:

```text
app.py
```

6. Deploy or reboot the existing app.
