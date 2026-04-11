"""
app/routes/slots.py - Slot Management API Routes

POST /api/add-slot            — Business creates a time slot (auth required)
GET  /api/slots/<service_id>  — List available slots for a service (public)
DELETE /api/slots/<id>        — Remove a slot (auth required, ownership check)
"""

from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from datetime import date
from app import db
from app.models.slot import Slot
from app.models.service import Service
from app.utils.validators import validate_slot_data

slots_bp = Blueprint("slots", __name__)


@slots_bp.route("/add-slot", methods=["POST"])
@login_required
def add_slot():
    """
    Add a new time slot for a service.
    Verifies the service belongs to the logged-in business.
    """
    data = request.get_json()

    if not data:
        return jsonify({"success": False, "error": "Request body must be JSON."}), 400

    is_valid, error = validate_slot_data(data)
    if not is_valid:
        return jsonify({"success": False, "error": error}), 400

    service = Service.query.get(data["service_id"])
    if not service:
        return jsonify({"success": False, "error": "Service not found."}), 404

    # Security: only the owning business can add slots to their service
    if service.business_id != current_user.id:
        return jsonify({"success": False, "error": "Not authorized."}), 403

    # Prevent duplicate slots
    existing = Slot.query.filter_by(
        service_id=data["service_id"],
        date=date.fromisoformat(data["date"]),
        start_time=data["start_time"],
    ).first()

    if existing:
        return jsonify({
            "success": False,
            "error": "A slot already exists for this service at this date and time."
        }), 409

    slot = Slot(
        service_id=data["service_id"],
        date=date.fromisoformat(data["date"]),
        start_time=data["start_time"],
        end_time=data["end_time"],
        is_booked=False,
    )

    try:
        db.session.add(slot)
        db.session.commit()
        return jsonify({"success": True, "slot": slot.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": f"Database error: {str(e)}"}), 500


@slots_bp.route("/slots/<int:service_id>", methods=["GET"])
def get_slots(service_id):
    """
    Get all available (unbooked) future slots for a service.
    Public endpoint — used by the customer booking page.
    """
    service = Service.query.get(service_id)
    if not service:
        return jsonify({"success": False, "error": "Service not found."}), 404

    query = Slot.query.filter_by(
        service_id=service_id,
        is_booked=False
    ).filter(Slot.date >= date.today())

    date_filter = request.args.get("date")
    if date_filter:
        try:
            query = query.filter(Slot.date == date.fromisoformat(date_filter))
        except ValueError:
            return jsonify({"success": False, "error": "Invalid date format."}), 400

    slots = query.order_by(Slot.date, Slot.start_time).all()

    return jsonify({
        "success": True,
        "service": service.to_dict(),
        "slots": [s.to_dict() for s in slots],
    }), 200


@slots_bp.route("/slots/<int:slot_id>", methods=["DELETE"])
@login_required
def delete_slot(slot_id):
    """Delete an unbooked slot — ownership verified."""
    slot = Slot.query.get(slot_id)
    if not slot:
        return jsonify({"success": False, "error": "Slot not found."}), 404

    # Ownership check
    if slot.service.business_id != current_user.id:
        return jsonify({"success": False, "error": "Not authorized."}), 403

    if slot.is_booked:
        return jsonify({
            "success": False,
            "error": "Cannot delete a slot that has already been booked."
        }), 409

    try:
        db.session.delete(slot)
        db.session.commit()
        return jsonify({"success": True, "message": "Slot deleted."}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
