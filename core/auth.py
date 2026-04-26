"""Lightweight session-based auth + role gating."""
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from .models import Staff, Patient, TrackingLog


def authenticate_user(username, password):
    """Return (user_doc, role) or (None, None)."""
    staff = Staff.objects(username=username, password=password).first()
    if staff:
        return staff, staff.role
    patient = Patient.objects(username=username, password=password).first()
    if patient:
        return patient, "patient"
    return None, None


def login_user(request, user, role):
    request.session["user_id"] = str(user.id)
    request.session["username"] = user.username
    request.session["full_name"] = user.full_name
    request.session["role"] = role
    TrackingLog(actor=user.username, actor_role=role, action="login",
                details=f"{user.full_name} logged in").save()


def logout_user(request):
    if request.session.get("username"):
        TrackingLog(actor=request.session["username"],
                    actor_role=request.session.get("role"),
                    action="logout").save()
    request.session.flush()


def current_user(request):
    role = request.session.get("role")
    uid = request.session.get("user_id")
    if not role or not uid:
        return None
    if role == "patient":
        return Patient.objects(id=uid).first()
    return Staff.objects(id=uid).first()


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            role = request.session.get("role")
            if not role:
                messages.error(request, "Please log in to continue.")
                return redirect("login")
            if allowed_roles and role not in allowed_roles:
                messages.error(request, "You don't have permission to view that page.")
                return redirect(f"{role}_dashboard")
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator
