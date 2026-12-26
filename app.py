import base64
import io

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse
from pypdf import PdfWriter

app = FastAPI()

QUALITY = {"low": 30, "medium": 50, "high": 75}
MAX_BYTES = 20 * 1024 * 1024

PAGE = """
<style>
    body { font-family: sans-serif; background: #001e4d; }
    body { max-width: 420px; margin: 60px auto; padding: 30px; color: white; }
    button, select { padding: 8px 12px; border-radius: 4px; }
    a { color: #7fd1ff; }
</style>

<h1>PDF Compressor</h1>
<form action = "/compress" method = "post" enctype = "multipart/form-data">
    <p><input type="file" name = "file" accept=".pdf" required></p>
    <p>Image quality:
        <select name = "level">
            <option value="low"> Low (smallest file)</option>
            <option value="medium" selected>Medium</option>
            <option value="high">High</option>
        </select>
    </p>
    <button>Compress</button>
</form>
"""

def compress_pdf(data: bytes, quality: int) -> bytes:
    writer = PdfWriter(clone_from=io.BytesIO(data))
    for page in writer.pages:
        for img in page.images:
            try:
                img.replace(img.image, quality=quality)
            except Exception:
                pass
        page.compress_content_streams()
    output = io.BytesIO()
    writer.write(output)
    result = output.getvalue()

    return result if len(result) < len(data) else data

@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE

@app.post("/compress", response_class=HTMLResponse)
def compress(file: UploadFile = File(...), level: str = Form("medium")):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return PAGE + "<p>File is larger than 20MB.</p>"
    try:
        result = compress_pdf(data, QUALITY.get(level, 50))
    except Exception:
        return PAGE + "<p>Could not read this file. Is it a valid PDF without a password?</p>"

    note = "<p>Already well compressed, so the original was kept.</p>" if result == data else""
    link = base64.b64encode(result).decode()
    saved = 100 - len(result) * 100 // len(data) if data else 0
    return PAGE + f"""
    <p>{len(data) // 1024} KB &rarr; {len(result) // 1024} KB</p>
    <p>Saved {saved}%</p>
    {note}
    <a href="data:application/pdf;base64,{link}" download="compressed.pdf">Download</a>
    """