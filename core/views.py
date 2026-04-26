"""Dashboard + auth views (presentation layer)."""
import re
from datetime import datetime, timedelta
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.core.mail import send_mail
from django.conf import settings

from .auth import (
    authenticate_user, login_user, logout_user, current_user, role_required,
)
from .models import (
    Staff, Patient, Appointment, Billing, LabReport, PharmacyInventory,
    TrackingLog, Prescription, Vital, Task, Message,
)


# Regex to pull the email address embedded in the contact-form message body
# (the body always has a line like "Email: visitor@example.com").
_CONTACT_EMAIL_RE = re.compile(r"^Email:\s*(.+)$", re.MULTILINE)
_CONTACT_PHONE_RE = re.compile(r"^Phone:\s*(.+)$", re.MULTILINE)
_CONTACT_NAME_RE = re.compile(r"^From:\s*(.+)$", re.MULTILINE)



# Priority weight: Emergency cases always come first, then Urgent, then Normal.
PRIORITY_RANK = {"Emergency": 0, "Urgent": 1, "Normal": 2}


def sort_appointments(qs):
    """Return a list ordered by Emergency → Urgent → Normal, then date."""
    return sorted(
        list(qs),
        key=lambda a: (PRIORITY_RANK.get(a.priority, 9), a.appointment_date or datetime.max),
    )


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------
def home(request):
    """Public landing page (Home)."""
    return render(request, "public/home.html", {"active": "home"})


def about_view(request):
    """Public About Us page."""
    return render(request, "public/about.html", {"active": "about"})


def contact_view(request):
    """Public Contact Us page.

    Submitted messages are delivered to every Admin and Receptionist user's
    inbox (visible inside their dashboard → Messages). Either of them can
    reply directly to the visitor's email address from there. The submission
    is also logged to TrackingLog for audit purposes.
    """
    if request.method == "POST":
        name = request.POST.get("name", "").strip() or "Anonymous visitor"
        email = request.POST.get("email", "").strip() or "no-email@visitor"
        phone = request.POST.get("phone", "").strip()
        msg = request.POST.get("message", "").strip()

        # Audit trail.
        TrackingLog(
            actor=email,
            actor_role="visitor",
            action="contact_message",
            details=f"{name}: {msg[:200]}",
        ).save()

        # Build a clean message body.
        body = (
            f"From: {name}\n"
            f"Email: {email}\n"
            f"Phone: {phone or 'N/A'}\n"
            f"------------------------------\n"
            f"{msg}"
        )
        subject = f"[Website Contact] Message from {name}"
        sender_label = f"website:{email}"

        # Deliver to all admins + receptionists so someone always responds.
        recipients = list(Staff.objects(role__in=["admin", "receptionist"]))
        if not recipients:
            # Safety net: if no staff exist yet, at least seed an admin inbox.
            Message(sender=sender_label, recipient="admin",
                    subject=subject, body=body).save()
        else:
            for staff in recipients:
                Message(
                    sender=sender_label,
                    recipient=staff.username,
                    subject=subject,
                    body=body,
                ).save()

        messages.success(
            request,
            "Thanks! Your message has been delivered to our reception & admin team. "
            "They will reply to your email within one business day."
        )
        return redirect("contact")
    return render(request, "public/contact.html", {"active": "contact"})


def dashboard_redirect(request):
    """Send a logged-in user to their role dashboard."""
    if request.session.get("role"):
        return redirect(f"{request.session['role']}_dashboard")
    return redirect("login")


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user, role = authenticate_user(username, password)
        if user:
            login_user(request, user, role)
            messages.success(request, f"Welcome back, {user.full_name}!")
            return redirect(f"{role}_dashboard")
        messages.error(request, "Invalid username or password.")
    return render(request, "login.html")


