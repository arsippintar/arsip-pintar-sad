import io
import fitz
import pytesseract

from PIL import Image


def extract_text_from_pdf_bytes(
    pdf_bytes: bytes
) -> str:

    text = ""

    pdf = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    # ================= NORMAL TEXT =================
    for page_num in range(len(pdf)):

        page = pdf[page_num]

        text += page.get_text()

    # ================= OCR FALLBACK =================
    if len(text.strip()) < 20:

        print("OCR fallback aktif")

        text = ""

        for page_num in range(len(pdf)):

            page = pdf[page_num]

            pix = page.get_pixmap(dpi=300)

            img_bytes = pix.tobytes("png")

            image = Image.open(
                io.BytesIO(img_bytes)
            )

            ocr_text = pytesseract.image_to_string(
                image,
                lang="ind"
            )

            text += ocr_text

    pdf.close()

    return text.strip()