"""
app/routes/dashboard.py - Dashboard and Frontend HTML Routes

All dashboard routes are protected with @login_required.
Each business only sees their own data via current_user.
"""

from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from app.models.business import Business
from app.models.appointment import Appointment
from app.models.service import Service
from app.models.slot import Slot

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    """Redirect root to login or dashboard depending on auth state."""
    from flask_login import current_user
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))
    return redirect(url_for("auth.login"))


@dashboard_bp.route("/book/<string:slug>")
def booking_page(slug):
    """
    Public customer-facing booking page — identified by business slug.
    URL: /book/style-hub-salon
    No login required — customers use this.
    """
    business = Business.query.filter_by(slug=slug, is_active=True).first_or_404()
    services = Service.query.filter_by(
        business_id=business.id,
        is_active=True
    ).all()

    return render_template(
        "booking.html",
        business=business,
        services=services,
    )


@dashboard_bp.route("/track")
@dashboard_bp.route("/track/<string:tracking_id>")
def tracking_page(tracking_id=None):
    """Customer appointment tracking page — no login required."""
    return render_template("tracking.html", tracking_id=tracking_id)


@dashboard_bp.route("/dashboard")
@login_required  # Redirects to /login if not authenticated
def dashboard():
    """
    Business dashboard — shows only the CURRENT logged-in business's data.
    current_user is set by Flask-Login from the session.
    """
    # All appointments for THIS business only
    appointments = (
        Appointment.query
        .join(Slot, Appointment.slot_id == Slot.id)
        .join(Service, Slot.service_id == Service.id)
        .filter(Service.business_id == current_user.id)
        .order_by(Appointment.booked_at.desc())
        .all()
    )

    services = Service.query.filter_by(
        business_id=current_user.id,
        is_active=True
    ).all()

    return render_template(
        "dashboard.html",
        business=current_user,
        appointments=appointments,
        services=services,
    )

