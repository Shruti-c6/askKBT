import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')


def _get_or_create_secret_key() -> str:
    env_key = os.getenv('SECRET_KEY')
    if env_key:
        return env_key
    secret_file = BASE_DIR / 'data' / '.secret_key'
    secret_file.parent.mkdir(parents=True, exist_ok=True)
    if secret_file.exists():
        return secret_file.read_text(encoding='utf-8').strip()
    generated = secrets.token_hex(32)
    secret_file.write_text(generated, encoding='utf-8')
    return generated


class Config:
    BASE_DIR = BASE_DIR
    DATA_DIR = BASE_DIR / 'data'
    UPLOAD_DIR = DATA_DIR / 'uploads'
    VECTOR_DIR = DATA_DIR / 'vector_index'
    DB_PATH = DATA_DIR / 'askkbt.db'

    SECRET_KEY = _get_or_create_secret_key()
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', f'sqlite:///{DB_PATH}')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'false').lower() == 'true'

    # File uploads (PDF Chat & Admin knowledge PDFs)
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_UPLOAD_MB', '10')) * 1024 * 1024
    ALLOWED_EXTENSIONS = {'pdf'}

    # Rate limiting (requests per window)
    CHAT_RATE_LIMIT = int(os.getenv('CHAT_RATE_LIMIT', '30'))
    CHAT_RATE_WINDOW = int(os.getenv('CHAT_RATE_WINDOW', '60'))
    UPLOAD_RATE_LIMIT = int(os.getenv('UPLOAD_RATE_LIMIT', '10'))
    UPLOAD_RATE_WINDOW = int(os.getenv('UPLOAD_RATE_WINDOW', '60'))
    LOGIN_RATE_LIMIT = int(os.getenv('LOGIN_RATE_LIMIT', '8'))
    LOGIN_RATE_WINDOW = int(os.getenv('LOGIN_RATE_WINDOW', '300'))

    # RAG / Chunking
    CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', '750'))
    CHUNK_OVERLAP = int(os.getenv('CHUNK_OVERLAP', '140'))
    TOP_K_RESULTS = int(os.getenv('TOP_K_RESULTS', '5'))

    # LLM Providers (configured via environment variables; never expose in frontend)
    LLM_PROVIDER = os.getenv('LLM_PROVIDER', 'auto').lower()  # auto | gemini | openai | ollama | local
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '').strip()
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash').strip()
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '').strip()
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o-mini').strip()
    OPENAI_BASE_URL = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1').strip()
    OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', '').strip()
    OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.2').strip()

    # Optional cloud embedding provider
    EMBEDDING_PROVIDER = os.getenv('EMBEDDING_PROVIDER', 'local').lower()  # local | gemini | openai

    # Admin bootstrap (read from env; never hardcoded in source)
    ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin').strip()
    ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', '').strip()

    # Official site reference
    OFFICIAL_SITE_URL = 'https://kbtcoe.org/'

    @classmethod
    def ensure_dirs(cls) -> None:
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        cls.VECTOR_DIR.mkdir(parents=True, exist_ok=True)
