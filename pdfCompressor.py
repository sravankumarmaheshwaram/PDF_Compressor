from fastapi import FastAPI, HTTPException, Depends, status
from pydantic import BaseModel
import pymupdf, cv2, numpy as np, base64
from auth import verify_api_key
app = FastAPI()


class PDFInput(BaseModel):
    pdf_data : str    # HERE Data is Base64 String

@app.post("/compressor")
def pdf_compress(input_data: PDFInput, _: str = Depends(verify_api_key)):

    try:
        pdf_bytes = base64.b64decode(input_data.pdf_data)

    except Exception:
        raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST,
                            detail = "Invalid Base 64 string")

    doc = pymupdf.open(stream = pdf_bytes, filetype = "pdf")
    new_doc = pymupdf.open()

    for page_num in range(len(doc)):
        page = doc[page_num]
        pix = page.get_pixmap(dpi=155)

        png_bytes = pix.tobytes("png")
        img_array = np.frombuffer(png_bytes, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

        # Denoising
        img = cv2.bilateralFilter(img, d=5, sigmaColor=30, sigmaSpace=30)

        # Sharpening
        blur = cv2.GaussianBlur(img, (0, 0), 3)
        sharpened = cv2.addWeighted(img, 1.5, blur, -0.5, 0)

        # JPEG compression
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 60]
        _, encoded_img = cv2.imencode(".jpg", sharpened, encode_param)

        rect = page.rect
        new_page = new_doc.new_page(width=rect.width, height=rect.height)
        new_page.insert_image(rect, stream=encoded_img.tobytes())

    pdf_bytes = new_doc.write()
    doc.close()
    new_doc.close()

    pdf_str = base64.b64encode(pdf_bytes).decode("utf-8")
    return {"compressed_pdf": pdf_str}
