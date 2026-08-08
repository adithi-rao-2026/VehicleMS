# routers/auth.py

from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
import crud

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    if request.session.get("user_id"):
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("home.html", {"request": request})


@router.post("/identify")
def identify(
    request: Request,
    name: str = Form(...),
    db: Session = Depends(get_db)
):
    name = name.strip().title()
    if not name:
        return RedirectResponse(url="/", status_code=302)

    user = crud.get_user_by_name(db, name)

    if user:
        # Returning user — store name temporarily, ask for PIN
        request.session["pending_name"] = name
        request.session["pending_user_id"] = user.id
        return RedirectResponse(url="/pin/enter", status_code=302)
    else:
        # New user — store name temporarily, ask them to set PIN
        request.session["pending_name"] = name
        return RedirectResponse(url="/pin/set", status_code=302)


# ── NEW USER — SET PIN ──

@router.get("/pin/set", response_class=HTMLResponse)
def pin_set_page(request: Request):
    name = request.session.get("pending_name")
    if not name:
        return RedirectResponse(url="/", status_code=302)
    return templates.TemplateResponse("pin.html", {
        "request": request,
        "mode": "set",
        "name": name,
        "error": None
    })


@router.post("/pin/set")
def pin_set(
    request: Request,
    pin: str = Form(...),
    pin_confirm: str = Form(...),
    db: Session = Depends(get_db)
):
    name = request.session.get("pending_name")
    if not name:
        return RedirectResponse(url="/", status_code=302)

    # Validate PIN
    if len(pin) < 4:
        return templates.TemplateResponse("pin.html", {
            "request": request,
            "mode": "set",
            "name": name,
            "error": "PIN must be at least 4 digits."
        })

    if pin != pin_confirm:
        return templates.TemplateResponse("pin.html", {
            "request": request,
            "mode": "set",
            "name": name,
            "error": "PINs do not match. Try again."
        })

    # Create user with PIN
    user = crud.create_user(db, name, pin)

    # Clear pending, set real session
    request.session.pop("pending_name", None)
    request.session["user_id"] = user.id
    request.session["user_name"] = user.name

    return RedirectResponse(url="/dashboard", status_code=302)


# ── RETURNING USER — ENTER PIN ──

@router.get("/pin/enter", response_class=HTMLResponse)
def pin_enter_page(request: Request):
    name = request.session.get("pending_name")
    if not name:
        return RedirectResponse(url="/", status_code=302)
    return templates.TemplateResponse("pin.html", {
        "request": request,
        "mode": "enter",
        "name": name,
        "error": None
    })


@router.post("/pin/enter")
def pin_enter(
    request: Request,
    pin: str = Form(...),
    db: Session = Depends(get_db)
):
    pending_user_id = request.session.get("pending_user_id")
    name = request.session.get("pending_name")

    if not pending_user_id:
        return RedirectResponse(url="/", status_code=302)

    is_correct = crud.verify_pin(db, pending_user_id, pin)

    if not is_correct:
        return templates.TemplateResponse("pin.html", {
            "request": request,
            "mode": "enter",
            "name": name,
            "error": "Incorrect PIN. Try again."
        })

    # Clear pending, set real session
    request.session.pop("pending_name", None)
    request.session.pop("pending_user_id", None)
    request.session["user_id"] = pending_user_id
    request.session["user_name"] = name

    return RedirectResponse(url="/dashboard", status_code=302)


# ── LOGOUT ──

@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=302)