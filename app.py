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
    body {
        font-family: sans-serif;
        background: #001e4d;
        max-width: 460px;
        margin: 60px auto;
        padding: 30px;
        color: white;
    }
    .drop-zone {
        border: 2px dashed #7fd1ff;
        border-radius: 8px;
        padding: 28px 16px;
        text-align: center;
        cursor: pointer;
        margin-bottom: 16px;
        transition: background 0.15s, border-color 0.15s;
    }
    .drop-zone.dragover {
        background: rgba(127, 209, 255, 0.15);
        border-color: #fff;
    }
    .drop-zone p {
        margin: 0;
        color: #d8ecff;
    }
    .drop-zone input {
        display: none;
    }
    #file-name {
        margin-top: 8px;
        font-size: 13px;
        color: #7fd1ff;
        word-break: break-all;
    }
    button, select {
        padding: 8px 12px;
        border-radius: 4px;
        border: none;
    }
    button {
        background: #7fd1ff;
        color: #001e4d;
        font-weight: bold;
        cursor: pointer;
    }
    button:disabled {
        opacity: 0.6;
        cursor: wait;
    }
    #status {
        display: none;
        margin-top: 14px;
        color: #ffd97d;
        font-size: 14px;
    }
    a { color: #7fd1ff; }
</style>


<h1>PDF Compressor</h1>
<form id="upload-form" action = "/compress" method = "post" enctype = "multipart/form-data">
    <div id="drop-zone" class="drop-zone">
        <p>Drag &amp; drop a PDF here, or click to choose</p>
        <div id="file-name"></div>
        <input id="file-input" type="file" name = "file" accept=".pdf" required>
    </div>

    <p>Image quality:
        <select name = "level">
            <option value="low"> Low (smallest file)</option>
            <option value="medium" selected>Medium</option>
            <option value="high">High</option>
        </select>
    </p>
    <button id="submit-btn" type="submit">Compress</button>
    <p id="status">Compressing.... please wait.</p>
</form>

<script>
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("file-input");
    const fileName = document.getElementById("file-name");
    const form = document.getElementById("upload-form");
    const submitBtn = document.getElementById("submit-btn");
    const statusText = document.getElementById("status");

    function showFileName(files) {
        fileName.textContent = files.length ? files[0].name : "";
    }

    dropZone.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => showFileName(fileInput.files));

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("dragover");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("dragover");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("dragover");
        if (e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            showFileName(fileInput.files);
        }
    });

    form.addEventListener("submit", () => {
        submitBtn.disabled = true;
        submitBtn.textContent = "Compressing...";
        statusText.style.display = "block";
    });
</script>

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