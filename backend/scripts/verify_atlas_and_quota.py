import asyncio
import math
import os
import sys

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.core.database import close_mongo_connection, connect_to_mongo, db_instance
from app.core.config import settings
from google import genai
from google.genai import types


async def verify():
    await connect_to_mongo()
    col = db_instance.db["interview_questions"]
    total = await col.count_documents({})
    valid_768 = 0
    invalid = 0
    async for doc in col.find({}, {"embedding": 1, "question_id": 1}):
        vec = doc.get("embedding")
        if (
            isinstance(vec, list)
            and len(vec) == 768
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in vec)
        ):
            valid_768 += 1
        else:
            invalid += 1
    await close_mongo_connection()
    print(f"ATLAS_TOTAL={total}")
    print(f"VALID_768_EMBEDDINGS={valid_768}")
    print(f"INVALID_EMBEDDINGS={invalid}")

    # Minimal 1-text Gemini embedding quota check
    try:
        client = genai.Client(api_key=settings.LLM_API_KEY)
        resp = client.models.embed_content(
            model=settings.GEMINI_EMBEDDING_MODEL,
            contents=["quota availability check"],
            config=types.EmbedContentConfig(output_dimensionality=settings.EMBEDDING_DIMENSIONS),
        )
        dims = len(resp.embeddings[0].values)
        print(f"GEMINI_QUOTA_AVAILABLE=True (dims={dims})")
    except Exception as exc:
        print(f"GEMINI_QUOTA_AVAILABLE=False ({exc})")


if __name__ == "__main__":
    asyncio.run(verify())