def logout_view(request):
    logout_user(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")


def patient_register(request):
    if request.method == "POST":
        data = request.POST
        if Patient.objects(username=data.get("username")).first():
            messages.error(request, "Username already taken.")
        else:
            Patient(
                username=data["username"],
                password=data["password"],
                full_name=data["full_name"],
                age=int(data.get("age") or 0),
                gender=data.get("gender"),
                phone=data.get("phone"),
                email=data.get("email"),
                address=data.get("address"),
                blood_group=data.get("blood_group"),
                emergency_contact=data.get("emergency_contact"),
            ).save()
            TrackingLog(actor=data["username"], actor_role="patient",
                        action="register", details="Self-registration").save()
            messages.success(request, "Registration successful! Please log in.")
            return redirect("login")
    return render(request, "register_patient.html")


@role_required("admin", "receptionist")
def receptionist_register_patient(request):
    """Receptionists registering walk-in patients."""
    if request.method == "POST":
        data = request.POST
        if Patient.objects(username=data.get("username")).first():
            messages.error(request, "Username already taken.")
        else:
            Patient(
                username=data["username"],
                password=data.get("password") or "patient123",
                full_name=data["full_name"],
                age=int(data.get("age") or 0),
                gender=data.get("gender"),
                phone=data.get("phone"),
                email=data.get("email"),
                address=data.get("address"),
                blood_group=data.get("blood_group"),
                emergency_contact=data.get("emergency_contact"),
            ).save()
            TrackingLog(actor=request.session["username"],
                        actor_role=request.session["role"],
                        action="register_patient",
                        target=data["full_name"]).save()
            messages.success(request, f"Patient {data['full_name']} registered.")
            return redirect("receptionist_dashboard")
    return render(request, "reception_register.html", {"user": current_user(request)})


# ---------------------------------------------------------------------------
# Profile (shared)
# ---------------------------------------------------------------------------
@role_required()
def profile(request):
    user = current_user(request)
    role = request.session.get("role")
    if request.method == "POST":
        user.full_name = request.POST.get("full_name", user.full_name)
        user.email = request.POST.get("email", getattr(user, "email", ""))
        user.phone = request.POST.get("phone", getattr(user, "phone", ""))
        if request.POST.get("password"):
            user.password = request.POST["password"]
        user.save()
        request.session["full_name"] = user.full_name
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "profile.html", {"user": user, "role": role})


# ---------------------------------------------------------------------------
# Admin dashboard
# ---------------------------------------------------------------------------
@role_required("admin")
def admin_dashboard(request):
    ctx = {
        "user": current_user(request),
        "role": "admin",
        "stat_patients": Patient.objects.count(),
        "stat_doctors": Staff.objects(role="doctor").count(),
        "stat_nurses": Staff.objects(role="nurse").count(),
        "stat_appointments_today": Appointment.objects(
            appointment_date__gte=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        ).count(),
        "stat_revenue": sum(b.paid_amount for b in Billing.objects),
        "stat_pending_bills": Billing.objects(status__in=["Pending", "Partial", "Overdue"]).count(),
        "appointments": sort_appointments(Appointment.objects.order_by("-appointment_date")[:20])[:10],
        "recent_logs": TrackingLog.objects.order_by("-timestamp")[:10],
    }
    return render(request, "admin/dashboard.html", ctx)


@role_required("admin")
def admin_staff(request):
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "add_staff":
            username = (request.POST.get("username") or "").strip()
            password = (request.POST.get("password") or "").strip()
            full_name = (request.POST.get("full_name") or "").strip()
            role = (request.POST.get("role") or "").strip()
            email = (request.POST.get("email") or "").strip()
            phone = (request.POST.get("phone") or "").strip()
            department = (request.POST.get("department") or "").strip()
            specialization = (request.POST.get("specialization") or "").strip()
            shift = (request.POST.get("shift") or "").strip()

            if not (username and password and full_name and role):
                messages.error(request, "Username, password, full name and role are required.")
                return redirect("admin_staff")
            if role not in ["admin", "doctor", "nurse", "receptionist", "lab_tech"]:
                messages.error(request, "Invalid role selected.")
                return redirect("admin_staff")
            if Staff.objects(username=username).first():
                messages.error(request, f"Username '{username}' is already taken.")
                return redirect("admin_staff")

            new_staff = Staff(
                username=username, password=password, full_name=full_name, role=role,
                email=email or None, phone=phone or None,
                department=department or None,
                specialization=specialization or None,
                shift=shift or None,
                available=True,
            )
            new_staff.save()
            TrackingLog(actor=request.session["username"], actor_role="admin",
                        action="add_staff",
                        target=f"{full_name} ({role}) — @{username}").save()
            messages.success(request, f"Staff member {full_name} added successfully.")
            return redirect("admin_staff")

        sid = request.POST.get("staff_id")
        s = Staff.objects(id=sid).first() if sid else None
        if s and action == "toggle_available":
            s.available = not bool(s.available)
            s.save()
            TrackingLog(actor=request.session["username"], actor_role="admin",
                        action="toggle_availability",
                        target=f"{s.full_name} → {'Available' if s.available else 'Off-duty'}").save()
            messages.success(request, f"{s.full_name} marked {'Available' if s.available else 'Off-duty'}.")
        elif s and action == "remove_staff":
            name = s.full_name
            s.delete()
            TrackingLog(actor=request.session["username"], actor_role="admin",
                        action="remove_staff", target=name).save()
            messages.success(request, f"Removed {name} from staff.")
        return redirect("admin_staff")
    return render(request, "admin/staff.html", {
        "user": current_user(request), "role": "admin",
        "staff": Staff.objects.order_by("role", "full_name"),
    })


