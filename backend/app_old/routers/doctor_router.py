from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models
from ..deps import get_db, get_current_doctor

router = APIRouter()


@router.get("/me/appointments")
def get_doctor_appointments(
    doctor: models.Doctor = Depends(get_current_doctor),
    db: Session = Depends(get_db),
):
    appts = (
        db.query(models.Appointment)
        .filter(models.Appointment.doctor_id == doctor.id)
        .order_by(models.Appointment.date_time.desc())
        .all()
    )
    result = []
    for appt in appts:
        patient = appt.patient
        result.append(
            {
                "id": appt.id,
                "date_time": appt.date_time,
                "status": appt.status,
                "patient_name": patient.user.full_name if patient and patient.user else "Unknown",
            }
        )
    return result


@router.get("/appointments/{appointment_id}")
def get_appointment_details(
    appointment_id: int,
    doctor: models.Doctor = Depends(get_current_doctor),
    db: Session = Depends(get_db),
):
    appt = (
        db.query(models.Appointment)
        .filter(models.Appointment.id == appointment_id, models.Appointment.doctor_id == doctor.id)
        .first()
    )
    if not appt:
        raise HTTPException(404, "Appointment not found")

    patient = appt.patient
    return {
        "id": appt.id,
        "date_time": appt.date_time,
        "status": appt.status,
        "patient": {
            "name": patient.user.full_name if patient and patient.user else "Unknown",
            "age": patient.age,
            "blood_type": patient.blood_type,
            "allergies": patient.allergies,
            "chronic_conditions": patient.chronic_conditions,
            "current_medications": patient.current_medications,
        },
    }
