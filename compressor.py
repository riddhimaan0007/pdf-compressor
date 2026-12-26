import os
from pypdf import PdfWriter
import shutil

writer = PdfWriter(clone_from = "input.pdf")

for page in writer.pages:
    for img in page.images:
        img.replace(img.image, quality=50)
    page.compress_content_streams()
writer.write("small.pdf")
if os.path.getsize("small.pdf") >= os.path.getsize("input.pdf"):
    shutil.copy("input.pdf", "small.pdf")
    print("Already well compressed. Kept the original.")
print(os.path.getsize("input.pdf")// 1024, "KB ->", os.path.getsize("small.pdf")//1024,"KB")