@role_required("admin")
def admin_patients(request):
    return render(request, "admin/patients.html", {
        "user": current_user(request), "role": "admin",
        "patients": Patient.objects.order_by("-registered_on"),
    })


@role_required("admin")
def admin_appointments(request):
    return render(request, "admin/appointments.html", {
        "user": current_user(request), "role": "admin",
        "appointments": sort_appointments(Appointment.objects),
    })


@role_required("admin")
def admin_billing(request):
    bills = list(Billing.objects.order_by("-bill_date"))
    total = sum(b.total_amount for b in bills)
    paid = sum(b.paid_amount for b in bills)
    return render(request, "admin/billing.html", {
        "user": current_user(request), "role": "admin",
        "bills": bills, "total": total, "paid": paid,
        "outstanding": total - paid,
        "now": datetime.now(),
    })


@role_required("admin")
def admin_reports(request):
    return render(request, "admin/reports.html", {
        "user": current_user(request), "role": "admin",
        "appointments_by_status": _count_by(Appointment, "status"),
        "billing_by_status": _count_by(Billing, "status"),
        "staff_by_role": _count_by(Staff, "role"),
        "logs": TrackingLog.objects.order_by("-timestamp")[:30],
    })


def _count_by(model, field):
    out = {}
    for obj in model.objects:
        key = getattr(obj, field, "Unknown") or "Unknown"
        out[key] = out.get(key, 0) + 1
    return out


# ---------------------------------------------------------------------------
# Doctor portal
# ---------------------------------------------------------------------------
@role_required("doctor")
def doctor_dashboard(request):
    user = current_user(request)
    appts = Appointment.objects(doctor_name=user.full_name).order_by("appointment_date")
    return render(request, "doctor/dashboard.html", {
        "user": user, "role": "doctor",
        "appointments": sort_appointments(appts)[:10],
        "stat_today": appts.count(),
        "stat_patients": len({a.patient_name for a in appts}),
        "stat_pending_labs": LabReport.objects(requested_by=user.full_name, status="Pending").count(),
        "stat_messages": Message.objects(recipient=user.username, read=False).count(),
    })


@role_required("doctor")
def doctor_patients(request):
    user = current_user(request)
    names = {a.patient_name for a in Appointment.objects(doctor_name=user.full_name)}
    patients = Patient.objects(full_name__in=list(names))
    return render(request, "doctor/patients.html", {
        "user": user, "role": "doctor", "patients": patients,
    })


@role_required("doctor")
def doctor_records(request):
    user = current_user(request)
    return render(request, "doctor/records.html", {
        "user": user, "role": "doctor",
        "prescriptions": Prescription.objects(doctor_name=user.full_name).order_by("-created_at"),
        "lab_reports": LabReport.objects(requested_by=user.full_name).order_by("-requested_on"),
    })


@role_required("doctor")
def doctor_prescribe(request):
    user = current_user(request)
    if request.method == "POST":
        meds = []
        names = request.POST.getlist("med_name")
        dosages = request.POST.getlist("med_dosage")
        freqs = request.POST.getlist("med_freq")
        durs = request.POST.getlist("med_duration")
        for n, d, f, du in zip(names, dosages, freqs, durs):
            if n.strip():
                meds.append({"name": n, "dosage": d, "frequency": f, "duration": du})
        Prescription(
            patient_name=request.POST["patient_name"],
            doctor_name=user.full_name,
            diagnosis=request.POST.get("diagnosis", ""),
            notes=request.POST.get("notes", ""),
            medicines=meds,
        ).save()
        TrackingLog(actor=user.username, actor_role="doctor",
                    action="prescribe", target=request.POST["patient_name"]).save()
        messages.success(request, "Prescription created.")
        return redirect("doctor_records")
    return render(request, "doctor/prescribe.html", {
        "user": user, "role": "doctor",
        "patients": Patient.objects.only("full_name"),
    })


