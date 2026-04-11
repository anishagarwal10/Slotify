"""
app/services/booking_service.py - Core Booking Logic

This is the heart of the application.
All database writes go through this layer so that:
1. Business logic stays out of route handlers
2. Transactions are managed correctly
3. Double-booking is prevented atomically

The golden rule: slot.is_booked = True and Appointment creation
happen in the SAME transaction. If either fails, both roll back.
"""

from app import db
from app.models.slot import Slot
from app.models.appointment import Appointment
from app.services.whatsapp_service import send_booking_confirmation


def book_appointment(slot_id: int, customer_name: str, customer_phone: str, notes: str = "") -> dict:
    """
    Books an appointment for a customer.

    Steps:
    1. Fetch slot and lock it for update (prevents race conditions)
    2. Check it's not already booked
    3. Create Appointment record
    4. Mark slot as booked
    5. Commit both in one transaction
    6. Send WhatsApp confirmation

    Args:
        slot_id: ID of the slot to book
        customer_name: Customer's full name
        customer_phone: Customer's WhatsApp-capable phone (with country code)
        notes: Optional message from customer

    Returns:
        dict with success status and appointment details

    Raises:
        ValueError: If slot is already booked or doesn't exist
    """

    # Use with_for_update() to lock the slot row in the DB during this transaction.
    # This prevents two simultaneous requests from both seeing is_booked=False
    # and both successfully booking the same slot (race condition / double booking).
    slot = Slot.query.with_for_update().get(slot_id)

    if not slot:
        raise ValueError("Slot not found.")

    if slot.is_booked:
        raise ValueError("This slot has already been booked. Please choose another.")

    try:
        # Create the appointment record
        appointment = Appointment(
            slot_id=slot.id,
            customer_name=customer_name.strip(),
            customer_phone=customer_phone.strip(),
            customer_notes=notes.strip() if notes else "",
            status="pending",
        )
        db.session.add(appointment)

        # Mark slot as booked — this happens in the SAME transaction
        slot.is_booked = True

        # Commit both changes atomically
        db.session.commit()

    except Exception as e:
        # If anything goes wrong, roll back everything
        db.session.rollback()
        raise RuntimeError(f"Booking failed due to a database error: {str(e)}")

    # Send WhatsApp confirmation AFTER the transaction succeeds
    # (If WhatsApp fails, booking is still saved — don't let messaging break bookings)
    try:
        send_booking_confirmation(appointment)
    except Exception as e:
        # Log the error but don't fail the booking
        print(f"⚠️ WhatsApp notification failed: {e}")

    return {
        "success": True,
        "tracking_id": appointment.tracking_id,
        "message": f"Appointment booked! Your tracking ID is {appointment.tracking_id}",
        "appointment": appointment.to_dict(),
    }


def get_appointment_by_tracking_id(tracking_id: str) -> dict:
    """
    Fetches appointment status using the tracking ID.

    Args:
        tracking_id: The unique tracking ID (e.g., "SL-A3F7C2")

    Returns:
        Appointment dict with full slot/service/business details

    Raises:
        ValueError: If no appointment found with that ID
    """
    appointment = Appointment.query.filter_by(tracking_id=tracking_id.upper()).first()

    if not appointment:
        raise ValueError(f"No appointment found with tracking ID: {tracking_id}")

    return appointment.to_dict()


def update_appointment_status(appointment_id: int, new_status: str) -> dict:
    """
    Updates appointment status from the business dashboard.

    Valid statuses: pending → confirmed → completed / cancelled

    Args:
        appointment_id: Database ID of the appointment
        new_status: One of the STATUS_CHOICES

    Returns:
        Updated appointment dict
    """
    valid_statuses = ["pending", "confirmed", "completed", "cancelled"]
    if new_status not in valid_statuses:
        raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")

    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        raise ValueError("Appointment not found.")

    appointment.status = new_status

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise RuntimeError(f"Status update failed: {str(e)}")

    return appointment.to_dict()
