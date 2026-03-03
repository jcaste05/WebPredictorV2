"""
Script to initialize the database with default admin user.
Run this once after deploying to create the users table.
"""
import os
from passlib.context import CryptContext

from db.session import engine, SessionLocal, Base
from db.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def init_db():
    Base.metadata.create_all(bind=engine)

    admin_password = os.getenv("ADMIN_PASSWORD", "admin123")
    
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.user == "admin").first()
        if not existing:
            admin = User(
                user="admin",
                password=pwd_context.hash(admin_password),
                role="admin",
            )
            db.add(admin)
            db.commit()
            print("Admin user created successfully")
        else:
            print("Admin user already exists")
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
