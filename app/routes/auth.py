"""
app/routes/auth.py - Business Authentication Routes

GET  /register  → Show registration form
POST /register  → Create new business account
GET  /login     → Show login form
POST /login     → Authenticate and start session
GET  /logout    → End session
"""

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models.business import Business

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    Business self-registration page.
    On GET:  show the form.
    On POST: validate, create account, auto-login, redirect to dashboard.
    """
    # If already logged in, go straight to dashboard
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        email    = request.form.get("email", "").strip().lower()
        phone    = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm_password", "")
        address  = request.form.get("address", "").strip()
        description = request.form.get("description", "").strip()

        # --- Validation ---
        errors = []

        if not name or len(name) < 2:
            errors.append("Business name must be at least 2 characters.")

        if not email or "@" not in email:
            errors.append("Please enter a valid email address.")

        if not phone or len(phone) < 10:
            errors.append("Please enter a valid phone number.")

        if not password or len(password) < 6:
            errors.append("Password must be at least 6 characters.")

        if password != confirm:
            errors.append("Passwords do not match.")

        # Check email is not already registered
        if Business.query.filter_by(email=email).first():
            errors.append("This email is already registered. Please log in.")

        if errors:
            for error in errors:
                flash(error, "danger")
            # Re-render form with values filled in (except password)
            return render_template("auth/register.html",
                                   name=name, email=email,
                                   phone=phone, address=address,
                                   description=description)

        # --- Create the business ---
        business = Business(
            name=name,
            email=email,
            phone=phone,
            address=address,
            description=description,
            password_hash="placeholder",  # will be set below
        )

        # Hash the password securely
        business.set_password(password)

        # Auto-generate unique URL slug from business name
        business.generate_slug()

        try:
            db.session.add(business)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash("Registration failed due to a database error. Please try again.", "danger")
            return render_template("auth/register.html")

        # Auto-login after registration
        login_user(business)
        flash(f"Welcome to Slotify, {business.name}! Your account is ready.", "success")
        return redirect(url_for("dashboard.dashboard"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    Business login page.
    On POST: check email + password, start session, redirect to dashboard.
    """
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"

        business = Business.query.filter_by(email=email).first()

        if not business or not business.check_password(password):
            flash("Invalid email or password. Please try again.", "danger")
            return render_template("auth/login.html", email=email)

        if not business.is_active:
            flash("This account has been deactivated. Contact support.", "danger")
            return render_template("auth/login.html")

        # Start the session — remember=True keeps them logged in for 30 days
        login_user(business, remember=remember)
        flash(f"Welcome back, {business.name}!", "success")

        # Redirect to the page they were trying to visit, or dashboard
        next_page = request.args.get("next")
        return redirect(next_page or url_for("dashboard.dashboard"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """End the session and redirect to login page."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