@role_required("doctor")
def doctor_labs(request):
    user = current_user(request)
    if request.method == "POST":
        LabReport(
            patient_name=request.POST["patient_name"],
            requested_by=user.full_name,
            test_name=request.POST["test_name"],
            notes=request.POST.get("notes", ""),
        ).save()
        TrackingLog(actor=user.username, actor_role="doctor",
                    action="request_lab",
                    target=f"{request.POST['test_name']} for {request.POST['patient_name']}").save()
        messages.success(request, "Lab test requested.")
        return redirect("doctor_labs")
    return render(request, "doctor/labs.html", {
        "user": user, "role": "doctor",
        "labs": LabReport.objects(requested_by=user.full_name).order_by("-requested_on"),
        "patients": Patient.objects.only("full_name"),
    })


def _all_contacts(exclude_username):
    """Return a unified contacts list (staff + patients) so any user can
    message any other. Each entry has .username, .full_name, .role."""
    contacts = []
    for s in Staff.objects(username__ne=exclude_username):
        contacts.append({"username": s.username, "full_name": s.full_name, "role": s.role})
    for p in Patient.objects(username__ne=exclude_username):
        contacts.append({"username": p.username, "full_name": p.full_name, "role": "patient"})
    contacts.sort(key=lambda c: (c["role"], c["full_name"]))
    return contacts


def _resolve_display_name(username):
    s = Staff.objects(username=username).first()
    if s:
        return s.full_name
    p = Patient.objects(username=username).first()
    if p:
        return p.full_name
    return username


def _messages_view(request, role, template, redirect_name):
    """Shared inbox/compose view used by every role."""
    user = current_user(request)
    if request.method == "POST":
        recipient = request.POST.get("recipient", "").strip()
        body = request.POST.get("body", "").strip()
        if not recipient or not body:
            messages.error(request, "Recipient and message are required.")
        else:
            Message(
                sender=user.username,
                recipient=recipient,
                subject=request.POST.get("subject", ""),
                body=body,
            ).save()
            messages.success(request, "Message sent.")
        return redirect(redirect_name)

    inbox_qs = Message.objects(recipient=user.username).order_by("-sent_at")
    # Mark inbox as read so unread counters reset on view.
    for m in inbox_qs:
        if not m.read:
            m.read = True
            m.save()
    inbox = list(inbox_qs)
    for m in inbox:
        m.sender_display = _resolve_display_name(m.sender)
        # Detect website-contact messages and surface visitor email/phone +
        # a real Reply-by-email form for receptionists/admins.
        m.is_website = isinstance(m.sender, str) and m.sender.startswith("website:")
        m.visitor_email = ""
        m.visitor_phone = ""
        m.visitor_name = ""
        m.visitor_message = ""
        if m.is_website:
            if ":" in m.sender:
                m.visitor_email = m.sender.split(":", 1)[1].strip()
            em = _CONTACT_EMAIL_RE.search(m.body or "")
            if em:
                m.visitor_email = em.group(1).strip() or m.visitor_email
            ph = _CONTACT_PHONE_RE.search(m.body or "")
            if ph:
                m.visitor_phone = ph.group(1).strip()
            nm = _CONTACT_NAME_RE.search(m.body or "")
            if nm:
                m.visitor_name = nm.group(1).strip()
            # Original message text after the separator line.
            if "------------------------------" in (m.body or ""):
                m.visitor_message = m.body.split("------------------------------", 1)[1].strip()
            else:
                m.visitor_message = m.body
    sent = list(Message.objects(sender=user.username).order_by("-sent_at"))
    for m in sent:
        m.recipient_display = _resolve_display_name(m.recipient)
    can_reply_email = role in ("receptionist", "admin")
    return render(request, template, {
        "user": user, "role": role,
        "inbox": inbox, "sent": sent,
        "contacts": _all_contacts(user.username),
        "can_reply_email": can_reply_email,
    })


def _can_reply_role(role):
    return role in ("receptionist", "admin")


