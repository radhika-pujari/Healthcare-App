# backend/app.py
from fastapi import FastAPI, HTTPException, Depends, Header, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Text
from sqlalchemy.orm import sessionmaker, declarative_base, relationship, Session
import os

# ---------------------------
# DATABASE (SQLite default)
# ---------------------------
# Use environment variable DATABASE_URL if present, otherwise sqlite file
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./healthcare.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}, future=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------------------
# MODELS
# ---------------------------
class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    users = relationship("User", back_populates="department")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password = Column(String(150), nullable=False)
    role = Column(String(20), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    department = relationship("Department", back_populates="users")

class Appointment(Base):
    __tablename__ = "appointments"
    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    patient_name = Column(String(150), nullable=False)
    patient_id = Column(Integer, nullable=True)
    date_time = Column(String(50), nullable=False)
    doctor = relationship("User", foreign_keys=[doctor_id])
    department = relationship("Department", foreign_keys=[department_id])

# create tables
Base.metadata.create_all(bind=engine)

# seed departments if empty
def seed_departments():
    db = SessionLocal()
    try:
        if db.query(Department).count() == 0:
            names = ["General Medicine","Cardiology","Dermatology","Pediatrics","Orthopedics"]
            for n in names:
                db.add(Department(name=n))
            db.commit()
    finally:
        db.close()
seed_departments()

# ---------------------------
# SCHEMAS
# ---------------------------
class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str
    department_id: Optional[int] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class DepartmentOut(BaseModel):
    id: int
    name: str
    class Config:
        from_attributes = True

class DoctorOut(BaseModel):
    id: int
    full_name: str
    specialization: Optional[str] = None
    department_id: Optional[int] = None
    class Config:
        from_attributes = True

class AppointmentCreate(BaseModel):
    doctor_id: int
    department_id: int
    date_time: str
    patient_name: Optional[str] = "Demo Patient"
    patient_id: Optional[int] = None

class AppointmentOut(BaseModel):
    id: int
    doctor_id: int
    department_id: int
    date_time: str
    patient_name: str
    patient_id: Optional[int]
    class Config:
        from_attributes = True

class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    department_id: Optional[int]
    class Config:
        from_attributes = True

# ---------------------------
# APP + CORS
# ---------------------------
app = FastAPI(title="CareConnect API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------
# simple role dependency
# ---------------------------
def require_role(role: str):
    def _req(x_role: Optional[str] = Header(None)):
        if x_role is None or x_role.upper() != role:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin role required")
    return _req

# ---------------------------
# AUTH
# ---------------------------
@app.post("/auth/register")
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    dept_id = None
    if payload.role == "DOCTOR":
        if payload.department_id is None:
            raise HTTPException(status_code=400, detail="Doctor must select a department")
        d = db.query(Department).filter(Department.id == payload.department_id).first()
        if not d:
            raise HTTPException(status_code=400, detail="Invalid department")
        dept_id = d.id
    user = User(full_name=payload.full_name, email=payload.email, password=payload.password, role=payload.role, department_id=dept_id)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message":"Registered successfully", "user_id": user.id}

@app.post("/auth/login")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or user.password != payload.password:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access_token = f"fake-token-{user.id}"
    return {"access_token": access_token, "token_type": "bearer", "role": user.role, "full_name": user.full_name, "user_id": user.id}

# ---------------------------
# Departments, Doctors, Appointments (public)
# ---------------------------
@app.get("/departments", response_model=List[DepartmentOut])
def get_departments(db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.name).all()

@app.get("/departments/{dept_id}/doctors", response_model=List[DoctorOut])
def get_doctors_by_department(dept_id: int, db: Session = Depends(get_db)):
    d = db.query(Department).filter(Department.id == dept_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Department not found")
    doctors = db.query(User).filter(User.role=="DOCTOR", User.department_id==dept_id).all()
    return [DoctorOut(id=doc.id, full_name=doc.full_name, specialization=d.name, department_id=d.id) for doc in doctors]

@app.post("/appointments", response_model=AppointmentOut)
def create_appointment(payload: AppointmentCreate, db: Session = Depends(get_db)):
    doctor = db.query(User).filter(User.id==payload.doctor_id, User.role=="DOCTOR").first()
    if not doctor:
        raise HTTPException(status_code=400, detail="Invalid doctor")
    dept = db.query(Department).filter(Department.id==payload.department_id).first()
    if not dept:
        raise HTTPException(status_code=400, detail="Invalid department")
    appt = Appointment(doctor_id=doctor.id, department_id=dept.id, date_time=payload.date_time, patient_name=payload.patient_name, patient_id=payload.patient_id)
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return appt

@app.get("/appointments", response_model=List[AppointmentOut])
def list_appointments(db: Session = Depends(get_db)):
    return db.query(Appointment).order_by(Appointment.id.desc()).all()

@app.get("/patient/me/appointments", response_model=List[AppointmentOut])
def my_appointments(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    # frontend should call /patient/me/appointments?user_id=123 or include user_id in query
    if user_id is None:
        return []
    return db.query(Appointment).filter(Appointment.patient_id==user_id).order_by(Appointment.id.desc()).all()

# ---------------------------
# ADMIN endpoints (requires x-role: ADMIN header)
# ---------------------------
admin_required = Depends(require_role("ADMIN"))

@app.get("/admin/departments", response_model=List[DepartmentOut], dependencies=[admin_required])
def admin_list_departments(db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.name).all()

class DepartmentCreate(BaseModel):
    name: str

@app.post("/admin/departments", response_model=DepartmentOut, dependencies=[admin_required])
def admin_create_department(payload: DepartmentCreate, db: Session = Depends(get_db)):
    if db.query(Department).filter(Department.name==payload.name).first():
        raise HTTPException(status_code=400, detail="Department already exists")
    d = Department(name=payload.name)
    db.add(d)
    db.commit()
    db.refresh(d)
    return d

@app.delete("/admin/departments/{id}", status_code=204, dependencies=[admin_required])
def admin_delete_department(id: int, db: Session = Depends(get_db)):
    d = db.query(Department).filter(Department.id==id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Not found")
    db.delete(d)
    db.commit()
    return

@app.get("/admin/doctors", response_model=List[UserOut], dependencies=[admin_required])
def admin_list_doctors(db: Session = Depends(get_db)):
    return db.query(User).filter(User.role=="DOCTOR").all()

@app.get("/admin/patients", response_model=List[UserOut], dependencies=[admin_required])
def admin_list_patients(db: Session = Depends(get_db)):
    return db.query(User).filter(User.role=="PATIENT").all()

@app.get("/admin/appointments", response_model=List[AppointmentOut], dependencies=[admin_required])
def admin_list_appointments(db: Session = Depends(get_db)):
    return db.query(Appointment).order_by(Appointment.id.desc()).all()

@app.delete("/admin/users/{id}", status_code=204, dependencies=[admin_required])
def admin_delete_user(id: int, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id==id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Not found")
    db.delete(u)
    db.commit()
    return

# ---------------------------
# ROOT
# ---------------------------
@app.get("/")
def root():
    return {"message": "CareConnect backend (updated with Admin) is running"}
