import sys
from pathlib import Path
from dotenv import load_dotenv

backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

env_path = backend_dir.parent / "env" / "local.env"
if env_path.exists():
    encodings = ['utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be', 'latin-1']
    for encoding in encodings:
        try:
            with open(env_path, 'r', encoding=encoding) as f:
                load_dotenv(stream=f, override=True)
            print(f"Loaded environment variables from: {env_path} (encoding: {encoding})")
            break
        except:
            continue

from sqlalchemy.orm import Session
from app.db.postgres import SessionLocal
from app.db import models
from app.api.auth import get_password_hash

def create_admin_user():
    """Create default admin user if it doesn't exist"""
    db: Session = SessionLocal()
    try:
        # Check if admin user exists
        admin = db.query(models.User).filter(models.User.username == "admin").first()
        
        if admin:
            print(f"✓ Admin user already exists: {admin.username} ({admin.email})")
            return
        
        # Create admin user
        print("Creating admin user...")
        hashed_password = get_password_hash("admin123")
        
        admin_user = models.User(
            username="admin",
            email="admin@dmrsce.local",
            hashed_password=hashed_password,
            is_active=True
        )
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print(f"✓ Admin user created successfully!")
        print(f"  Username: admin")
        print(f"  Email: admin@dmrsce.local")
        print(f"  Password: admin123")
        print(f"  ID: {admin_user.id}")
        
    except Exception as e:
        print(f"✗ Error creating admin user: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    create_admin_user()
