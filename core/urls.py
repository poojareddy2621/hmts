from django.urls import path
from . import views, api

urlpatterns = [
    # Public website
    path("", views.home, name="home"),
    path("about/", views.about_view, name="about"),
    path("contact/", views.contact_view, name="contact"),
    path("dashboard/", views.dashboard_redirect, name="dashboard"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.patient_register, name="patient_register"),
    path("profile/", views.profile, name="profile"),

    # Admin
    path("admin-panel/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-panel/staff/", views.admin_staff, name="admin_staff"),
    path("admin-panel/patients/", views.admin_patients, name="admin_patients"),
    path("admin-panel/appointments/", views.admin_appointments, name="admin_appointments"),
    path("admin-panel/billing/", views.admin_billing, name="admin_billing"),
    path("admin-panel/reports/", views.admin_reports, name="admin_reports"),

    # Doctor
    path("doctor/", views.doctor_dashboard, name="doctor_dashboard"),
    path("doctor/patients/", views.doctor_patients, name="doctor_patients"),
    path("doctor/records/", views.doctor_records, name="doctor_records"),
    path("doctor/prescribe/", views.doctor_prescribe, name="doctor_prescribe"),
    path("doctor/labs/", views.doctor_labs, name="doctor_labs"),
    path("doctor/messages/", views.doctor_messages, name="doctor_messages"),

    # Nurse
    path("nurse/", views.nurse_dashboard, name="nurse_dashboard"),
    path("nurse/patients/", views.nurse_patients, name="nurse_patients"),
    path("nurse/tasks/", views.nurse_tasks, name="nurse_tasks"),
    path("nurse/medication/", views.nurse_medication, name="nurse_medication"),
    path("nurse/vitals/", views.nurse_vitals, name="nurse_vitals"),
    path("nurse/handover/", views.nurse_handover, name="nurse_handover"),

    # Reception
    path("reception/", views.reception_dashboard, name="receptionist_dashboard"),
    path("reception/register/", views.receptionist_register_patient, name="reception_register"),
    path("reception/appointments/", views.reception_appointments, name="reception_appointments"),
    path("reception/doctors/", views.reception_doctors, name="reception_doctors"),
    path("reception/billing/", views.reception_billing, name="reception_billing"),
    path("reception/logs/", views.reception_logs, name="reception_logs"),

    # Patient
    path("patient/", views.patient_dashboard, name="patient_dashboard"),
    path("patient/appointments/", views.patient_appointments, name="patient_appointments"),
    path("patient/records/", views.patient_records, name="patient_records"),
    path("patient/medications/", views.patient_medications, name="patient_medications"),
    path("patient/billing/", views.patient_billing, name="patient_billing"),

    # Lab technician
    path("lab/", views.lab_dashboard, name="lab_tech_dashboard"),
    path("lab/queue/", views.lab_queue, name="lab_queue"),
    path("lab/messages/", views.lab_messages, name="lab_messages"),

    # Messaging (per role)
    path("nurse/messages/", views.nurse_messages, name="nurse_messages"),
    path("reception/messages/", views.receptionist_messages, name="receptionist_messages"),
    path("patient/messages/", views.patient_messages, name="patient_messages"),
    path("admin-panel/messages/", views.admin_messages, name="admin_messages"),
    path("messages/reply/<str:msg_id>/", views.reply_contact_message, name="reply_contact_message"),

    # API
    path("api/patients/", api.api_patients),
    path("api/staff/", api.api_staff),
    path("api/appointments/", api.api_appointments),
    path("api/billing/", api.api_billing),
    path("api/lab-reports/", api.api_lab_reports),
    path("api/pharmacy/", api.api_pharmacy),
    path("api/tracking-logs/", api.api_tracking),
    path("api/prescriptions/", api.api_prescriptions),
    path("api/vitals/", api.api_vitals),
    path("api/tasks/", api.api_tasks),
    path("api/messages/", api.api_messages),
]
