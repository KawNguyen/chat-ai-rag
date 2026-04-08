import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API and Models Configuration
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY or GOOGLE_API_KEY == "YOUR_GOOGLE_API_KEY_HERE":
    print("WARNING: GOOGLE_API_KEY is not set in the .env file")

LLM_MODEL_NAME = "models/gemini-3-flash-preview"
EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"

# Data directory path
DATA_DIR = "data"
PERSIST_DIR = "index_storage"
CHUNK_SIZE = 512
CHUNK_OVERLAP = 10
SIMILARITY_TOP_K = 2

# Database Configuration
QDRANT_PATH = "qdrant_storage"
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
DB_URL = os.getenv("DB_URL")
