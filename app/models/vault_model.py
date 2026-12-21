from app.database import Database
from app.models.base_model import BaseModel


class VaultModel(BaseModel):
    table = "vault_items"
    columns = ("user_id", "name", "category", "description", "identifying_details", "usual_location", "photo")

    @classmethod
    def for_user(cls, user_id):
        return Database.fetch_all("SELECT * FROM vault_items WHERE user_id = %s ORDER BY id DESC", (user_id,))

    @classmethod
    def owned(cls, item_id, user_id):
        """Vault items are private: always look them up together with the owner's id."""
        return Database.fetch_one("SELECT * FROM vault_items WHERE id = %s AND user_id = %s", (item_id, user_id))