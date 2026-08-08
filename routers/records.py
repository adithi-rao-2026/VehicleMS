# routers/records.py

from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from datetime import date, datetime
import crud
import os
import uuid

router = APIRouter()
templates = Jinja2Templates(directory="templates")


def get_user(request: Request):
    return request.session.get("user_id")


# ─────────────────────────────────────────
# MAIN RECORDS TAB
# ─────────────────────────────────────────

@router.get("/records", response_class=HTMLResponse)
def records_tab(request: Request, db: Session = Depends(get_db)):
    user_id = get_user(request)
    if not user_id:
        return RedirectResponse(url="/", status_code=302)

    vehicles = crud.get_vehicles_by_owner(db, user_id)

    for v in vehicles:
        v.driver_logs = crud.get_driver_logs(db, v.id, limit=10)
        v.fuel_logs = crud.get_fuel_logs(db, v.id, limit=5)
        v.documents = crud.get_documents(db, v.id)

        # Build expiry summary for this vehicle
        today = date.today()
        expiry_items = []

        checks = [
            ("Insurance",    v.insurance_expiry),
            ("FC",           v.fc_due_date),
            ("Emission Test",v.emission_test_due),
            ("Service",      v.next_service_date),
            ("Tax",          v.tax_due_date),
            ("Driver 1 Licence", v.driver1_licence_expiry),
            ("Driver 2 Licence", v.driver2_licence_expiry),
        ]

        for label, due_date in checks:
            if not due_date:
                continue
            days = (due_date - today).days
            if days < 0:
                status = "expired"
            elif days <= 7:
                status = "critical"
            elif days <= 30:
                status = "warning"
            else:
                status = "ok"

            expiry_items.append({
                "label": label,
                "due_date": due_date,
                "days": days,
                "status": status
            })

        # Sort by urgency — most overdue first
        expiry_items.sort(key=lambda x: x["days"])
        v.expiry_summary = expiry_items

    return templates.TemplateResponse("records.html", {
        "request": request,
        "vehicles": vehicles,
        "user_name": request.session.get("user_name")
    })


# ─────────────────────────────────────────
# DRIVER LOG
# ─────────────────────────────────────────

@router.post("/records/driver/{vehicle_id}")
def add_driver_log(
    vehicle_id: int,
    request: Request,
    db: Session = Depends(get_db),
    driver_name: str = Form(...),
    driven_date: str = Form(""),
    note: str = Form("")
):
    user_id = get_user(request)
    vehicle = crud.get_vehicle_by_id(db, vehicle_id)

    if not vehicle or vehicle.owner_id != user_id:
        return RedirectResponse(url="/records", status_code=302)

    data = {
        "driver_name": driver_name.strip(),
        "driven_date": date.fromisoformat(driven_date) if driven_date else None,
        "note": note.strip() or None,
        "logged_at": datetime.now()
    }
    crud.add_driver_log(db, vehicle_id, data)
    return RedirectResponse(url="/records", status_code=302)


@router.post("/records/driver/delete/{log_id}")
def delete_driver_log(
    log_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = get_user(request)
    if user_id:
        crud.delete_driver_log(db, log_id, user_id)
    return RedirectResponse(url="/records", status_code=302)


# ─────────────────────────────────────────
# FUEL LOG
# ─────────────────────────────────────────

@router.post("/records/fuel/{vehicle_id}")
def add_fuel_log(
    vehicle_id: int,
    request: Request,
    db: Session = Depends(get_db),
    fuel_date: str = Form(""),
    litres: str = Form(""),
    cost: str = Form("")
):
    user_id = get_user(request)
    vehicle = crud.get_vehicle_by_id(db, vehicle_id)

    if not vehicle or vehicle.owner_id != user_id:
        return RedirectResponse(url="/records", status_code=302)

    def pf(s):
        try:
            return float(s) if s else None
        except ValueError:
            return None

    data = {
        "fuel_date": date.fromisoformat(fuel_date) if fuel_date else None,
        "litres": pf(litres),
        "cost": pf(cost),
        "logged_at": datetime.now()
    }
    crud.add_fuel_log(db, vehicle_id, data)
    return RedirectResponse(url="/records", status_code=302)


@router.post("/records/fuel/delete/{log_id}")
def delete_fuel_log(
    log_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = get_user(request)
    if user_id:
        crud.delete_fuel_log(db, log_id, user_id)
    return RedirectResponse(url="/records", status_code=302)


# ─────────────────────────────────────────
# DOCUMENT UPLOAD / DOWNLOAD / DELETE
# ─────────────────────────────────────────

ALLOWED_EXTENSIONS = {
    ".pdf", ".jpg", ".jpeg", ".png",
    ".doc", ".docx", ".xls", ".xlsx"
}

TAGS = ["Insurance", "RC", "FC", "Emission", "Licence", "Service", "Tax", "Other"]


@router.post("/records/document/{vehicle_id}")
async def upload_document(
    vehicle_id: int,
    request: Request,
    db: Session = Depends(get_db),
    tag: str = Form("Other"),
    file: UploadFile = File(...)
):
    user_id = get_user(request)
    vehicle = crud.get_vehicle_by_id(db, vehicle_id)

    if not vehicle or vehicle.owner_id != user_id:
        return RedirectResponse(url="/records", status_code=302)

    # Validate extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return RedirectResponse(url="/records", status_code=302)

    # Generate unique filename to avoid collisions
    unique_filename = f"{uuid.uuid4().hex}{ext}"
    upload_path = crud.get_upload_path(vehicle_id)
    file_path = os.path.join(upload_path, unique_filename)

    # Save file to disk
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    # Save record to DB
    crud.save_document(
        db,
        vehicle_id=vehicle_id,
        original_name=file.filename,
        filename=unique_filename,
        tag=tag
    )

    return RedirectResponse(url="/records", status_code=302)


@router.get("/records/document/download/{doc_id}")
def download_document(
    doc_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = get_user(request)
    doc = db.query(__import__('models').VehicleDocument).filter(
        __import__('models').VehicleDocument.id == doc_id
    ).first()

    if not doc:
        return RedirectResponse(url="/records", status_code=302)

    vehicle = crud.get_vehicle_by_id(db, doc.vehicle_id)
    if not vehicle or vehicle.owner_id != user_id:
        return RedirectResponse(url="/records", status_code=302)

    file_path = os.path.join(crud.get_upload_path(doc.vehicle_id), doc.filename)

    if not os.path.exists(file_path):
        return RedirectResponse(url="/records", status_code=302)

    return FileResponse(
        path=file_path,
        filename=doc.original_name,
        media_type="application/octet-stream"
    )


@router.post("/records/document/delete/{doc_id}")
def delete_document(
    doc_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = get_user(request)
    if user_id:
        crud.delete_document(db, doc_id, user_id)
    return RedirectResponse(url="/records", status_code=302)