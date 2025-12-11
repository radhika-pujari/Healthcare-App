from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from .. import models, schemas
from ..deps import get_db, get_current_patient

router = APIRouter()


@router.get("/me/profile", response_model=schemas.PatientProfileOut)
def get_my_profile(
    patient: models.Patient = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    db.refresh(patient)
    return patient


@router.put("/me/profile", response_model=schemas.PatientProfileOut)
def update_my_profile(
    profile_in: schemas.PatientProfileUpdate,
    patient: models.Patient = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    for field, value in profile_in.dict(exclude_unset=True).items():
        setattr(patient, field, value)
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@router.get("/me/appointments", response_model=List[schemas.AppointmentSummary])
def get_my_appointments(
    patient: models.Patient = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    appts = (
        db.query(models.Appointment, models.Doctor, models.Department)
        .join(models.Doctor, models.Appointment.doctor_id == models.Doctor.id)
        .join(models.Department, models.Appointment.department_id == models.Department.id)
        .filter(models.Appointment.patient_id == patient.id)
        .order_by(models.Appointment.date_time.desc())
        .all()
    )

    result: List[schemas.AppointmentSummary] = []
    for appt, doctor, dept in appts:
        result.append(
            schemas.AppointmentSummary(
                id=appt.id,
                date_time=appt.date_time,
                status=appt.status,
                doctor_name=doctor.user.full_name if doctor.user else "Unknown",
                department_name=dept.name,
            )
        )
    return result
