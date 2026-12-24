import io
import secrets


class QrService:
    """Story 26: QR codes for vault items. The code holds only a random web address (no name, no phone number),
    so a finder learns nothing about the owner by scanning it."""

    @staticmethod
    def new_token():
        return secrets.token_urlsafe(12)

    @staticmethod
    def png(url):
        import qrcode                                   # imported here so the site still starts if it is not installed
        from qrcode.constants import ERROR_CORRECT_M
        image = qrcode.QRCode(error_correction=ERROR_CORRECT_M, box_size=8, border=3)
        image.add_data(url)
        image.make(fit=True)
        buffer = io.BytesIO()
        image.make_image(fill_color="#0b4f5c", back_color="white").save(buffer, "PNG")
        buffer.seek(0)
        return buffer