
import os
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Read the existing connection string from backend/.env
from dotenv import load_dotenv

load_dotenv()

uri = os.getenv("MONGODB_URL")

if not uri:
    print("ERROR: MONGODB_URL not found in .env")
    raise SystemExit(1)

client = None

try:
    print("Connecting to MongoDB Atlas...")

    client = MongoClient(
        uri,
        serverSelectionTimeoutMS=20000,
        connectTimeoutMS=20000,
    )

    # Test connection and server discovery
    result = client.admin.command("ping")
    print("SUCCESS: Atlas ping:", result)

    db = client["accesshire_db"]

    # Read-only test
    print("Database:", db.name)
    print("Collections:", db.list_collection_names())

    print("ATLAS CONNECTION TEST PASSED")

except PyMongoError as e:
    print("ATLAS CONNECTION TEST FAILED")
    print("Error type:", type(e).__name__)
    print("Error:", str(e).split("password=")[0])

finally:
    if client:
        client.close()
