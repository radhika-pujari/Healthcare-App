from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from .. import models, schemas
from ..deps import get_db, get_current_patient

router = APIRouter()


@router.get("/departments", response_model=List[schemas.DepartmentOut])
def list_departments_for_booking(db: Session = Depends(get_db)):
    return db.query(models.Department).all()


@router.get("/departments/{department_id}/doctors")
def list_doctors_by_department(department_id: int, db: Session = Depends(get_db)):
    dept = db.query(models.Department).filter(models.Department.id == department_id).first()
    if not dept:
        raise HTTPException(404, "Department not found")

    doctors = (
        db.query(models.Doctor)
        .join(models.User, models.User.id == models.Doctor.user_id)
        .filter(models.Doctor.specialization == dept.name)
        .all()
    )
    result = []
    for doc in doctors:
        result.append(
            {
                "id": doc.id,
                "specialization": doc.specialization,
                "experience_years": doc.experience_years,
                "bio": doc.bio,
                "user": {
                    "id": doc.user.id,
                    "full_name": doc.user.full_name,
                    "email": doc.user.email,
                },
            }
        )
    return result


@router.post("/", response_model=schemas.AppointmentOut)
def book_appointment(
    appt_in: schemas.AppointmentCreate,
    patient: models.Patient = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    doctor = db.query(models.Doctor).filter(models.Doctor.id == appt_in.doctor_id).first()
    if not doctor:
        raise HTTPException(404, "Doctor not found")

    dept = db.query(models.Department).filter(models.Department.id == appt_in.department_id).first()
    if not dept:
        raise HTTPException(404, "Department not found")

    appt = models.Appointment(
        patient_id=patient.id,
        doctor_id=doctor.id,
        department_id=dept.id,
        date_time=appt_in.date_time,
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)

    return appt
