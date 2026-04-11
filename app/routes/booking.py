"""
app/routes/booking.py - Booking & Tracking API Routes

POST /api/book-appointment  — Book a slot (no login required)
GET  /api/track/<tracking_id> — Check appointment status

These are the most critical endpoints: they're what users interact with.
"""

from flask import Blueprint, request, jsonify
from app.services.booking_service import (
    book_appointment,
    get_appointment_by_tracking_id,
    update_appointment_status,
)
from app.utils.validators import validate_name, validate_phone, sanitize_string

# Blueprint groups related routes. Registered in app/__init__.py with prefix /api
booking_bp = Blueprint("booking", __name__)


@booking_bp.route("/book-appointment", methods=["POST"])
def book_appointment_route():
    """
    Book an appointment — no login required.

    Request JSON:
    {
        "slot_id": 3,
        "customer_name": "Rahul Sharma",
        "customer_phone": "+919876543210",
        "notes": "Please confirm before 9am"   ← optional
    }

    Response (success):
    {
        "success": true,
        "tracking_id": "SL-A3F7C2",
        "message": "Appointment booked! ...",
        "appointment": { ... }
    }

    Response (error):
    {
        "success": false,
        "error": "This slot has already been booked."
    }
    """
    data = request.get_json()

    if not data:
        return jsonify({"success": False, "error": "Request body must be JSON."}), 400

    # --- Validate inputs ---

    slot_id = data.get("slot_id")
    if not slot_id or not isinstance(slot_id, int):
        return jsonify({"success": False, "error": "slot_id must be a valid integer."}), 400

    name = data.get("customer_name", "")
    name_valid, name_error = validate_name(name)
    if not name_valid:
        return jsonify({"success": False, "error": name_error}), 400

    phone = data.get("customer_phone", "")
    phone_valid, phone_error = validate_phone(phone)
    if not phone_valid:
        return jsonify({"success": False, "error": phone_error}), 400

    notes = sanitize_string(data.get("notes", ""), max_length=500)

    # --- Book the appointment ---
    try:
        result = book_appointment(
            slot_id=slot_id,
            customer_name=name,
            customer_phone=phone,
            notes=notes,
        )
        return jsonify(result), 201  # 201 Created

    except ValueError as e:
        # Expected errors (slot taken, not found, etc.)
        return jsonify({"success": False, "error": str(e)}), 409  # 409 Conflict

    except RuntimeError as e:
        # Unexpected DB errors
        return jsonify({"success": False, "error": str(e)}), 500


@booking_bp.route("/track/<string:tracking_id>", methods=["GET"])
def track_appointment(tracking_id):
    """
    Look up appointment status using a tracking ID.
    
    URL: GET /api/track/SL-A3F7C2

    Response:
    {
        "id": 1,
        "tracking_id": "SL-A3F7C2",
        "customer_name": "Rahul Sharma",
        "status": "confirmed",
        "slot": { "date": "2025-04-05", "start_time": "10:00", ... },
        "service": { "name": "Haircut", "duration_minutes": 30, ... },
        "business": { "name": "Style Hub", ... }
    }
    """
    if not tracking_id or len(tracking_id) < 3:
        return jsonify({"success": False, "error": "Invalid tracking ID format."}), 400

    try:
        appointment = get_appointment_by_tracking_id(tracking_id)
        return jsonify({"success": True, "appointment": appointment}), 200

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404


@booking_bp.route("/appointments/<int:appointment_id>/status", methods=["PATCH"])
def update_status(appointment_id):
    """
    Update appointment status from the business dashboard.

    Request JSON:
    {
        "status": "confirmed"
    }

    Valid statuses: pending, confirmed, completed, cancelled
    """
    data = request.get_json()
    if not data or not data.get("status"):
        return jsonify({"success": False, "error": "status field is required."}), 400

    try:
        appointment = update_appointment_status(appointment_id, data["status"])
        return jsonify({"success": True, "appointment": appointment}), 200

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400

    except RuntimeError as e:
        return jsonify({"success": False, "error": str(e)}), 500
