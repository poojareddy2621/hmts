"""Seed MongoDB with realistic sample data for HMTS."""
from datetime import datetime, timedelta
import random

from django.core.management.base import BaseCommand
from core.models import (
    Patient, Staff, Appointment, Billing, LabReport,
    PharmacyInventory, TrackingLog, Prescription, Vital, Task, Message,
)


class Command(BaseCommand):
    help = "Wipe and seed the hospitalDB with sample data."

    def add_arguments(self, parser):
        parser.add_argument("--keep", action="store_true",
                            help="Skip wiping existing data")

    def handle(self, *args, **opts):
        if not opts["keep"]:
            self.stdout.write("Wiping existing collections…")
            for m in (Patient, Staff, Appointment, Billing, LabReport,
                      PharmacyInventory, TrackingLog, Prescription,
                      Vital, Task, Message):
                m.drop_collection()

        self.stdout.write("Seeding staff…")
        admin = Staff(username="admin", password="admin123", full_name="System Administrator",
                      role="admin", email="admin@hospital.org",
                      phone="+91-9810000001", department="Administration").save()

        doctors_data = [
            ("sarah.johnson", "Dr. Sarah Johnson", "Cardiology"),
            ("michael.chen", "Dr. Michael Chen", "Neurology"),
            ("emily.davis", "Dr. Emily Davis", "Pediatrics"),
            ("james.wilson", "Dr. James Wilson", "Orthopedics"),
        ]
        doctors = []
        for u, n, s in doctors_data:
            doctors.append(Staff(username=u, password="doctor123", full_name=n,
                                 role="doctor", email=f"{u}@hospital.org",
                                 phone="+91-9810" + str(random.randint(10, 99)),
                                 department=s, specialization=s).save())

        nurses_data = [
            ("alice.brown", "Alice Brown", "Morning"),
            ("linda.martinez", "Linda Martinez", "Evening"),
            ("david.lee", "David Lee", "Night"),
        ]
        nurses = []
        for u, n, sh in nurses_data:
            nurses.append(Staff(username=u, password="nurse123", full_name=n,
                                role="nurse", email=f"{u}@hospital.org",
                                phone="+91-9820" + str(random.randint(10, 99)),
                                department="Nursing", shift=sh).save())

        receps_data = [
            ("emma.thompson", "Emma Thompson"),
            ("oliver.martin", "Oliver Martin"),
        ]
        for u, n in receps_data:
            Staff(username=u, password="reception123", full_name=n,
                  role="receptionist", email=f"{u}@hospital.org",
                  phone="+91-98" + str(random.randint(10000000, 99999999)),
                  department="Front Desk").save()

        # Lab technicians
        lab_techs_data = [
            ("priya.sharma", "Priya Sharma"),
            ("rahul.verma", "Rahul Verma"),
        ]
        for u, n in lab_techs_data:
            Staff(username=u, password="lab123", full_name=n,
                  role="lab_tech", email=f"{u}@hospital.org",
                  phone="+91-98" + str(random.randint(10000000, 99999999)),
                  department="Pathology Lab").save()

        # Vary doctor availability so the UI exercises both states
        if doctors:
            doctors[-1].available = False  # Dr. James Wilson off-duty
            doctors[-1].save()

        self.stdout.write("Seeding patients…")
        patients_data = [
            ("john.smith", "John Smith", 45, "Male", "O+", ["Hypertension"]),
            ("mary.johnson", "Mary Johnson", 32, "Female", "A+", ["Asthma"]),
            ("robert.brown", "Robert Brown", 58, "Male", "B-", ["Diabetes Type 2"]),
            ("lisa.davis", "Lisa Davis", 27, "Female", "AB+", []),
            ("kevin.miller", "Kevin Miller", 64, "Male", "O-", ["Arthritis", "High Cholesterol"]),
            ("anna.garcia", "Anna Garcia", 8, "Female", "A-", []),
            ("thomas.lee", "Thomas Lee", 71, "Male", "B+", ["Hypertension", "Heart Disease"]),
            ("sophia.taylor", "Sophia Taylor", 19, "Female", "O+", []),
        ]
        patients = []
        for u, n, age, g, bg, hist in patients_data:
            patients.append(Patient(
                username=u, password="patient123", full_name=n, age=age,
                gender=g, blood_group=bg, medical_history=hist,
                phone="+91-9830" + str(random.randint(100, 999)),
                email=f"{u}@example.com",
                address=f"{random.randint(100, 999)} Main St, Springfield",
                emergency_contact="+91-9999999999",
            ).save())

        self.stdout.write("Seeding appointments…")
        statuses = ["Scheduled", "Checked-in", "In-Progress", "Completed"]
        priorities = ["Normal", "Normal", "Normal", "Urgent"]
        reasons = ["Routine checkup", "Follow-up consultation", "Severe headache",
                   "Chest pain evaluation", "Annual physical", "Vaccination",
                   "Joint pain assessment", "Pediatric checkup"]
        for i in range(20):
            p = random.choice(patients)
            d = random.choice(doctors)
            offset = random.randint(-7, 14)
            Appointment(
                patient_name=p.full_name, patient_id=str(p.id),
                doctor_name=d.full_name, doctor_id=str(d.id),
                department=d.specialization,
                appointment_date=datetime.utcnow() + timedelta(days=offset, hours=random.randint(8, 17)),
                reason=random.choice(reasons),
                status=random.choice(statuses),
                priority=random.choice(priorities),
            ).save()

        # Add an emergency case
        Appointment(
            patient_name="Robert Brown", doctor_name="Dr. Sarah Johnson",
            department="Cardiology",
            appointment_date=datetime.utcnow() + timedelta(hours=2),
            reason="EMERGENCY: Severe chest pain", status="Checked-in",
            priority="Emergency",
        ).save()

        self.stdout.write("Seeding billing…")
        services_catalog = [
            {"name": "OPD Consultation", "price": 600.0},
            {"name": "Lab tests panel", "price": 1800.0},
            {"name": "X-Ray", "price": 1200.0},
            {"name": "MRI scan", "price": 8500.0},
            {"name": "Medication", "price": 450.0},
            {"name": "Room charges (1 night)", "price": 3500.0},
        ]
        bill_statuses = ["Paid", "Paid", "Pending", "Partial", "Overdue"]
        for i, p in enumerate(patients):
            svc = random.sample(services_catalog, k=random.randint(1, 3))
            total = sum(s["price"] for s in svc)
            status = random.choice(bill_statuses)
            paid = total if status == "Paid" else (total / 2 if status == "Partial" else 0)
            Billing(
                invoice_no=f"INV-2025-{1000 + i}",
                patient_name=p.full_name, patient_id=str(p.id),
                services=svc, total_amount=total, paid_amount=paid,
                status=status,
                bill_date=datetime.utcnow() - timedelta(days=random.randint(0, 30)),
                payment_method=random.choice(["Cash", "Card", "Insurance"]),
            ).save()

        self.stdout.write("Seeding lab reports…")
        tests = ["Complete Blood Count", "Lipid Panel", "Blood Sugar (Fasting)",
                 "Thyroid Function", "Liver Function", "Urinalysis", "ECG"]
        for _ in range(12):
            p = random.choice(patients)
            d = random.choice(doctors)
            status = random.choice(["Pending", "In-Progress", "Completed", "Completed"])
            LabReport(
                patient_name=p.full_name, patient_id=str(p.id),
                requested_by=d.full_name, test_name=random.choice(tests),
                status=status,
                result="Within normal range" if status == "Completed" else None,
                requested_on=datetime.utcnow() - timedelta(days=random.randint(0, 10)),
                completed_on=datetime.utcnow() if status == "Completed" else None,
            ).save()

        self.stdout.write("Seeding pharmacy inventory…")
        meds = [
            ("Paracetamol 500mg", "Analgesic", 250, 2.00, 30),
            ("Amoxicillin 500mg", "Antibiotic", 80, 8.50, 15),
            ("Atorvastatin 20mg", "Statin", 60, 12.00, 20),
            ("Metformin 500mg", "Antidiabetic", 150, 4.50, 30),
            ("Lisinopril 10mg", "Antihypertensive", 90, 5.50, 25),
            ("Salbutamol Inhaler", "Bronchodilator", 25, 125.00, 5),
            ("Ibuprofen 400mg", "NSAID", 180, 3.00, 30),
            ("Insulin Glargine", "Antidiabetic", 12, 450.00, 5),
            ("Aspirin 75mg", "Antiplatelet", 220, 1.50, 50),
        ]
        for n, c, q, p, r in meds:
            PharmacyInventory(
                medicine_name=n, category=c, stock_qty=q, unit_price=p,
                expiry_date=datetime.utcnow() + timedelta(days=random.randint(60, 720)),
                supplier=random.choice(["MediSupply Co.", "PharmaWorld Ltd.", "HealthDist Inc."]),
                reorder_level=r,
            ).save()

        self.stdout.write("Seeding prescriptions…")
        for _ in range(8):
            p = random.choice(patients)
            d = random.choice(doctors)
            Prescription(
                patient_name=p.full_name, patient_id=str(p.id),
                doctor_name=d.full_name,
                diagnosis=random.choice(["Hypertension", "Bacterial infection",
                                         "Type 2 diabetes", "Seasonal flu"]),
                medicines=random.sample([
                    {"name": "Paracetamol 500mg", "dosage": "1 tab", "frequency": "TID", "duration": "5 days"},
                    {"name": "Amoxicillin 500mg", "dosage": "1 cap", "frequency": "BID", "duration": "7 days"},
                    {"name": "Lisinopril 10mg", "dosage": "1 tab", "frequency": "OD", "duration": "30 days"},
                    {"name": "Metformin 500mg", "dosage": "1 tab", "frequency": "BID", "duration": "30 days"},
                ], k=2),
                notes="Take with food. Drink plenty of water.",
            ).save()

        self.stdout.write("Seeding vitals…")
        for _ in range(15):
            p = random.choice(patients)
            n = random.choice(nurses)
            Vital(
                patient_name=p.full_name, patient_id=str(p.id),
                recorded_by=n.username,
                bp=f"{random.randint(110, 145)}/{random.randint(70, 95)}",
                pulse=random.randint(60, 100), temperature=round(random.uniform(36.4, 38.5), 1),
                oxygen=random.randint(94, 100), respiration=random.randint(14, 22),
                recorded_at=datetime.utcnow() - timedelta(hours=random.randint(0, 48)),
            ).save()

        self.stdout.write("Seeding nurse tasks…")
        task_titles = ["Administer medication", "Check vitals", "Wound dressing change",
                       "Patient bathing assistance", "IV line check", "Meal assistance"]
        for n in nurses:
            for _ in range(4):
                Task(
                    title=random.choice(task_titles),
                    assigned_to=n.username,
                    patient_name=random.choice(patients).full_name,
                    priority=random.choice(["Low", "Normal", "High", "Critical"]),
                    status=random.choice(["Pending", "In-Progress", "Completed"]),
                    due_at=datetime.utcnow() + timedelta(hours=random.randint(1, 12)),
                ).save()

        self.stdout.write("Seeding tracking logs…")
        actions = [
            ("admin", "admin", "create_staff", "Dr. Emily Davis"),
            ("emma.thompson", "receptionist", "register_patient", "Lisa Davis"),
            ("sarah.johnson", "doctor", "prescribe", "John Smith"),
            ("alice.brown", "nurse", "record_vitals", "Robert Brown"),
            ("oliver.martin", "receptionist", "schedule_appointment", "Mary Johnson → Dr. Michael Chen"),
        ]
        for actor, role, act, target in actions:
            TrackingLog(actor=actor, actor_role=role, action=act, target=target,
                        timestamp=datetime.utcnow() - timedelta(hours=random.randint(1, 72))).save()

        self.stdout.write("Seeding messages…")
        Message(sender="sarah.johnson", recipient="alice.brown",
                subject="Patient handover - Robert Brown",
                body="Please monitor BP every 2 hours. Notify me if systolic >150.").save()
        Message(sender="alice.brown", recipient="linda.martinez",
                subject="Shift Handover",
                body="All vitals stable. Room 204 needs medication at 22:00.").save()

        self.stdout.write(self.style.SUCCESS(
            f"\n✅ Seed complete!\n"
            f"   Staff: {Staff.objects.count()}  |  Patients: {Patient.objects.count()}\n"
            f"   Appointments: {Appointment.objects.count()}  |  Bills: {Billing.objects.count()}\n"
            f"   Lab reports: {LabReport.objects.count()}  |  Prescriptions: {Prescription.objects.count()}\n"
            f"\nLogin with admin / admin123 (or any seeded user — see README)."
        ))
