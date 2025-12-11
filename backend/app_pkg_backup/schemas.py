from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List
from .models import UserRole, AppointmentStatus


class UserBase(BaseModel):
    full_name: str
    email: EmailStr


class UserCreate(UserBase):
    password: str
    role: UserRole


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole

    class Config:
        orm_mode = True


class PatientProfileUpdate(BaseModel):
    age: Optional[int] = None
    blood_type: Optional[str] = None
    allergies: Optional[str] = None
    chronic_conditions: Optional[str] = None
    current_medications: Optional[str] = None


class PatientProfileOut(PatientProfileUpdate):
    id: int
    user: UserOut

    class Config:
        orm_mode = True


class DoctorOut(BaseModel):
    id: int
    specialization: Optional[str] = None
    experience_years: Optional[int] = None
    bio: Optional[str] = None
    user: UserOut

    class Config:
        orm_mode = True


class DepartmentCreate(BaseModel):
    name: str
    description: Optional[str] = None


class DepartmentOut(BaseModel):
    id: int
    name: str
    description: Optional[str]

    class Config:
        orm_mode = True


class AppointmentCreate(BaseModel):
    doctor_id: int
    department_id: int
    date_time: datetime


class AppointmentOut(BaseModel):
    id: int
    date_time: datetime
    status: AppointmentStatus
    doctor: DoctorOut
    department: DepartmentOut

    class Config:
        orm_mode = True


class AppointmentSummary(BaseModel):
    id: int
    date_time: datetime
    status: AppointmentStatus
    doctor_name: str
    department_name: str

    class Config:
        orm_mode = True


class TokenOut(BaseModel):
    access_token: str
    token_type: str
    role: UserRole
