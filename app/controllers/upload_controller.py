import os
import uuid
from flask import render_template, request, redirect, url_for, flash, session, current_app
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.utils import secure_filename
from app.database import Database
from app.models.report_image_model import ReportImageModel


class UploadController:

    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
    ALLOWED_FORMATS = {"JPEG", "PNG"}

    # ---------- helpers ----------

    def _max_images(self):
        return current_app.config.get("MAX_IMAGES_PER_REPORT", 6)

    def _extension(self, filename):
        return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    def _save_compressed(self, file):
        """Validate, compress and save one image. Returns an image record, or None if invalid."""
        if not file or not file.filename:
            return None
        if self._extension(file.filename) not in self.ALLOWED_EXTENSIONS:
            return None

        try:
            image = Image.open(file.stream)
            if image.format not in self.ALLOWED_FORMATS:
                return None
            image = ImageOps.exif_transpose(image)
        except (UnidentifiedImageError, OSError):
            return None

        # Shrink large photos and flatten transparency so everything saves as a small JPEG
        max_side = current_app.config.get("IMAGE_MAX_SIDE", 1280)
        image.thumbnail((max_side, max_side))
        if image.mode != "RGB":
            image = image.convert("RGBA")
            background = Image.new("RGB", image.size, "white")
            background.paste(image, mask=image.split()[3])
            image = background

        folder = current_app.config["UPLOAD_FOLDER"]
        os.makedirs(folder, exist_ok=True)

        image_id = uuid.uuid4().hex
        filename = image_id + ".jpg"
        path = os.path.join(folder, filename)
        image.save(path, "JPEG", quality=current_app.config.get("IMAGE_QUALITY", 80), optimize=True)

        return {
            "id": image_id,
            "file": filename,
            "name": secure_filename(file.filename),
            "size_kb": max(1, os.path.getsize(path) // 1024),
        }

    def _remove_file(self, filename):
        path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
        if os.path.exists(path):
            os.remove(path)

    # ---------- actions ----------

    def index(self):
        user_id = session.get("user_id")
        mine = [{"ref": f"LR-{r['id']}", "label": f"LR-{r['id']} lost: {r['description'][:40]}"} for r in Database.fetch_all(
                    "SELECT id, description FROM lost_reports WHERE user_id = %s AND status <> 'draft' AND removed = 0 ORDER BY id DESC", (user_id,))] + \
               [{"ref": f"FR-{r['id']}", "label": f"FR-{r['id']} found: {r['description'][:40]}"} for r in Database.fetch_all(
                    "SELECT id, description FROM found_reports WHERE user_id = %s AND removed = 0 ORDER BY id DESC", (user_id,))]
        return render_template(
            "upload.html",
            images=session.get("report_images", []),
            max_images=self._max_images(),
            my_reports=mine,
        )

    def upload(self):
        images = session.get("report_images", [])
        files = [f for f in request.files.getlist("photos") if f and f.filename]

        if not files:
            flash("Choose at least one JPEG or PNG photo first.", "error")
            return redirect(url_for("upload.index"))

        added, skipped = 0, 0
        for file in files:
            if len(images) >= self._max_images():
                flash(f"Limit reached: a report can have up to {self._max_images()} images.", "error")
                break
            record = self._save_compressed(file)
            if record:
                images.append(record)
                added += 1
            else:
                skipped += 1

        session["report_images"] = images

        if added:
            flash(f"{added} image{'s' if added != 1 else ''} uploaded and compressed.")
        if skipped:
            flash(f"{skipped} file{'s were' if skipped != 1 else ' was'} skipped. Only JPEG and PNG images are accepted.", "error")
        return redirect(url_for("upload.index"))

    def delete(self, image_id):
        images = session.get("report_images", [])
        remaining = []
        for img in images:
            if img["id"] == image_id:
                self._remove_file(img["file"])
            else:
                remaining.append(img)
        session["report_images"] = remaining
        flash("Image deleted.")
        return redirect(url_for("upload.index"))

    def replace(self, image_id):
        images = session.get("report_images", [])
        record = self._save_compressed(request.files.get("photo"))

        if not record:
            flash("Replacement failed. Choose a valid JPEG or PNG image.", "error")
            return redirect(url_for("upload.index"))

        for i, img in enumerate(images):
            if img["id"] == image_id:
                self._remove_file(img["file"])
                images[i] = record
                break
        else:
            # The old image was not found, so discard the new file again
            self._remove_file(record["file"])
            flash("That image no longer exists.", "error")
            return redirect(url_for("upload.index"))

        session["report_images"] = images
        flash("Image replaced.")
        return redirect(url_for("upload.index"))

    def complete(self):
        images = session.get("report_images", [])

        if not images:
            flash("Please upload at least one image before completing your report.", "error")
            return redirect(url_for("upload.index"))

        ref = request.form.get("report", "")
        kind = {"LR": ("lost", "lost_reports"), "FR": ("found", "found_reports")}.get(ref[:2])
        owned = kind and ref[3:].isdigit() and Database.fetch_one(
            f"SELECT id FROM `{kind[1]}` WHERE id = %s AND user_id = %s", (int(ref[3:]), session.get("user_id")))
        if not owned:
            flash("Choose which of your reports these photos belong to.", "error")
            return redirect(url_for("upload.index"))
        ReportImageModel.add_many(kind[0], int(ref[3:]), [img["file"] for img in images])
        count = len(images)
        session["report_images"] = []
        flash(f"{ref} now has {count} image{'s' if count != 1 else ''}. Matching will use them.")
        return redirect(url_for("auth.dashboard"))