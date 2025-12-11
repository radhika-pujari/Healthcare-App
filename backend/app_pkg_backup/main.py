from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, List

# -------------------------------------------------
# SIMPLE IN-MEMORY DATA (NO DATABASE NEEDED)
# -------------------------------------------------

# Departments are fixed
DEPARTMENTS = [
    {"id": 1, "name": "General Medicine"},
    {"id": 2, "name": "Cardiology"},
    {"id": 3, "name": "Dermatology"},
    {"id": 4, "name": "Pediatrics"},
    {"id": 5, "name": "Orthopedics"},
]

# Users & appointments will be stored while server is running
fake_users = []          # list of dicts: {id, full_name, email, password, role, department_id}
fake_appointments = []   # list of dicts: {id, doctor_id, department_id, date_time, patient_name}

next_user_id = 1
next_appointment_id = 1

app = FastAPI(title="CareConnect API", version="1.0.0")

# -------------------------------------------------
# CORS – OPEN FOR LOCAL FRONTEND (5173, 5174, etc.)
# -------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # allow any origin for this project demo
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------
# Pydantic Schemas
# -------------------------------------------------
class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str                   # "PATIENT" | "DOCTOR" | "ADMIN"
    department_id: Optional[int] = None   # Only for doctors


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AppointmentCreate(BaseModel):
    doctor_id: int
    department_id: int
    date_time: str              # keep as string (ISO from frontend)


class DepartmentOut(BaseModel):
    id: int
    name: str


class DoctorOut(BaseModel):
    id: int
    full_name: str
    specialization: str
    department_id: int


class AppointmentOut(BaseModel):
    id: int
    doctor_id: int
    department_id: int
    date_time: str
    patient_name: str


# -------------------------------------------------
# AUTH ENDPOINTS
# -------------------------------------------------

@app.post("/auth/register")
def register_user(payload: RegisterRequest):
    global next_user_id

    # check if email already exists
    for u in fake_users:
        if u["email"] == payload.email:
            raise HTTPException(
                status_code=400,
                detail="Email already registered",
            )

    # if doctor, ensure department is provided
    department_id = payload.department_id
    if payload.role == "DOCTOR":
        if department_id is None:
            raise HTTPException(
                status_code=400,
                detail="Doctor must select a department",
            )
        if not any(d["id"] == department_id for d in DEPARTMENTS):
            raise HTTPException(
                status_code=400,
                detail="Invalid department id",
            )
    else:
        department_id = None

    user = {
        "id": next_user_id,
        "full_name": payload.full_name,
        "email": payload.email,
        "password": payload.password,   # plain text for demo (OK for college project)
        "role": payload.role,
        "department_id": department_id,
    }
    fake_users.append(user)
    next_user_id += 1

    print(">>> Registered user:", user)

    return {"message": "Registered successfully"}


@app.post("/auth/login")
def login_user(payload: LoginRequest):
    for u in fake_users:
        if u["email"] == payload.email and u["password"] == payload.password:
            # fake token for UI only
            access_token = f"fake-token-{u['id']}"
            return {
                "access_token": access_token,
                "token_type": "bearer",
                "role": u["role"],
                "full_name": u["full_name"],
                "user_id": u["id"],
            }

    raise HTTPException(
        status_code=401,
        detail="Invalid email or password",
    )


# -------------------------------------------------
# DEPARTMENTS & DOCTORS ENDPOINTS
# -------------------------------------------------

@app.get("/departments", response_model=List[DepartmentOut])
def get_departments():
    return DEPARTMENTS


@app.get("/departments/{dept_id}/doctors", response_model=List[DoctorOut])
def get_doctors_by_department(dept_id: int):
    # department must exist
    if not any(d["id"] == dept_id for d in DEPARTMENTS):
        raise HTTPException(status_code=404, detail="Department not found")

    doctors = []
    for u in fake_users:
        if u["role"] == "DOCTOR" and u["department_id"] == dept_id:
            # Use department name as specialization for demo
            dept_name = next(
                (d["name"] for d in DEPARTMENTS if d["id"] == dept_id),
                "Doctor",
            )
            doctors.append(
                {
                    "id": u["id"],
                    "full_name": u["full_name"],
                    "specialization": dept_name,
                    "department_id": dept_id,
                }
            )

    return doctors


# -------------------------------------------------
# APPOINTMENTS ENDPOINTS
# -------------------------------------------------

@app.post("/appointments", response_model=AppointmentOut)
def create_appointment(payload: AppointmentCreate):
    global next_appointment_id

    # basic validation
    doctor = next((u for u in fake_users if u["id"] == payload.doctor_id and u["role"] == "DOCTOR"), None)
    if not doctor:
        raise HTTPException(status_code=400, detail="Invalid doctor_id")

    if not any(d["id"] == payload.department_id for d in DEPARTMENTS):
        raise HTTPException(status_code=400, detail="Invalid department_id")

    appt = {
        "id": next_appointment_id,
        "doctor_id": payload.doctor_id,
        "department_id": payload.department_id,
        "date_time": payload.date_time,
        # for demo we don't track logged-in patient, set static name or extend later
        "patient_name": "Demo Patient",
    }
    fake_appointments.append(appt)
    next_appointment_id += 1

    print(">>> Created appointment:", appt)

    return appt


@app.get("/appointments", response_model=List[AppointmentOut])
def list_appointments():
    return fake_appointments


# -------------------------------------------------
# ROOT
# -------------------------------------------------

@app.get("/")
def root():
    return {"message": "CareConnect backend is running (in-memory mode)"}
