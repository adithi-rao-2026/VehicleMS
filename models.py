# models.py

from sqlalchemy import Column, Integer, String, Date, Float, ForeignKey, DateTime, desc
from sqlalchemy.orm import relationship
from database import Base
from datetime import date, datetime


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    pin = Column(String, nullable=True)
    created_at = Column(Date, default=date.today)

    vehicles = relationship("Vehicle", back_populates="owner")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Basic Info
    vehicle_number = Column(String, nullable=False)
    registration_number = Column(String, nullable=True)
    purchase_date = Column(Date, nullable=True)
    odometer_reading = Column(Float, nullable=True)
    odometer_date = Column(Date, nullable=True)
    notes = Column(String, nullable=True)
    last_updated = Column(DateTime, nullable=True)

    # Driver 1
    driver1_name = Column(String, nullable=True)
    driver1_licence = Column(String, nullable=True)
    driver1_licence_expiry = Column(Date, nullable=True)

    # Driver 2
    driver2_name = Column(String, nullable=True)
    driver2_licence = Column(String, nullable=True)
    driver2_licence_expiry = Column(Date, nullable=True)

    # Emission Test
    emission_test_due = Column(Date, nullable=True)

    # FC
    fc_done_date = Column(Date, nullable=True)
    fc_due_date = Column(Date, nullable=True)

    # Insurance
    insurance_number = Column(String, nullable=True)
    insurance_expiry = Column(Date, nullable=True)
    insurance_cost = Column(Float, nullable=True)

    # Service
    last_service_date = Column(Date, nullable=True)
    next_service_date = Column(Date, nullable=True)
    service_cost = Column(Float, nullable=True)

    # Taxation
    tax_amount = Column(Float, nullable=True)
    tax_paid_date = Column(Date, nullable=True)
    tax_due_date = Column(Date, nullable=True)

    # Fuel (last entry snapshot)
    last_fuel_date = Column(Date, nullable=True)
    last_fuel_cost = Column(Float, nullable=True)
    last_fuel_litres = Column(Float, nullable=True)

    # Relationships
    owner = relationship("User", back_populates="vehicles")
    driver_logs = relationship(
        "DriverLog",
        back_populates="vehicle",
        order_by="desc(DriverLog.logged_at)",
        cascade="all, delete-orphan"
    )
    fuel_logs = relationship(
        "FuelLog",
        back_populates="vehicle",
        order_by="desc(FuelLog.logged_at)",
        cascade="all, delete-orphan"
    )
    documents = relationship(
        "VehicleDocument",
        back_populates="vehicle",
        order_by="desc(VehicleDocument.uploaded_at)",
        cascade="all, delete-orphan"
    )


class DriverLog(Base):
    __tablename__ = "driver_logs"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    driver_name = Column(String, nullable=False)
    driven_date = Column(Date, nullable=True)
    note = Column(String, nullable=True)
    logged_at = Column(DateTime, default=datetime.now)

    vehicle = relationship("Vehicle", back_populates="driver_logs")


class FuelLog(Base):
    __tablename__ = "fuel_logs"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    fuel_date = Column(Date, nullable=True)
    litres = Column(Float, nullable=True)
    cost = Column(Float, nullable=True)
    logged_at = Column(DateTime, default=datetime.now)

    vehicle = relationship("Vehicle", back_populates="fuel_logs")


class VehicleDocument(Base):
    __tablename__ = "vehicle_documents"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    filename = Column(String, nullable=False)
    original_name = Column(String, nullable=False)
    tag = Column(String, nullable=True)  # Insurance, RC, FC, Emission, Other
    uploaded_at = Column(DateTime, default=datetime.now)

    vehicle = relationship("Vehicle", back_populates="documents")