# PDF Compressor
A web app that reduces PDF file size, built with Python, FastAPI and pypdf.

## Features
- Low, medium and high image quality
- Shows size before and after, and percentage saved
- Keeps the original if the result isn't smaller
- 20 MB file limit

## Files
- app.py: web app
- compressor.py: simple command-line version

## Run
pip install fastapi uvicorn python-multipart pypdf pillow

python -m uvicorn app:app --reload

Then open http://127.0.0.1:8000