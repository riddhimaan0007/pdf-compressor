import base64
import io
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse
from pypdf import PdfReader, PdfWriter, Transformation
from typing import List
from PIL import Image, ImageOps
from html import escape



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
{compress_result}

<hr style="border: 0; border-top: 1px solid rgba(127, 209, 255, 0.3); margin: 32px 0;">

<h2>Images to PDF</h2>
<form action="/images-to-pdf" method="post" enctype="multipart/form-data">
    <p><input type="file" name="files" accept=".jpg, .jpeg, .png, .webp" multiple required></p>
    <button type="submit">Convert to PDF</button>
</form>
{images_result}

<hr style="border: 0; border-top: 1px solid rgba(127, 209, 255, 0.3); margin: 32px 0;">

<h2>PDF to Text</h2>
<form action="/pdf-to-text" method="post" enctype="multipart/form-data">
    <p><input type="file" name="file" accept=".pdf" required></p>
    <button type="submit">Extract Text</button>
</form>
{text_result}

<hr style="border: 0; border-top: 1px solid rgba(127, 209, 255, 0.3); margin: 32px 0;">

<h2>Merge PDFs</h2>
<form action="/merge-pdfs" method="post" enctype="multipart/form-data">
    <p><input id="merge-input" type="file" name="files" accept=".pdf" multiple required></p>
    <ul id="merge-list" style="list-style: none; padding: 0;"></ul>
    <button type="submit">Merge PDFs</button>
</form>
{merge_result}


<script>
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("file-input");
    const fileName = document.getElementById("file-name");
    const form = document.getElementById("upload-form");
    const submitBtn = document.getElementById("submit-btn");
    const statusText = document.getElementById("status");
    const mergeInput = document.getElementById("merge-input");
    const mergeList = document.getElementById("merge-list");
    const mergeStore = new DataTransfer();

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

    function renderMergeList(){
        mergeList.innerHTML = "";
        Array.from(mergeStore.files).forEach((file, index) => {
        const li = document.createElement("li");
        li.textContent = `${file.name} `;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = "Remove";
        btn.onclick = () => {
            mergeStore.items.remove(index);
            mergeInput.files = mergeStore.files;
            renderMergeList();
        };
        li.appendChild(btn);
        mergeList.appendChild(li);
        });
    }

    mergeInput.addEventListener("change", () => {
    for (const file of mergeInput.files) {
        mergeStore.items.add(file);
    }
    mergeInput.files = mergeStore.files;
    renderMergeList();
});
</script>

