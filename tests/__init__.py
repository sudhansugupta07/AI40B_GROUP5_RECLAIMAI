import sys
import types

try:
    import pymysql  # noqa: F401
except ModuleNotFoundError:          # tests never touch a real database
    fake = types.ModuleType("pymysql")
    fake.cursors = types.ModuleType("pymysql.cursors")
    fake.cursors.DictCursor = object
    sys.modules.update({"pymysql": fake, "pymysql.cursors": fake.cursors})
