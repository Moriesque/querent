"""All settings come from environment variables: Vercel project settings in production,
your shell or an optional .env file locally. No file is required."""
import os


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


DATABASE_URL = os.getenv("DATABASE_URL", "")
READER_DATABASE_URL = os.getenv("READER_DATABASE_URL", "")
IP_HASH_SALT = os.getenv("IP_HASH_SALT", "change-me")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

LIMIT_PER_HOUR = _int("LIMIT_PER_HOUR", 5)
LIMIT_PER_DAY = _int("LIMIT_PER_DAY", 20)
GLOBAL_LIMIT_PER_DAY = _int("GLOBAL_LIMIT_PER_DAY", 300)
MAX_QUESTION_CHARS = _int("MAX_QUESTION_CHARS", 300)
MAX_ROWS = _int("MAX_ROWS", 200)


def connect(url: str, **kw):
    """Supabase's transaction pooler (port 6543) does not support prepared statements."""
    import psycopg
    return psycopg.connect(url, prepare_threshold=None, **kw)
