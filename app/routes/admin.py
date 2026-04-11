"""
app/routes/admin.py - Platform Admin Panel

Only accessible with the ADMIN_SECRET_KEY set in .env
No separate login needed — admin accesses via secret URL token.

Routes:
  GET  /admin/<secret>              → Admin dashboard (all businesses)
  POST /admin/<secret>/add-business → Manually add a business
  POST /admin/<secret>/toggle/<id>  → Activate / deactivate a business
  GET  /admin/<secret>/business/<id>→ View one business's full details
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from app import db
from app.models.business import Business
from app.models.service import Service
from app.models.slot import Slot
from app.models.appointment import Appointment
import os

admin_bp = Blueprint("admin", __name__)


def require_admin(secret):
    """
    Validates the secret token in the URL.
    If wrong, returns 404 (not 403) so attackers don't know the route exists.
    """
    expected = os.getenv("ADMIN_SECRET_KEY", "change-this-admin-secret")
    if secret != expected:
        abort(404)


@admin_bp.route("/admin/<string:secret>")
def admin_dashboard(secret):
    """
    Main admin panel — lists all businesses with stats.
    URL: /admin/your-secret-key
    """
    require_admin(secret)

    businesses = Business.query.order_by(Business.created_at.desc()).all()

    # Build stats for each business
    stats = {}
    for biz in businesses:
        service_ids = [s.id for s in biz.services]
        slot_ids = [sl.id for s in biz.services for sl in s.slots]

        total_appointments = Appointment.query.join(Slot).join(Service).filter(
            Service.business_id == biz.id
        ).count()

        pending = Appointment.query.join(Slot).join(Service).filter(
            Service.business_id == biz.id,
            Appointment.status == "pending"
        ).count()

        stats[biz.id] = {
            "services": len(biz.services),
            "total_appointments": total_appointments,
            "pending": pending,
        }

    return render_template(
        "admin/dashboard.html",
        businesses=businesses,
        stats=stats,
        secret=secret,
    )


@admin_bp.route("/admin/<string:secret>/add-business", methods=["POST"])
def admin_add_business(secret):
    """Manually add a new business from the admin panel."""
    require_admin(secret)

    name     = request.form.get("name", "").strip()
    email    = request.form.get("email", "").strip().lower()
    phone    = request.form.get("phone", "").strip()
    password = request.form.get("password", "password123")
    address  = request.form.get("address", "").strip()

    if not name or not email or not phone:
        flash("Name, email and phone are required.", "danger")
        return redirect(url_for("admin.admin_dashboard", secret=secret))

    if Business.query.filter_by(email=email).first():
        flash(f"Email {email} is already registered.", "danger")
        return redirect(url_for("admin.admin_dashboard", secret=secret))

    business = Business(
        name=name,
        email=email,
        phone=phone,
        address=address,
        password_hash="placeholder",
    )
    business.set_password(password)
    business.generate_slug()

    try:
        db.session.add(business)
        db.session.commit()
        flash(
            f"Business '{name}' created! "
            f"Booking link: /book/{business.slug} | "
            f"Login: {email} / {password}",
            "success"
        )
    except Exception as e:
        db.session.rollback()
        flash(f"Error creating business: {str(e)}", "danger")

    return redirect(url_for("admin.admin_dashboard", secret=secret))


@admin_bp.route("/admin/<string:secret>/toggle/<int:business_id>", methods=["POST"])
def admin_toggle_business(secret, business_id):
    """Activate or deactivate a business account."""
    require_admin(secret)

    business = Business.query.get_or_404(business_id)
    business.is_active = not business.is_active

    try:
        db.session.commit()
        status = "activated" if business.is_active else "deactivated"
        flash(f"'{business.name}' has been {status}.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error: {str(e)}", "danger")

    return redirect(url_for("admin.admin_dashboard", secret=secret))


@admin_bp.route("/admin/<string:secret>/business/<int:business_id>")
def admin_view_business(secret, business_id):
    """View full details of one business — all appointments, services, slots."""
    require_admin(secret)

    business = Business.query.get_or_404(business_id)

    appointments = (
        Appointment.query
        .join(Slot, Appointment.slot_id == Slot.id)
        .join(Service, Slot.service_id == Service.id)
        .filter(Service.business_id == business_id)
        .order_by(Appointment.booked_at.desc())
        .all()
    )

    services = Service.query.filter_by(business_id=business_id).all()

    return render_template(
        "admin/business_detail.html",
        business=business,
        appointments=appointments,
        services=services,
        secret=secret,
    )
