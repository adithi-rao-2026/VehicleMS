# main.py

from fastapi import FastAPI
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from database import engine, Base
import models
import os

app = FastAPI()

app.add_middleware(SessionMiddleware, secret_key="vehicle-dashboard-secret")

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

models.Base.metadata.create_all(bind=engine)

from routers import auth, vehicles, records
app.include_router(auth.router)
app.include_router(vehicles.router)
app.include_router(records.router)