def reply_contact_message(request, msg_id):
    """Send a real email reply to a website-contact visitor.

    Only receptionists and admins can use this. The reply is delivered to
    the visitor's email address via Django's email backend (console in dev,
    SMTP if EMAIL_HOST is configured) and a copy is logged in the staff
    member's Sent inbox.
    """
    user = current_user(request)
    if not user or user.role not in ("receptionist", "admin"):
        messages.error(request, "Only reception/admin can reply to website messages.")
        return redirect("home")

    original = Message.objects(id=msg_id).first()
    if not original:
        messages.error(request, "Message not found.")
        return redirect(f"{user.role}_messages" if user.role == "admin" else "receptionist_messages")

    # Extract visitor email
    visitor_email = ""
    if isinstance(original.sender, str) and original.sender.startswith("website:"):
        visitor_email = original.sender.split(":", 1)[1].strip()
    em = _CONTACT_EMAIL_RE.search(original.body or "")
    if em:
        visitor_email = em.group(1).strip() or visitor_email

    redirect_name = "admin_messages" if user.role == "admin" else "receptionist_messages"

    if request.method != "POST":
        return redirect(redirect_name)

    reply_subject = request.POST.get("subject", "").strip() or f"Re: {original.subject or 'Your message to HMTS'}"
    reply_body = request.POST.get("body", "").strip()
    if not reply_body:
        messages.error(request, "Reply body cannot be empty.")
        return redirect(redirect_name)
    if not visitor_email or "@" not in visitor_email:
        messages.error(request, "No valid visitor email found on this message.")
        return redirect(redirect_name)

    # Send the actual email
    full_body = (
        f"Hello,\n\n{reply_body}\n\n"
        f"— {user.full_name}\n"
        f"HMTS Reception & Admin Team\n"
        f"---\nIn reply to your message:\n{(original.body or '')[:500]}"
    )
    try:
        send_mail(
            subject=reply_subject,
            message=full_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[visitor_email],
            fail_silently=False,
        )
        email_ok = True
    except Exception as exc:  # noqa: BLE001
        email_ok = False
        messages.error(request, f"Email delivery failed: {exc}")

    # Always store a sent-copy so it appears in Sent + audit trail.
    Message(
        sender=user.username,
        recipient=f"website:{visitor_email}",
        subject=reply_subject,
        body=full_body,
    ).save()
    TrackingLog(
        actor=user.username,
        actor_role=user.role,
        action="contact_reply_email",
        details=f"Replied to {visitor_email} (delivered={email_ok})",
    ).save()

    if email_ok:
        messages.success(
            request,
            f"✅ Reply emailed to {visitor_email}. (In demo mode, the email is printed to the server console.)"
        )
    return redirect(redirect_name)



@role_required("doctor")
def doctor_messages(request):
    return _messages_view(request, "doctor", "doctor/messages.html", "doctor_messages")


@role_required("nurse")
def nurse_messages(request):
    return _messages_view(request, "nurse", "messages.html", "nurse_messages")


@role_required("receptionist")
def receptionist_messages(request):
    return _messages_view(request, "receptionist", "messages.html", "receptionist_messages")


@role_required("patient")
def patient_messages(request):
    return _messages_view(request, "patient", "messages.html", "patient_messages")


@role_required("admin")
def admin_messages(request):
    return _messages_view(request, "admin", "messages.html", "admin_messages")


@role_required("lab_tech")
def lab_messages(request):
    return _messages_view(request, "lab_tech", "messages.html", "lab_messages")


# ---------------------------------------------------------------------------
# Nurse station
# ---------------------------------------------------------------------------
@role_required("nurse")
def nurse_dashboard(request):
    user = current_user(request)
    return render(request, "nurse/dashboard.html", {
        "user": user, "role": "nurse",
        "tasks": Task.objects(assigned_to=user.username).order_by("priority", "due_at")[:10],
        "vitals": Vital.objects.order_by("-recorded_at")[:5],
        "stat_tasks": Task.objects(assigned_to=user.username, status__ne="Completed").count(),
        "stat_vitals_today": Vital.objects(recorded_by=user.username,
                                           recorded_at__gte=datetime.utcnow() - timedelta(days=1)).count(),
        "stat_critical": Task.objects(assigned_to=user.username, priority="Critical").count(),
    })


@role_required("nurse")
def nurse_patients(request):
    return render(request, "nurse/patients.html", {
        "user": current_user(request), "role": "nurse",
        "patients": Patient.objects.order_by("-registered_on"),
    })


