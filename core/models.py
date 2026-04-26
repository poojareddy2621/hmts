"""MongoEngine document models for HMTS collections."""
from datetime import datetime
from mongoengine import (
    Document, StringField, IntField, FloatField, DateTimeField,
    BooleanField, ListField, DictField, ReferenceField,
)


class Staff(Document):
    """Doctors, Nurses, Receptionists, Admin."""
    meta = {"collection": "Staff"}
    username = StringField(required=True, unique=True)
    password = StringField(required=True)  # plain for demo; hash in production
    full_name = StringField(required=True)
    role = StringField(required=True, choices=["admin", "doctor", "nurse", "receptionist", "lab_tech"])
    email = StringField()
    phone = StringField()
    department = StringField()
    specialization = StringField()  # doctors
    shift = StringField()           # nurses
    available = BooleanField(default=True)
    photo_url = StringField()
    created_at = DateTimeField(default=datetime.utcnow)


class Patient(Document):
    meta = {"collection": "Patients"}
    username = StringField(required=True, unique=True)
    password = StringField(required=True)
    full_name = StringField(required=True)
    age = IntField()
    gender = StringField(choices=["Male", "Female", "Other"])
    phone = StringField()
    email = StringField()
    address = StringField()
    blood_group = StringField()
    emergency_contact = StringField()
    medical_history = ListField(StringField())
    allergies = ListField(StringField())
    registered_on = DateTimeField(default=datetime.utcnow)


class Appointment(Document):
    meta = {"collection": "Appointments"}
    patient_name = StringField(required=True)
    patient_id = StringField()
    doctor_name = StringField(required=True)
    doctor_id = StringField()
    department = StringField()
    appointment_date = DateTimeField(required=True)
    reason = StringField()
    status = StringField(default="Scheduled",
                         choices=["Scheduled", "Checked-in", "In-Progress", "Completed", "Cancelled"])
    priority = StringField(default="Normal", choices=["Normal", "Urgent", "Emergency"])
    notes = StringField()
    created_at = DateTimeField(default=datetime.utcnow)


class Billing(Document):
    meta = {"collection": "Billing"}
    invoice_no = StringField(required=True, unique=True)
    patient_name = StringField(required=True)
    patient_id = StringField()
    services = ListField(DictField())     # [{name, price}]
    total_amount = FloatField(required=True)
    paid_amount = FloatField(default=0.0)
    status = StringField(default="Pending", choices=["Pending", "Paid", "Partial", "Overdue"])
    bill_date = DateTimeField(default=datetime.utcnow)
    payment_method = StringField()


class LabReport(Document):
    meta = {"collection": "LabReports"}
    patient_name = StringField(required=True)
    patient_id = StringField()
    requested_by = StringField()        # doctor name
    test_name = StringField(required=True)
    result = StringField()
    status = StringField(default="Pending", choices=["Pending", "In-Progress", "Completed"])
    requested_on = DateTimeField(default=datetime.utcnow)
    completed_on = DateTimeField()
    notes = StringField()


class PharmacyInventory(Document):
    meta = {"collection": "PharmacyInventory"}
    medicine_name = StringField(required=True)
    category = StringField()
    stock_qty = IntField(default=0)
    unit_price = FloatField()
    expiry_date = DateTimeField()
    supplier = StringField()
    reorder_level = IntField(default=10)


class TrackingLog(Document):
    meta = {"collection": "TrackingLogs"}
    actor = StringField(required=True)         # username
    actor_role = StringField()
    action = StringField(required=True)
    target = StringField()
    timestamp = DateTimeField(default=datetime.utcnow)
    details = StringField()


class Prescription(Document):
    meta = {"collection": "Prescriptions"}
    patient_name = StringField(required=True)
    patient_id = StringField()
    doctor_name = StringField(required=True)
    medicines = ListField(DictField())   # [{name, dosage, frequency, duration}]
    diagnosis = StringField()
    notes = StringField()
    created_at = DateTimeField(default=datetime.utcnow)


class Vital(Document):
    meta = {"collection": "Vitals"}
    patient_name = StringField(required=True)
    patient_id = StringField()
    recorded_by = StringField()         # nurse
    bp = StringField()
    pulse = IntField()
    temperature = FloatField()
    oxygen = IntField()
    respiration = IntField()
    recorded_at = DateTimeField(default=datetime.utcnow)


class Task(Document):
    meta = {"collection": "Tasks"}
    title = StringField(required=True)
    assigned_to = StringField(required=True)   # nurse username
    patient_name = StringField()
    priority = StringField(default="Normal", choices=["Low", "Normal", "High", "Critical"])
    status = StringField(default="Pending", choices=["Pending", "In-Progress", "Completed"])
    due_at = DateTimeField()
    notes = StringField()
    created_at = DateTimeField(default=datetime.utcnow)


class Message(Document):
    meta = {"collection": "Messages"}
    sender = StringField(required=True)
    recipient = StringField(required=True)
    subject = StringField()
    body = StringField()
    read = BooleanField(default=False)
    sent_at = DateTimeField(default=datetime.utcnow)
