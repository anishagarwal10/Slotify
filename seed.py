"""
seed.py — Populate the database with TWO demo businesses for testing.

Run with:  python seed.py

Creates:
  Business 1 → Style Hub Salon    → /book/style-hub-salon
  Business 2 → QuickFix Clinic    → /book/quickfix-clinic

Login credentials for both:
  Email:    admin@stylehub.com  / admin@quickfix.com
  Password: password123
"""

from datetime import date, timedelta
from app import create_app, db
from app.models.business import Business
from app.models.service import Service
from app.models.slot import Slot
from app.models.appointment import Appointment

app = create_app("development")

with app.app_context():
    db.drop_all()
    db.create_all()
    print("✅ Tables created.")

    # ── Business 1: Salon ──────────────────────────────────────────
    b1 = Business(
        name="Style Hub Salon",
        email="admin@stylehub.com",
        phone="+919876543210",
        password_hash="placeholder",
        address="12 MG Road, Agra, UP",
        description="Premium unisex salon.",
    )
    b1.set_password("password123")
    b1.generate_slug()
    db.session.add(b1)
    db.session.flush()

    salon_services = [
        Service(business_id=b1.id, name="Haircut",     duration_minutes=30, price=350),
        Service(business_id=b1.id, name="Beard Trim",  duration_minutes=20, price=200),
        Service(business_id=b1.id, name="Hair Colour", duration_minutes=90, price=1200),
    ]
    for s in salon_services:
        db.session.add(s)
    db.session.flush()

    # ── Business 2: Clinic ─────────────────────────────────────────
    b2 = Business(
        name="QuickFix Clinic",
        email="admin@quickfix.com",
        phone="+919988776655",
        password_hash="placeholder",
        address="45 Civil Lines, Agra, UP",
        description="General physician & health checkups.",
    )
    b2.set_password("password123")
    b2.generate_slug()
    db.session.add(b2)
    db.session.flush()

    clinic_services = [
        Service(business_id=b2.id, name="General Consultation", duration_minutes=20, price=500),
        Service(business_id=b2.id, name="Blood Test",           duration_minutes=10, price=300),
        Service(business_id=b2.id, name="BP & Sugar Checkup",   duration_minutes=15, price=200),
    ]
    for s in clinic_services:
        db.session.add(s)
    db.session.flush()

    # ── Slots for all services (today + tomorrow) ──────────────────
    today    = date.today()
    tomorrow = today + timedelta(days=1)
    times    = [("09:00","09:30"),("09:30","10:00"),("10:00","10:30"),
                ("10:30","11:00"),("11:00","11:30"),("14:00","14:30"),
                ("14:30","15:00"),("15:00","15:30")]

    all_services = salon_services + clinic_services
    slot_count = 0
    for svc in all_services:
        for d in [today, tomorrow]:
            for start, end in times:
                db.session.add(Slot(service_id=svc.id, date=d,
                                    start_time=start, end_time=end))
                slot_count += 1
    db.session.flush()

    # ── Sample appointment for Business 1 ─────────────────────────
    sample_slot = Slot.query.filter_by(
        service_id=salon_services[0].id, date=today, start_time="09:00"
    ).first()
    if sample_slot:
        sample_slot.is_booked = True
        db.session.add(Appointment(
            slot_id=sample_slot.id,
            customer_name="Priya Sharma",
            customer_phone="+919123456789",
            tracking_id="SL-DEMO01",
            status="confirmed",
        ))

    db.session.commit()

    print(f"✅ 2 businesses, {len(all_services)} services, {slot_count} slots created.")
    print()
    print("─" * 50)
    print("  BUSINESS 1 — Style Hub Salon")
    print(f"  Login    → http://localhost:5000/login")
    print(f"  Email    → admin@stylehub.com  | Password → password123")
    print(f"  Booking  → http://localhost:5000/book/{b1.slug}")
    print()
    print("  BUSINESS 2 — QuickFix Clinic")
    print(f"  Login    → http://localhost:5000/login")
    print(f"  Email    → admin@quickfix.com  | Password → password123")
    print(f"  Booking  → http://localhost:5000/book/{b2.slug}")
    print()
    print("  Track    → http://localhost:5000/track/SL-DEMO01")
    print("  Admin    → http://localhost:5000/admin/mysecretadmin123")
    print("─" * 50)