@role_required("nurse")
def nurse_tasks(request):
    user = current_user(request)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "complete":
            t = Task.objects(id=request.POST["task_id"]).first()
            if t:
                t.status = "Completed"
                t.save()
                messages.success(request, "Task marked completed.")
        elif action == "create":
            Task(
                title=request.POST["title"],
                assigned_to=user.username,
                patient_name=request.POST.get("patient_name"),
                priority=request.POST.get("priority", "Normal"),
                notes=request.POST.get("notes", ""),
            ).save()
            messages.success(request, "Task added.")
        return redirect("nurse_tasks")
    return render(request, "nurse/tasks.html", {
        "user": user, "role": "nurse",
        "tasks": Task.objects(assigned_to=user.username).order_by("status", "priority"),
        "patients": Patient.objects.only("full_name").order_by("full_name"),
    })


@role_required("nurse")
def nurse_medication(request):
    return render(request, "nurse/medication.html", {
        "user": current_user(request), "role": "nurse",
        "prescriptions": Prescription.objects.order_by("-created_at")[:30],
        "inventory": PharmacyInventory.objects.order_by("medicine_name"),
    })


@role_required("nurse")
def nurse_vitals(request):
    user = current_user(request)
    if request.method == "POST":
        Vital(
            patient_name=request.POST["patient_name"],
            recorded_by=user.username,
            bp=request.POST.get("bp"),
            pulse=int(request.POST.get("pulse") or 0),
            temperature=float(request.POST.get("temperature") or 0),
            oxygen=int(request.POST.get("oxygen") or 0),
            respiration=int(request.POST.get("respiration") or 0),
        ).save()
        messages.success(request, "Vitals recorded.")
        return redirect("nurse_vitals")
    return render(request, "nurse/vitals.html", {
        "user": user, "role": "nurse",
        "vitals": Vital.objects.order_by("-recorded_at")[:50],
        "patients": Patient.objects.only("full_name"),
    })


@role_required("nurse")
def nurse_handover(request):
    user = current_user(request)
    if request.method == "POST":
        Message(
            sender=user.username,
            recipient=request.POST.get("recipient", "all-nurses"),
            subject="Shift Handover",
            body=request.POST["notes"],
        ).save()
        messages.success(request, "Handover note submitted.")
        return redirect("nurse_handover")
    notes = Message.objects(subject="Shift Handover").order_by("-sent_at")[:20]
    return render(request, "nurse/handover.html", {
        "user": user, "role": "nurse", "notes": notes,
        "nurses": Staff.objects(role="nurse"),
    })


# ---------------------------------------------------------------------------
# Reception desk
# ---------------------------------------------------------------------------
@role_required("receptionist")
def reception_dashboard(request):
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    appts_today = Appointment.objects(appointment_date__gte=today)
    return render(request, "reception/dashboard.html", {
        "user": current_user(request), "role": "receptionist",
        "stat_registrations": Patient.objects(registered_on__gte=today).count(),
        "stat_checkins": appts_today.filter(status="Checked-in").count(),
        "stat_waiting": appts_today.filter(status__in=["Checked-in", "Scheduled"]).count(),
        "stat_appts": appts_today.count(),
        "appointments": sort_appointments(appts_today)[:10],
        "doctors": Staff.objects(role="doctor"),
    })


@role_required("receptionist", "admin")
def reception_appointments(request):
    user = current_user(request)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            doctor = Staff.objects(id=request.POST["doctor_id"]).first()
            patient = Patient.objects(id=request.POST["patient_id"]).first()
            if not doctor or not patient:
                messages.error(request, "Patient or doctor not found.")
            elif not doctor.available:
                messages.error(request, f"{doctor.full_name} is currently Off-duty. Pick another doctor or ask Admin to mark them Available.")
            else:
                try:
                    appt_dt = datetime.fromisoformat(request.POST["appointment_date"])
                except (KeyError, ValueError):
                    messages.error(request, "Invalid date.")
                    return redirect("reception_appointments")
                if appt_dt < datetime.now().replace(second=0, microsecond=0):
                    messages.error(request, "Appointment date/time cannot be in the past.")
                    return redirect("reception_appointments")
                Appointment(
                    patient_name=patient.full_name,
                    patient_id=str(patient.id),
                    doctor_name=doctor.full_name,
                    doctor_id=str(doctor.id),
                    department=doctor.specialization,
                    appointment_date=appt_dt,
                    reason=request.POST.get("reason", ""),
                    priority=request.POST.get("priority", "Normal"),
                ).save()
                TrackingLog(actor=user.username, actor_role=request.session["role"],
                            action="schedule_appointment",
                            target=f"{patient.full_name} → {doctor.full_name}").save()
                messages.success(request, "Appointment scheduled.")
        elif action == "update_status":
            a = Appointment.objects(id=request.POST["appt_id"]).first()
            if a:
                a.status = request.POST["status"]
                a.save()
                messages.success(request, "Status updated.")
        return redirect("reception_appointments")
    return render(request, "reception/appointments.html", {
        "user": user, "role": request.session["role"],
        "appointments": sort_appointments(Appointment.objects),
        "doctors": Staff.objects(role="doctor", available=True),
        "patients": Patient.objects.only("full_name"),
    })


