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

        img_array = np.frombuffer(pix.samples, dtype=np.uint8)
        imag_array = img_array.reshape(pix.height, pix.width, pix.n)

        if pix.n == 4:
            imag_array = cv2.cvtColor(imag_array,cv2.COLOR_RGBA2RGB)

        # Denoising
        img = cv2.bilateralFilter(imag_array, d=5, sigmaColor=30, sigmaSpace=30)

        # Sharpening
        blur = cv2.GaussianBlur(img, (0, 0), 3)
        sharpened = cv2.addWeighted(img, 1.5, blur, -0.5, 0)

        # JPEG compression
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 60]
        _, encoded_img = cv2.imencode(".jpg", sharpened, encode_param)

        rect = page.rect
        new_page = new_doc.new_page(width=rect.width, height=rect.height)
        new_page.insert_image(rect, stream=encoded_img.tobytes())

        #Deleting variables to freeup memory
        del pix,img,sharpened, blur, encoded_img

    pdf_bytes = new_doc.write()
    doc.close()
    new_doc.close()

    pdf_str = base64.b64encode(pdf_bytes).decode("utf-8")
    return {"compressed_pdf": pdf_str}
