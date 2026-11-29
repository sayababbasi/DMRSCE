import sys
from pathlib import Path
import logging
from passlib.context import CryptContext


# Add backend directory to sys.path to allow imports
backend_dir = Path(__file__).parent
sys.path.append(str(backend_dir))



from dotenv import load_dotenv
import os

env_path = backend_dir.parent / "env" / "local.env"
if env_path.exists():
    load_dotenv(env_path, override=True)
    print(f"Loaded environment from {env_path}")
    
from app.db.postgres import init_db, SessionLocal
from app.db.models import User

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Setup hashing locally to avoid importing from app.api which triggers heavy ML imports
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_initial_user():
    db = SessionLocal()
    try:
        username = "admin"
        email = "admin@example.com"
        password = "admin123"
        
        existing_user = db.query(User).filter(User.username == username).first()
        if existing_user:
            logger.info(f"User '{username}' already exists.")
            return

        logger.info(f"Creating user '{username}'...")
        user = User(
            username=username,
            email=email,
            hashed_password=get_password_hash(password),
            is_active=True,
            is_admin=True
        )
        db.add(user)
        db.commit()
        logger.info("--------------------------------------------------")
        logger.info("Admin user created successfully!")
        logger.info(f"Username: {username}")
        logger.info(f"Password: {password}")
        logger.info("--------------------------------------------------")
    except Exception as e:
        logger.error(f"Error creating user: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    create_initial_user()
