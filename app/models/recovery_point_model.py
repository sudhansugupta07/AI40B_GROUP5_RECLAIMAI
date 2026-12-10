from app.database import Database
from app.models.base_model import BaseModel


class RecoveryPointModel(BaseModel):
    table = "recovery_points"
    columns = ("name", "address", "type", "phone", "lat", "lng", "verified")

    @classmethod
    def all_points(cls):
        return Database.fetch_all("SELECT * FROM recovery_points ORDER BY verified DESC, name")

    @classmethod
    def verified_points(cls):
        return Database.fetch_all("SELECT * FROM recovery_points WHERE verified = 1 ORDER BY name")
