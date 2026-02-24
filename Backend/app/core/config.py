import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base Paths
BASE_DIR = Path(__file__).resolve().parents[2]

TEMP_DIR = BASE_DIR / "temp"
LOG_DIR = BASE_DIR / "logs"

TEMP_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

# App Settings

APP_TITLE = os.getenv("APP_TITLE", "GenAI Document Summarization API")

DEBUG = os.getenv("DEBUG", "False") == "True"


# File Upload Settings

MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 10))

ALLOWED_FILE_TYPES = tuple(os.getenv("ALLOWED_FILE_TYPES", ".pdf,.txt").split(","))

TEMP_FILE_PREFIX = os.getenv("TEMP_FILE_PREFIX", "temp")


# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = LOG_DIR / "app.log"

# Chunking Configuration

TOKEN_ENCODING = os.getenv("TOKEN_ENCODING", "cl100k_base")

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 1400))

CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 100))

CHUNK_SEPARATORS = os.getenv("CHUNK_SEPARATORS", "\\n\\n,\\n,. , ,").split(",")

CHUNKING_LOG_TEMPLATE = (
    "Chunk configuration | chunk_size={chunk_size}, overlap={overlap}"
)

# Document Ingestion Configuration

SUPPORTED_EXTENSIONS = tuple(os.getenv("SUPPORTED_EXTENSIONS", ".pdf,.txt").split(","))

TEXT_FILE_ENCODING = os.getenv("TEXT_FILE_ENCODING", "utf-8")

PDF_EXTRACTION_MODE = os.getenv("PDF_EXTRACTION_MODE", "blocks")

ENABLE_TEXT_CLEANING = os.getenv("ENABLE_TEXT_CLEANING", "True") == "True"

TEST_SAMPLE_PATH = os.getenv("TEST_SAMPLE_PATH", "../source/sample.txt")

# AWS Bedrock Configuration (Environment Dependent)

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "us.meta.llama3-2-11b-instruct-v1:0")

# LLM Generation Settings (Application Defaults)
# Can be overridden via ENV if needed

MODEL_MAX_TOKENS = int(os.getenv("MODEL_MAX_TOKENS", 450))

EXECUTIVE_MAX_TOKENS = int(os.getenv("EXECUTIVE_MAX_TOKENS", 700))

MODEL_TEMPERATURE = float(os.getenv("MODEL_TEMPERATURE", 0.2))

MODEL_TOP_P = float(os.getenv("MODEL_TOP_P", 0.9))

MODEL_RETRIES = int(os.getenv("MODEL_RETRIES", 3))

RETRY_BASE_DELAY = int(os.getenv("RETRY_BASE_DELAY", 2))


# Parallel Processing (Performance Tuning)

MAX_WORKERS = int(os.getenv("MAX_WORKERS", 2))


# Hierarchical Summarization Logic

SECTION_GROUP_SIZE = int(os.getenv("SECTION_GROUP_SIZE", 6))

LOW_COVERAGE_THRESHOLD = float(os.getenv("LOW_COVERAGE_THRESHOLD", 80.0))
