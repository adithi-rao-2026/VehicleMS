# routers/vehicles.py

from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from datetime import date, datetime
from notifications import check_due_dates, send_alert_email
import crud

router = APIRouter()
templates = Jinja2Templates(directory="templates")


def get_current_user(request: Request):
    return request.session.get("user_id")


def calculate_status(expiry_date):
    if not expiry_date:
        return "unknown"
    days_left = (expiry_date - date.today()).days
    if days_left < 0:
        return "expired"
    elif days_left <= 7:
        return "critical"
    elif days_left <= 30:
        return "warning"
    return "ok"


def days_left(expiry_date):
    if not expiry_date:
        return None
    return (expiry_date - date.today()).days


def expiry_colour(days):
    if days is None:
        return None
    if days > 30:
        return None
    if days < 0:
        return "rgb(255, 179, 184)"
    ratio = 1 - (days / 30)
    r = 255
    g = int(249 + (100 - 249) * ratio)
    b = int(196 + (80 - 196) * ratio)
    return f"rgb({r},{g},{b})"


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    user_id = get_current_user(request)
    if not user_id:
        return RedirectResponse(url="/", status_code=302)

    vehicles = crud.get_vehicles_by_owner(db, user_id)

    for v in vehicles:
        v.insurance_status = calculate_status(v.insurance_expiry)
        v.fc_status = calculate_status(v.fc_due_date)
        v.emission_status = calculate_status(v.emission_test_due)
        v.service_status = calculate_status(v.next_service_date)
        v.tax_status = calculate_status(v.tax_due_date)
        v.driver1_licence_status = calculate_status(v.driver1_licence_expiry)
        v.driver2_licence_status = calculate_status(v.driver2_licence_expiry)

        v.insurance_days = days_left(v.insurance_expiry)
        v.fc_days = days_left(v.fc_due_date)
        v.emission_days = days_left(v.emission_test_due)
        v.service_days = days_left(v.next_service_date)
        v.tax_days = days_left(v.tax_due_date)
        v.driver1_licence_days = days_left(v.driver1_licence_expiry)
        v.driver2_licence_days = days_left(v.driver2_licence_expiry)

        v.insurance_colour = expiry_colour(v.insurance_days)
        v.fc_colour = expiry_colour(v.fc_days)
        v.emission_colour = expiry_colour(v.emission_days)
        v.service_colour = expiry_colour(v.service_days)
        v.tax_colour = expiry_colour(v.tax_days)
        v.driver1_colour = expiry_colour(v.driver1_licence_days)
        v.driver2_colour = expiry_colour(v.driver2_licence_days)

    colours = {}
    for v in vehicles:
        colours[v.id] = {
            "insurance": expiry_colour(days_left(v.insurance_expiry)),
            "fc":        expiry_colour(days_left(v.fc_due_date)),
            "emission":  expiry_colour(days_left(v.emission_test_due)),
            "service":   expiry_colour(days_left(v.next_service_date)),
            "tax":       expiry_colour(days_left(v.tax_due_date)),
            "driver1":   expiry_colour(days_left(v.driver1_licence_expiry)),
            "driver2":   expiry_colour(days_left(v.driver2_licence_expiry)),
        }

    alerts = check_due_dates(vehicles)
    send_alert_email(request.session.get("user_name"), alerts)

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "vehicles": vehicles,
        "user_name": request.session.get("user_name"),
        "alerts": alerts,
        "colours": colours
    })

@router.get("/vehicle/new", response_class=HTMLResponse)
def new_vehicle_form(request: Request):
    user_id = get_current_user(request)
    if not user_id:
        return RedirectResponse(url="/", status_code=302)
    return templates.TemplateResponse("vehicle_form.html", {
        "request": request,
        "vehicle": None,
        "user_name": request.session.get("user_name")
    })


def parse_date(s):
    return date.fromisoformat(s) if s else None


def parse_float(s):
    try:
        return float(s) if s else None
    except ValueError:
        return None


def build_vehicle_data(kwargs: dict) -> dict:
    return {
        "vehicle_number":         kwargs.get("vehicle_number"),
        "registration_number":    kwargs.get("registration_number") or None,
        "purchase_date":          parse_date(kwargs.get("purchase_date")),
        "odometer_reading":       parse_float(kwargs.get("odometer_reading")),
        "odometer_date":          parse_date(kwargs.get("odometer_date")),
        "notes":                  kwargs.get("notes") or None,
        "driver1_name":           kwargs.get("driver1_name") or None,
        "driver1_licence":        kwargs.get("driver1_licence") or None,
        "driver1_licence_expiry": parse_date(kwargs.get("driver1_licence_expiry")),
        "driver2_name":           kwargs.get("driver2_name") or None,
        "driver2_licence":        kwargs.get("driver2_licence") or None,
        "driver2_licence_expiry": parse_date(kwargs.get("driver2_licence_expiry")),
        "emission_test_due":      parse_date(kwargs.get("emission_test_due")),
        "fc_done_date":           parse_date(kwargs.get("fc_done_date")),
        "fc_due_date":            parse_date(kwargs.get("fc_due_date")),
        "insurance_number":       kwargs.get("insurance_number") or None,
        "insurance_expiry":       parse_date(kwargs.get("insurance_expiry")),
        "insurance_cost":         parse_float(kwargs.get("insurance_cost")),
        "last_service_date":      parse_date(kwargs.get("last_service_date")),
        "next_service_date":      parse_date(kwargs.get("next_service_date")),
        "service_cost":           parse_float(kwargs.get("service_cost")),
        "tax_amount":             parse_float(kwargs.get("tax_amount")),
        "tax_paid_date":          parse_date(kwargs.get("tax_paid_date")),
        "tax_due_date":           parse_date(kwargs.get("tax_due_date")),
        "last_fuel_date":         parse_date(kwargs.get("last_fuel_date")),
        "last_fuel_cost":         parse_float(kwargs.get("last_fuel_cost")),
        "last_fuel_litres":       parse_float(kwargs.get("last_fuel_litres")),
    }


