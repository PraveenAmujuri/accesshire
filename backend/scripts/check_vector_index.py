import asyncio
import os
import sys

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.core.database import close_mongo_connection, connect_to_mongo, db_instance
from app.core.config import settings


async def check_idx():
    await connect_to_mongo()
    try:
        col = db_instance.db["interview_questions"]
        idxs = await col.list_search_indexes().to_list(length=20)
        print("VECTOR_INDEX_NAME_CFG:", settings.VECTOR_SEARCH_INDEX_NAME)
        print("SEARCH_INDEXES:", idxs)
    except Exception as e:
        print("LIST_SEARCH_INDEXES_ERR:", e)
    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(check_idx())