@role_required("receptionist")
def reception_doctors(request):
    return render(request, "reception/doctors.html", {
        "user": current_user(request), "role": "receptionist",
        "doctors": Staff.objects(role="doctor"),
    })


@role_required("receptionist", "admin")
def reception_billing(request):
    if request.method == "POST":
        b = Billing.objects(id=request.POST["bill_id"]).first()
        if b:
            paid = float(request.POST.get("paid_amount") or 0)
            b.paid_amount = paid
            b.payment_method = request.POST.get("payment_method", "Cash")
            if paid >= b.total_amount:
                b.status = "Paid"
            elif paid > 0:
                b.status = "Partial"
            b.save()
            messages.success(request, "Payment recorded.")
        return redirect("reception_billing")
    return render(request, "reception/billing.html", {
        "user": current_user(request), "role": request.session["role"],
        "bills": Billing.objects.order_by("-bill_date"),
        "now": datetime.now(),
    })


@role_required("receptionist", "admin")
def reception_logs(request):
    return render(request, "reception/logs.html", {
        "user": current_user(request), "role": request.session["role"],
        "logs": TrackingLog.objects.order_by("-timestamp")[:100],
    })


# ---------------------------------------------------------------------------
# Patient portal
# ---------------------------------------------------------------------------
@role_required("patient")
def patient_dashboard(request):
    user = current_user(request)
    appts = Appointment.objects(patient_name=user.full_name).order_by("appointment_date")
    upcoming = appts.filter(appointment_date__gte=datetime.utcnow())
    return render(request, "patient/dashboard.html", {
        "user": user, "role": "patient",
        "upcoming": upcoming[:5],
        "stat_upcoming": upcoming.count(),
        "stat_prescriptions": Prescription.objects(patient_name=user.full_name).count(),
        "stat_labs": LabReport.objects(patient_name=user.full_name).count(),
        "stat_unpaid": Billing.objects(patient_name=user.full_name,
                                       status__in=["Pending", "Partial", "Overdue"]).count(),
        "notifications": _patient_notifications(user),
    })


def _patient_notifications(user):
    out = []
    overdue = Billing.objects(patient_name=user.full_name, status="Overdue").count()
    if overdue:
        out.append({"type": "warning", "text": f"{overdue} overdue bill(s) — please settle soon."})
    pending = LabReport.objects(patient_name=user.full_name, status="Pending").count()
    if pending:
        out.append({"type": "info", "text": f"{pending} lab test(s) in progress."})
    upcoming = Appointment.objects(patient_name=user.full_name,
                                   appointment_date__gte=datetime.utcnow()).count()
    if upcoming:
        out.append({"type": "info", "text": f"You have {upcoming} upcoming appointment(s)."})
    return out


