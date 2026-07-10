# Floor Plan Cleaner V4

Streamlit app for cleaning floor plan images and exporting them as JPG or A4 PDF.

## Fixed in V4

- Safer colored-markup removal.
- Beige/yellow paper background is no longer treated as handwriting.
- Default output is a preserved readable image, not destructive black-and-white.
- Image download is always JPG.
- PDF download is always A4.
- Output preview is compact and user-friendly.

## Important

Upload the original colored image for best markup removal. Black handwriting cannot be safely removed because it looks the same as black drawing lines.

## Deploy

Upload all files to GitHub, then deploy on Streamlit Community Cloud with:

```text
app.py
```
