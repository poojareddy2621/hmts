"""DRF API endpoints for HMTS collections."""
import json
from bson import ObjectId
from django.http import JsonResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import (
    Patient, Staff, Appointment, Billing, LabReport,
    PharmacyInventory, TrackingLog, Prescription, Vital, Task, Message,
)


def _serialize(doc):
    data = json.loads(doc.to_json())
    if "_id" in data and isinstance(data["_id"], dict):
        data["id"] = data["_id"].get("$oid")
        del data["_id"]
    return data


def _list(qs):
    return [_serialize(d) for d in qs]


@api_view(["GET"])
def api_patients(request):
    return Response(_list(Patient.objects))


@api_view(["GET"])
def api_staff(request):
    role = request.GET.get("role")
    qs = Staff.objects(role=role) if role else Staff.objects
    return Response(_list(qs))


@api_view(["GET"])
def api_appointments(request):
    return Response(_list(Appointment.objects.order_by("-appointment_date")))


@api_view(["GET"])
def api_billing(request):
    return Response(_list(Billing.objects.order_by("-bill_date")))


@api_view(["GET"])
def api_lab_reports(request):
    return Response(_list(LabReport.objects.order_by("-requested_on")))


@api_view(["GET"])
def api_pharmacy(request):
    return Response(_list(PharmacyInventory.objects))


@api_view(["GET"])
def api_tracking(request):
    return Response(_list(TrackingLog.objects.order_by("-timestamp")[:200]))


@api_view(["GET"])
def api_prescriptions(request):
    return Response(_list(Prescription.objects.order_by("-created_at")))


@api_view(["GET"])
def api_vitals(request):
    return Response(_list(Vital.objects.order_by("-recorded_at")))


@api_view(["GET"])
def api_tasks(request):
    return Response(_list(Task.objects))


@api_view(["GET"])
def api_messages(request):
    return Response(_list(Message.objects.order_by("-sent_at")))
