from app.database import Database
from app.models.base_model import BaseModel


class VaultModel(BaseModel):
    table = "vault_items"
    columns = ("user_id", "name", "category", "description", "identifying_details", "usual_location", "photo",
               "qr_token", "qr_active")

    @classmethod
    def for_user(cls, user_id):
        return Database.fetch_all("SELECT * FROM vault_items WHERE user_id = %s ORDER BY id DESC", (user_id,))

    @classmethod
    def by_token(cls, token):
        """Only an ACTIVE code opens the finder page."""
        return Database.fetch_one("SELECT * FROM vault_items WHERE qr_token = %s AND qr_active = 1", (token,))

    @classmethod
    def owned(cls, item_id, user_id):
        """Vault items are private: always look them up together with the owner's id."""
        return Database.fetch_one("SELECT * FROM vault_items WHERE id = %s AND user_id = %s", (item_id, user_id))
    