"""

def render_page(
    compress_result: str = "",
    images_result: str = "",
    text_result: str = "",
    merge_result: str = "",
) -> str:
    return (
        PAGE.replace("{compress_result}", compress_result)
        .replace("{images_result}", images_result)
        .replace("{text_result}", text_result)
        .replace("{merge_result}", merge_result)
    )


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

def images_to_pdf(image_bytes_list: List[bytes]) -> bytes:
    pil_images = []
    for data in image_bytes_list:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        # PDF requires RGB (PNG/WEBP can have RGBA transparency)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGB")
        pil_images.append(img)

    if not pil_images:
        raise ValueError("No valid images found")

    output = io.BytesIO()
    pil_images[0].save(
        output,
        format="PDF",
        save_all=True,
        append_images=pil_images[1:],
    )
    return output.getvalue()

def pdf_to_text(data: bytes) -> tuple[str, int]:
    reader = PdfReader(io.BytesIO(data))
    pages = []
    has_text = False
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            has_text = True
        pages.append(f"--- Page {i} ---\n{text}")
    return ("\n\n".join(pages) if has_text else ""), len(reader.pages)



def merge_pdfs(pdf_bytes_list: List[bytes]) -> bytes:
    TARGET_WIDTH = 595.0  # Standard A4 width in PDF points
    writer = PdfWriter()

    for data in pdf_bytes_list:
        reader = PdfReader(io.BytesIO(data))
        for page in reader.pages:
            writer.add_page(page)
            added_page = writer.pages[-1]

            w = float(added_page.mediabox.width)
            h = float(added_page.mediabox.height)
            if w > 0 and abs(w - TARGET_WIDTH) > 1:
                scale = TARGET_WIDTH / w
                added_page.add_transformation(Transformation().scale(scale, scale))
                added_page.mediabox.upper_right = (w * scale, h * scale)

    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()





@app.get("/", response_class=HTMLResponse)
def home():
    return render_page()

@app.post("/compress", response_class=HTMLResponse)
def compress(file: UploadFile = File(...), level: str = Form("medium")):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return render_page(cpmpress_result="<p>File is larger than 20MB.</p>")
    try:
        result = compress_pdf(data, QUALITY.get(level, 50))
    except Exception:
        return render_page(compress_result="<p>Could not read this file. Is it a valid PDF without a password?</p>")

    note = "<p>Already well compressed, so the original was kept.</p>" if result == data else""
    link = base64.b64encode(result).decode()
    saved = 100 - len(result) * 100 // len(data) if data else 0
    base_name = Path(file.filename or "document").stem
    download_name = f"{base_name}_compressed.pdf"
    download_name = escape(download_name)
    return render_page(compress_result=f"""
    <p>{len(data) // 1024} KB &rarr; {len(result) // 1024} KB</p>
    <p>Saved {saved}%</p>
    {note}
    <a href="data:application/pdf;base64,{link}" download="{download_name}">Download {download_name}</a>
    """)


@app.post("/images-to-pdf", response_class=HTMLResponse)
def convert_images(files: List[UploadFile] = File(...)):
    image_data = []
    total_size = 0

    for f in files:
        chunk = f.file.read(MAX_BYTES + 1)
        total_size += len(chunk)
        if total_size > MAX_BYTES:
            return render_page(images_result="<p>Total image size is larger than 20MB.</p>")
        if chunk:
            image_data.append(chunk)

    try:
        result = images_to_pdf(image_data)
    except Exception:
        return render_page(images_result="<p>Could not convert these files. Please upload valid JPG, PNG, or WEBP images.</p>")

    link = base64.b64encode(result).decode()
    if len(image_data) == 1:
        base_name = Path(files[0].filename or "image").stem
        download_name = f"{base_name}.pdf"
    else:
        base_name = Path(files[0].filename or "images").stem
        download_name = f"{base_name}_merged.pdf"
    download_name = escape(download_name)
    return render_page(images_result=f"""
    <p>Converted {len(image_data)} image(s) &rarr; {len(result) // 1024} KB PDF</p>
    <a href="data:application/pdf;base64,{link}" download="{download_name}">Download {download_name}</a>
    """)


@app.post("/pdf-to-text", response_class=HTMLResponse)
def extract_text(file: UploadFile = File(...)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return render_page("<p>File is larger than 20MB.</p>")

    try:
        text, page_count = pdf_to_text(data)
    except Exception:
        return render_page("<p>Could not read this file. Is it a valid PDF without a password?</p>")

    if not text.strip():
        return render_page("<p>No selectable text found (this PDF may be scanned images).</p>")

    text_bytes = text.encode("utf-8")
    link = base64.b64encode(text_bytes).decode()
    base_name = Path(file.filename or "document").stem
    download_name = f"{base_name}.txt"
    download_name = escape(download_name)

    return render_page(text_result=f"""
    <p>Extracted {page_count} page(s) &rarr; {len(text_bytes) // 1024} KB text</p>
    <a href="data:text/plain;charset=utf-8;base64,{link}" download="{download_name}">Download {download_name}</a>
    """)


@app.post("/merge-pdfs", response_class=HTMLResponse)
def merge(files: List[UploadFile] = File(...)):
    pdf_data = []
    total_size = 0

    for f in files:
        chunk = f.file.read(MAX_BYTES + 1)
        total_size += len(chunk)
        if total_size > MAX_BYTES:
            return render_page(merge_result="<p>Total PDF size is larger than 20MB.</p>")
        if chunk:
            pdf_data.append(chunk)

    if len(pdf_data) < 2:
        return render_page(merge_result="<p>Please select at least 2 PDF files to merge.</p>")

    try:
        result = merge_pdfs(pdf_data)
    except Exception as e:
        return render_page(merge_result=f"<p>Error: {e}</p>")
    link = base64.b64encode(result).decode()
    base_name = Path(files[0].filename or "merged").stem
    download_name = f"{base_name}_merged.pdf"
    download_name = escape(download_name)

    return render_page(merge_result=f"""
    <p>Merged {len(pdf_data)} PDF(s) &rarr; {len(result) // 1024} KB</p>
    <a href="data:application/pdf;base64,{link}" download="{download_name}">Download {download_name}</a>
    """)

