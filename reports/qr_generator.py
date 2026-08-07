import qrcode
import io

def generate_employee_verification_qr(employee_id, name, department_name, verification_url):
    """
    Generates a verification QR code containing employee details and a verification URL.
    Returns the image data in bytes (PNG format).
    """
    qr_content = (
        f"ID: {employee_id}\n"
        f"Name: {name}\n"
        f"Dept: {department_name}\n"
        f"Verify: {verification_url}"
    )
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_content)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()
