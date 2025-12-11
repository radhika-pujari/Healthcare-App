from .database import SessionLocal
from . import models, auth


def seed_initial_data():
    db = SessionLocal()
    try:
        dept_names = [
            "General Medicine",
            "Cardiology",
            "Dermatology",
            "Pediatrics",
            "Orthopedics",
        ]
        for name in dept_names:
            existing = db.query(models.Department).filter(models.Department.name == name).first()
            if not existing:
                db.add(models.Department(name=name, description=f"{name} department"))

        admin_email = "admin@careconnect.com"
        admin = db.query(models.User).filter(models.User.email == admin_email).first()
        if not admin:
            admin = models.User(
                full_name="System Admin",
                email=admin_email,
                password_hash=auth.hash_password("admin123"),
                role=models.UserRole.ADMIN,
            )
            db.add(admin)

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_initial_data()
    print("Seeded admin and departments")
