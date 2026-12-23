from flask import render_template, redirect, url_for, request, abort, send_file, flash
from app.controllers.qr_service import QrService
from app.controllers.roles_controller import AccessControl
from app.models.vault_model import VaultModel


class QrController:
    """Story 26: QR codes for vault items. The owner makes, replaces or switches off a code; a finder who scans it
    sees only the item's name and category, then is guided to report it found."""

    def __init__(self):
        self.access = AccessControl()

    def _item(self, item_id):
        item = VaultModel.owned(item_id, self.access.current_user_id())
        if not item:
            abort(404)
        return item

    def generate(self, item_id):
        """Make a new code (also used to REGENERATE: the old code stops working at once)."""
        item = self._item(item_id)
        VaultModel.update(item["id"], qr_token=QrService.new_token(), qr_active=1)
        flash("QR code ready. Print it and stick it on the item.")
        return redirect(url_for("vault.index"))

    def deactivate(self, item_id):
        item = self._item(item_id)
        VaultModel.update(item["id"], qr_active=0)
        flash("QR code switched off. Scanning it now shows nothing.")
        return redirect(url_for("vault.index"))

    def image(self, item_id):
        item = self._item(item_id)
        if not item["qr_token"] or not item["qr_active"]:
            abort(404)
        link = url_for("qr.scan", token=item["qr_token"], _external=True)
        return send_file(QrService.png(link), mimetype="image/png", download_name=f"reclaimai-qr-{item['id']}.png")

    def scan(self, token):
        """Public page (no login needed to LOOK). It shows nothing personal."""
        item = VaultModel.by_token(token)
        return render_template("qr_scan.html", item=item, token=token)