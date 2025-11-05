from typing import Generator
from database import SessionLocal

def get_db() -> Generator:
    """Yield a fresh session, guarantee commit/rollback/close."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()