@role_required("patient")
def patient_appointments(request):
    user = current_user(request)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "book":
            doctor = Staff.objects(id=request.POST.get("doctor_id"), role="doctor").first()
            if not doctor:
                messages.error(request, "Please select a doctor.")
            elif not doctor.available:
                messages.error(request, f"{doctor.full_name} is currently not available. Please pick another doctor.")
            else:
                try:
                    appt_dt = datetime.fromisoformat(request.POST["appointment_date"])
                except (KeyError, ValueError):
                    messages.error(request, "Invalid date.")
                    return redirect("patient_appointments")
                if appt_dt < datetime.now().replace(second=0, microsecond=0):
                    messages.error(request, "Appointment date/time cannot be in the past.")
                    return redirect("patient_appointments")
                Appointment(
                    patient_name=user.full_name, patient_id=str(user.id),
                    doctor_name=doctor.full_name, doctor_id=str(doctor.id),
                    department=doctor.specialization,
                    appointment_date=appt_dt,
                    reason=request.POST.get("reason", ""),
                    priority=request.POST.get("priority", "Normal"),
                    status="Scheduled",
                ).save()
                TrackingLog(actor=user.username, actor_role="patient",
                            action="book_appointment_online",
                            target=f"{user.full_name} → {doctor.full_name}").save()
                messages.success(request, f"Appointment booked with {doctor.full_name}.")
            return redirect("patient_appointments")
        elif action == "cancel":
            a = Appointment.objects(id=request.POST.get("appt_id"),
                                    patient_name=user.full_name).first()
            if a and a.status in ("Scheduled", "Checked-in"):
                a.status = "Cancelled"
                a.save()
                messages.success(request, "Appointment cancelled.")
            return redirect("patient_appointments")
    appts = Appointment.objects(patient_name=user.full_name).order_by("-appointment_date")
    return render(request, "patient/appointments.html", {
        "user": user, "role": "patient",
        "appointments": appts,
        "doctors": Staff.objects(role="doctor", available=True).order_by("specialization", "full_name"),
    })


@role_required("patient")
def patient_records(request):
    user = current_user(request)
    return render(request, "patient/records.html", {
        "user": user, "role": "patient",
        "prescriptions": Prescription.objects(patient_name=user.full_name).order_by("-created_at"),
        "labs": LabReport.objects(patient_name=user.full_name).order_by("-requested_on"),
    })


@role_required("patient")
def patient_medications(request):
    user = current_user(request)
    return render(request, "patient/medications.html", {
        "user": user, "role": "patient",
        "prescriptions": Prescription.objects(patient_name=user.full_name).order_by("-created_at"),
    })


@role_required("patient")
def patient_billing(request):
    user = current_user(request)
    return render(request, "patient/billing.html", {
        "user": user, "role": "patient",
        "bills": Billing.objects(patient_name=user.full_name).order_by("-bill_date"),
    })


# ---------------------------------------------------------------------------
# Lab Technician portal — picks up lab requests, runs tests, posts results
# ---------------------------------------------------------------------------
LAB_PRIORITY = {"Pending": 0, "In-Progress": 1, "Completed": 2}


@role_required("lab_tech")
def lab_dashboard(request):
    user = current_user(request)
    labs = sorted(list(LabReport.objects),
                  key=lambda l: (LAB_PRIORITY.get(l.status, 9),
                                 l.requested_on or datetime.max))
    return render(request, "lab/dashboard.html", {
        "user": user, "role": "lab_tech",
        "stat_pending": LabReport.objects(status="Pending").count(),
        "stat_in_progress": LabReport.objects(status="In-Progress").count(),
        "stat_completed_today": LabReport.objects(
            status="Completed",
            completed_on__gte=datetime.utcnow() - timedelta(days=1)).count(),
        "labs": labs[:30],
    })


@role_required("lab_tech")
def lab_queue(request):
    user = current_user(request)
    if request.method == "POST":
        action = request.POST.get("action")
        lab = LabReport.objects(id=request.POST.get("lab_id")).first()
        if not lab:
            messages.error(request, "Lab request not found.")
            return redirect("lab_queue")
        if action == "start":
            lab.status = "In-Progress"
            lab.save()
            TrackingLog(actor=user.username, actor_role="lab_tech",
                        action="lab_start",
                        target=f"{lab.test_name} for {lab.patient_name}").save()
            messages.success(request, "Test marked In-Progress.")
        elif action == "complete":
            lab.status = "Completed"
            lab.result = request.POST.get("result", "")
            lab.notes = request.POST.get("notes", lab.notes or "")
            lab.completed_on = datetime.utcnow()
            lab.save()
            TrackingLog(actor=user.username, actor_role="lab_tech",
                        action="lab_complete",
                        target=f"{lab.test_name} for {lab.patient_name}").save()
            messages.success(request, "Result posted to patient & doctor record.")
        return redirect("lab_queue")
    labs = sorted(list(LabReport.objects),
                  key=lambda l: (LAB_PRIORITY.get(l.status, 9),
                                 l.requested_on or datetime.max))
    return render(request, "lab/queue.html", {
        "user": user, "role": "lab_tech", "labs": labs,
    })