@router.post("/vehicle/new")
async def create_vehicle(
    request: Request,
    db: Session = Depends(get_db),
    vehicle_number: str = Form(...),
    registration_number: str = Form(""),
    purchase_date: str = Form(""),
    odometer_reading: str = Form(""),
    odometer_date: str = Form(""),
    notes: str = Form(""),
    driver1_name: str = Form(""),
    driver1_licence: str = Form(""),
    driver1_licence_expiry: str = Form(""),
    driver2_name: str = Form(""),
    driver2_licence: str = Form(""),
    driver2_licence_expiry: str = Form(""),
    emission_test_due: str = Form(""),
    fc_done_date: str = Form(""),
    fc_due_date: str = Form(""),
    insurance_number: str = Form(""),
    insurance_expiry: str = Form(""),
    insurance_cost: str = Form(""),
    last_service_date: str = Form(""),
    next_service_date: str = Form(""),
    service_cost: str = Form(""),
    tax_amount: str = Form(""),
    tax_paid_date: str = Form(""),
    tax_due_date: str = Form(""),
    last_fuel_date: str = Form(""),
    last_fuel_cost: str = Form(""),
    last_fuel_litres: str = Form(""),
):
    user_id = get_current_user(request)
    if not user_id:
        return RedirectResponse(url="/", status_code=302)
    data = build_vehicle_data(locals())
    crud.create_vehicle(db, user_id, data)
    return RedirectResponse(url="/dashboard", status_code=302)


@router.get("/vehicle/{vehicle_id}/edit", response_class=HTMLResponse)
def edit_vehicle_form(
    vehicle_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = get_current_user(request)
    if not user_id:
        return RedirectResponse(url="/", status_code=302)
    vehicle = crud.get_vehicle_by_id(db, vehicle_id)
    if not vehicle or vehicle.owner_id != user_id:
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("vehicle_form.html", {
        "request": request,
        "vehicle": vehicle,
        "user_name": request.session.get("user_name")
    })


@router.post("/vehicle/{vehicle_id}/edit")
async def update_vehicle(
    vehicle_id: int,
    request: Request,
    db: Session = Depends(get_db),
    vehicle_number: str = Form(...),
    registration_number: str = Form(""),
    purchase_date: str = Form(""),
    odometer_reading: str = Form(""),
    odometer_date: str = Form(""),
    notes: str = Form(""),
    driver1_name: str = Form(""),
    driver1_licence: str = Form(""),
    driver1_licence_expiry: str = Form(""),
    driver2_name: str = Form(""),
    driver2_licence: str = Form(""),
    driver2_licence_expiry: str = Form(""),
    emission_test_due: str = Form(""),
    fc_done_date: str = Form(""),
    fc_due_date: str = Form(""),
    insurance_number: str = Form(""),
    insurance_expiry: str = Form(""),
    insurance_cost: str = Form(""),
    last_service_date: str = Form(""),
    next_service_date: str = Form(""),
    service_cost: str = Form(""),
    tax_amount: str = Form(""),
    tax_paid_date: str = Form(""),
    tax_due_date: str = Form(""),
    last_fuel_date: str = Form(""),
    last_fuel_cost: str = Form(""),
    last_fuel_litres: str = Form(""),
):
    user_id = get_current_user(request)
    vehicle = crud.get_vehicle_by_id(db, vehicle_id)
    if not vehicle or vehicle.owner_id != user_id:
        return RedirectResponse(url="/dashboard", status_code=302)
    data = build_vehicle_data(locals())
    crud.update_vehicle(db, vehicle_id, data)
    return RedirectResponse(url="/dashboard", status_code=302)


@router.post("/vehicle/{vehicle_id}/delete")
def delete_vehicle(
    vehicle_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = get_current_user(request)
    vehicle = crud.get_vehicle_by_id(db, vehicle_id)
    if vehicle and vehicle.owner_id == user_id:
        crud.delete_vehicle(db, vehicle_id)
    return RedirectResponse(url="/dashboard", status_code=302)