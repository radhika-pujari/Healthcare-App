from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from .. import models, schemas
from ..deps import get_db, get_current_admin

router = APIRouter()


@router.post("/departments", response_model=schemas.DepartmentOut)
def create_department(
    dept_in: schemas.DepartmentCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(get_current_admin),
):
    existing = db.query(models.Department).filter(models.Department.name == dept_in.name).first()
    if existing:
        raise HTTPException(400, "Department already exists")
    dept = models.Department(name=dept_in.name, description=dept_in.description)
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


@router.get("/departments", response_model=List[schemas.DepartmentOut])
def list_departments(
    db: Session = Depends(get_db), admin: models.User = Depends(get_current_admin)
):
    return db.query(models.Department).all()


@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db), admin: models.User = Depends(get_current_admin)
):
    users_count = db.query(models.User).count()
    doctors_count = db.query(models.Doctor).count()
    patients_count = db.query(models.Patient).count()
    appts_count = db.query(models.Appointment).count()
    return {
        "total_users": users_count,
        "total_doctors": doctors_count,
        "total_patients": patients_count,
        "total_appointments": appts_count,
    }
