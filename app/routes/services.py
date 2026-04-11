"""
app/routes/services.py - Service Management API Routes

POST /api/add-service         — Create a new service (auth required)
GET  /api/services/<slug>     — List services for a business (public)
DELETE /api/services/<id>     — Soft-delete a service (auth required)
"""

from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models.service import Service
from app.models.business import Business
from app.utils.validators import validate_service_data, sanitize_string

services_bp = Blueprint("services", __name__)


@services_bp.route("/add-service", methods=["POST"])
@login_required
def add_service():
    """
    Add a new service — always scoped to the logged-in business.
    The business_id comes from current_user, not from the request body.
    """
    data = request.get_json()

    if not data:
        return jsonify({"success": False, "error": "Request body must be JSON."}), 400

    # Force business_id to be the logged-in business — prevents spoofing
    data["business_id"] = current_user.id

    is_valid, error = validate_service_data(data)
    if not is_valid:
        return jsonify({"success": False, "error": error}), 400

    service = Service(
        business_id=current_user.id,
        name=data["name"].strip(),
        description=sanitize_string(data.get("description", "")),
        duration_minutes=int(data["duration_minutes"]),
        price=float(data.get("price", 0)),
        is_active=True,
    )

    try:
        db.session.add(service)
        db.session.commit()
        return jsonify({"success": True, "service": service.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": f"Database error: {str(e)}"}), 500


@services_bp.route("/services/<string:slug>", methods=["GET"])
def get_services(slug):
    """
    Get all active services for a business by slug.
    Public endpoint — used by the booking page.
    URL: GET /api/services/style-hub-salon
    """
    business = Business.query.filter_by(slug=slug, is_active=True).first()
    if not business:
        return jsonify({"success": False, "error": "Business not found."}), 404

    services = Service.query.filter_by(
        business_id=business.id,
        is_active=True
    ).order_by(Service.name).all()

    return jsonify({
        "success": True,
        "business": business.to_dict(),
        "services": [s.to_dict() for s in services],
    }), 200


@services_bp.route("/services/<int:service_id>", methods=["DELETE"])
@login_required
def delete_service(service_id):
    """
    Soft-delete a service.
    Verifies the service belongs to the logged-in business before deleting.
    """
    service = Service.query.get(service_id)
    if not service:
        return jsonify({"success": False, "error": "Service not found."}), 404

    # Security check: only the owning business can delete their service
    if service.business_id != current_user.id:
        return jsonify({"success": False, "error": "Not authorized."}), 403

    service.is_active = False

    try:
        db.session.commit()
        return jsonify({"success": True, "message": "Service deactivated."}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
