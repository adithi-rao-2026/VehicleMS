# VehicleMS
A local vehicle management system designed to organize vehicle records, driver information, document expiry dates, fuel logs, maintenance details, and alerts in one dashboard.
The application runs locally and stores its data in a SQLite database on the user's machine.

## Features

### Dashboard
Each vehicle is displayed with:
- Vehicle and registration details
- Purchase date
- Odometer information
- Driver details
- Licence expiry status
- Insurance information
- Pollution/emission certificate status
- Fitness certificate status
- Service information
- Tax information
- Latest fuel entry
Expiry dates are displayed using status indicators ranging from normal to expired.
The dashboard also provides an alert summary for items requiring attention.

### Records
Each vehicle has its own records section containing:
- Document expiry summary
- Uploaded vehicle documents
- Fuel log
- Driver usage log

Supported document uploads include:
- PDF
- JPG
- PNG
- DOC
- XLS
Documents can be tagged by category and viewed, downloaded, or deleted.

### Notifications
The system can generate an email alert when documents or vehicle-related items are approaching their expiry date.
Email functionality requires appropriate Gmail credentials to be configured locally.

### User Access
The application includes:
- Name-based login
- Four-digit PIN authentication
- User-specific vehicle records
- Session-based access control
Each user's data is maintained separately within the local application.

## Technology
- Python
- FastAPI
- SQLite
- Jinja2
- HTML/CSS
- SMTP email notifications

## Application Structure
The application is designed as a local web application rather than a cloud-hosted service.
Vehicle data is stored in:
`vehicle_data.db`
Uploaded documents are stored locally in vehicle-specific folders.

## Current Limitations
This is a student-developed local prototype.
It currently does not include:
- Mobile optimisation
- Scheduled background email reminders
- Full service-history tracking
- Vehicle image management
- PDF report generation
- Online deployment
Email alerts currently occur when the application is accessed rather than through an independent scheduled notification service.

## Development

This project was developed as a practical software prototype using AI-assisted development and iterative prompt-based problem solving.
AI tools were used to assist with code generation, debugging, implementation, and refinement. The project requirements, feature selection, testing, evaluation, and final implementation decisions were directed and reviewed during development.

## Disclaimer
This project is an educational prototype and is not intended to replace professional fleet-management or regulatory-compliance software.
The application is designed to run locally and has not been deployed as a production service.
