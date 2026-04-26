# Hospital Management and Tracking System (HMTS)

A complete three-tier Hospital Management System built with **Django + Django REST Framework + MongoDB**.

## 🏥 Features

Six role-based dashboards, each with its own profile section:

| Role | Capabilities |
|------|-------------|
| **Admin** | Staff & patient management (incl. **toggle staff Available / Off-duty**), appointments overview, billing & finance (INR), reports & analytics |
| **Doctor** | Appointment schedule (emergencies on top), EMR access, prescriptions, lab test requests, secure messaging |
| **Nurse** | Patient care, duty tasks, medication administration, vitals tracking, shift handover |
| **Receptionist** | Walk-in patient registration, appointment scheduling (only available doctors selectable), check-in/out, doctor availability, billing in **₹ INR** |
| **Patient** | Self-registration, **online appointment booking with available doctors**, medical records, prescriptions, billing, notifications |
| **Lab Technician** | Pick up lab requests from doctors → mark **In-Progress** → post results → automatically visible to doctor & patient |

### Workflow notes

- **Emergency cases** are always sorted to the top of every appointment list and highlighted in red.
- **Doctor availability** is controlled by Admin → Staff Management. Off-duty doctors do **not** appear in patient online booking or in reception's scheduling dropdown.
- **Lab tests**: doctors only request the test. The test moves through Pending → In-Progress → Completed in the **Lab Technician** queue.
- **Currency**: all amounts are shown in **Indian Rupees (₹)** with Indian-style grouping (e.g. ₹12,34,567.50).


## 🛠 Tech Stack

- **Frontend:** HTML5 + CSS3 (responsive dashboards)
- **Backend:** Python 3.10+ / Django 4.2 / Django REST Framework
- **Database:** MongoDB Atlas (NoSQL) via `mongoengine` + `pymongo`
- **Architecture:** Three-tier (Presentation → Business Logic → Data Layer)

## 📦 MongoDB Collections

`Patients`, `Staff`, `Appointments`, `Billing`, `LabReports`, `PharmacyInventory`, `TrackingLogs`, `Prescriptions`, `Vitals`, `Tasks`, `Messages`

## 🚀 Setup

```bash
# 1. Extract the zip and open in VS Code
cd hmts

# 2. (Recommended) create a virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Seed sample data into MongoDB (one-time)
python manage.py seed_data

# 5. Run the server
python manage.py runserver

# 6. Open in your browser
# http://127.0.0.1:8000
```

> Django's built-in `migrate` is **not required** — this project uses MongoDB exclusively via `mongoengine`. The default SQLite file is only used internally by Django's session middleware (auto-created on first run).

## 🔑 Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Doctor | `sarah.johnson` | `doctor123` |
| Doctor | `michael.chen` | `doctor123` |
| Doctor | `emily.davis` | `doctor123` |
| Doctor | `james.wilson` | `doctor123` |
| Nurse | `alice.brown` | `nurse123` |
| Nurse | `linda.martinez` | `nurse123` |
| Nurse | `david.lee` | `nurse123` |
| Reception | `emma.thompson` | `reception123` |
| Reception | `oliver.martin` | `reception123` |
| Lab Tech | `priya.sharma` | `lab123` |
| Lab Tech | `rahul.verma` | `lab123` |
| Patient | `john.smith` | `patient123` |
| Patient | `mary.johnson` | `patient123` |

Patients can also register a new account from the **Register** page.

## 🌐 MongoDB Connection

Connection string is configured in `hmts/settings.py`:

```
mongodb+srv://hospitaluser:Hospital%40123@cluster0.h8oqpvg.mongodb.net/?appName=Cluster0
Database: hospitalDB
```

## 📁 Project Structure

```
hmts/
├── manage.py
├── requirements.txt
├── README.md
├── hmts/                     # Django project (settings, urls, wsgi)
├── core/                     # Business logic + APIs + views
│   ├── models.py             # MongoEngine documents
│   ├── views.py              # Dashboard views
│   ├── api.py                # DRF API endpoints
│   ├── auth.py               # Role-based auth helpers
│   ├── urls.py
│   └── management/commands/seed_data.py
├── templates/                # HTML dashboards (one per role)
└── static/css/style.css      # Responsive styling
```

## 🔐 Role-Based Access Control

Every dashboard route is protected by a session check + role check decorator
(`@role_required("admin", "doctor", ...)`). Unauthorized users are redirected
to the login page.

## 🧪 REST API

DRF endpoints are mounted under `/api/`:

- `GET  /api/patients/`
- `GET  /api/staff/`
- `GET  /api/appointments/`
- `GET  /api/billing/`
- `GET  /api/lab-reports/`
- `GET  /api/pharmacy/`
- `GET  /api/tracking-logs/`

---

Built as a complete reference implementation — extend freely.
