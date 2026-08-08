# crud.py

from sqlalchemy.orm import Session
from datetime import date, datetime
import models
import os
import shutil


# ─────────────────────────────────────────
# USER OPERATIONS
# ─────────────────────────────────────────

def get_user_by_name(db: Session, name: str):
    return db.query(models.User).filter(models.User.name == name).first()


def create_user(db: Session, name: str, pin: str):
    new_user = models.User(name=name, pin=pin, created_at=date.today())
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def verify_pin(db: Session, user_id: int, pin: str) -> bool:
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return False
    return user.pin == pin


# ─────────────────────────────────────────
# VEHICLE OPERATIONS
# ─────────────────────────────────────────

def get_vehicles_by_owner(db: Session, owner_id: int):
    return db.query(models.Vehicle).filter(
        models.Vehicle.owner_id == owner_id
    ).all()


def get_vehicle_by_id(db: Session, vehicle_id: int):
    return db.query(models.Vehicle).filter(
        models.Vehicle.id == vehicle_id
    ).first()


def create_vehicle(db: Session, owner_id: int, data: dict):
    data["last_updated"] = datetime.now()
    vehicle = models.Vehicle(owner_id=owner_id, **data)
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


def update_vehicle(db: Session, vehicle_id: int, data: dict):
    data["last_updated"] = datetime.now()
    db.query(models.Vehicle).filter(
        models.Vehicle.id == vehicle_id
    ).update(data)
    db.commit()


def delete_vehicle(db: Session, vehicle_id: int):
    vehicle = get_vehicle_by_id(db, vehicle_id)
    if vehicle:
        db.delete(vehicle)
        db.commit()


# ─────────────────────────────────────────
# DRIVER LOG OPERATIONS
# ─────────────────────────────────────────

def get_driver_logs(db: Session, vehicle_id: int, limit: int = 10):
    return db.query(models.DriverLog)\
             .filter(models.DriverLog.vehicle_id == vehicle_id)\
             .order_by(models.DriverLog.logged_at.desc())\
             .limit(limit).all()


def add_driver_log(db: Session, vehicle_id: int, data: dict):
    log = models.DriverLog(vehicle_id=vehicle_id, **data)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def delete_driver_log(db: Session, log_id: int, owner_user_id: int):
    log = db.query(models.DriverLog).filter(
        models.DriverLog.id == log_id
    ).first()
    if not log:
        return
    vehicle = get_vehicle_by_id(db, log.vehicle_id)
    if vehicle and vehicle.owner_id == owner_user_id:
        db.delete(log)
        db.commit()


# ─────────────────────────────────────────
# FUEL LOG OPERATIONS
# ─────────────────────────────────────────

def get_fuel_logs(db: Session, vehicle_id: int, limit: int = 5):
    return db.query(models.FuelLog)\
             .filter(models.FuelLog.vehicle_id == vehicle_id)\
             .order_by(models.FuelLog.logged_at.desc())\
             .limit(limit).all()


def add_fuel_log(db: Session, vehicle_id: int, data: dict):
    log = models.FuelLog(vehicle_id=vehicle_id, **data)
    db.add(log)
    db.commit()
    db.refresh(log)

    # Auto-update the last fuel snapshot on the vehicle card
    db.query(models.Vehicle).filter(
        models.Vehicle.id == vehicle_id
    ).update({
        "last_fuel_date": data.get("fuel_date"),
        "last_fuel_cost": data.get("cost"),
        "last_fuel_litres": data.get("litres"),
        "last_updated": datetime.now()
    })
    db.commit()
    return log


def delete_fuel_log(db: Session, log_id: int, owner_user_id: int):
    log = db.query(models.FuelLog).filter(
        models.FuelLog.id == log_id
    ).first()
    if not log:
        return
    vehicle = get_vehicle_by_id(db, log.vehicle_id)
    if vehicle and vehicle.owner_id == owner_user_id:
        db.delete(log)
        db.commit()


# ─────────────────────────────────────────
# DOCUMENT OPERATIONS
# ─────────────────────────────────────────

UPLOAD_DIR = "uploads"


def get_upload_path(vehicle_id: int) -> str:
    """Returns the upload folder path for a vehicle, creates it if needed."""
    path = os.path.join(UPLOAD_DIR, f"vehicle_{vehicle_id}")
    os.makedirs(path, exist_ok=True)
    return path


def save_document(db: Session, vehicle_id: int,
                  original_name: str, filename: str, tag: str):
    doc = models.VehicleDocument(
        vehicle_id=vehicle_id,
        filename=filename,
        original_name=original_name,
        tag=tag
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def get_documents(db: Session, vehicle_id: int):
    return db.query(models.VehicleDocument).filter(
        models.VehicleDocument.vehicle_id == vehicle_id
    ).order_by(models.VehicleDocument.uploaded_at.desc()).all()


def delete_document(db: Session, doc_id: int, owner_user_id: int):
    doc = db.query(models.VehicleDocument).filter(
        models.VehicleDocument.id == doc_id
    ).first()
    if not doc:
        return
    vehicle = get_vehicle_by_id(db, doc.vehicle_id)
    if vehicle and vehicle.owner_id == owner_user_id:
        # Delete the actual file from disk too
        file_path = os.path.join(
            get_upload_path(doc.vehicle_id), doc.filename
        )
        if os.path.exists(file_path):
            os.remove(file_path)
        db.delete(doc)
        db.commit()