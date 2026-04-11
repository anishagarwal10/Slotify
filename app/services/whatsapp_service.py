"""
app/services/whatsapp_service.py - WhatsApp Messaging via Twilio

Twilio's WhatsApp Sandbox lets you test without a verified number.
For production, you register a WhatsApp Business number through Twilio.

SETUP STEPS:
1. Sign up at https://www.twilio.com
2. Go to Messaging → Try WhatsApp
3. Join sandbox by sending the code to +1 415 523 8886
4. Copy ACCOUNT_SID, AUTH_TOKEN, and FROM number to your .env file
5. Set BASE_URL to your deployed URL for the tracking link
"""

from flask import current_app
from twilio.rest import Client


def _get_twilio_client():
    """
    Creates a Twilio client using credentials from Flask config.
    Called lazily (on first use) so the app can start without credentials.
    """
    account_sid = current_app.config["TWILIO_ACCOUNT_SID"]
    auth_token = current_app.config["TWILIO_AUTH_TOKEN"]

    if not account_sid or not auth_token:
        raise RuntimeError(
            "Twilio credentials not configured. "
            "Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN in your .env file."
        )

    return Client(account_sid, auth_token)


def send_booking_confirmation(appointment) -> bool:
    """
    Sends a WhatsApp confirmation message to the customer after booking.

    Message includes:
    - Business name and service
    - Date and time
    - Tracking ID
    - Link to track appointment online

    Args:
        appointment: Appointment model instance (with loaded relationships)

    Returns:
        True if message sent successfully
    """
    client = _get_twilio_client()

    # Build the tracking URL the customer will use
    base_url = current_app.config["BASE_URL"]
    tracking_url = f"{base_url}/track/{appointment.tracking_id}"

    # Pull details from related models
    slot = appointment.slot
    service = slot.service
    business = service.business

    # Format the message
    message_body = (
        f"✅ *Booking Confirmed — Slotify*\n\n"
        f"Hi {appointment.customer_name}! Your appointment is booked.\n\n"
        f"📍 *Business:* {business.name}\n"
        f"💼 *Service:* {service.name}\n"
        f"📅 *Date:* {slot.date.strftime('%d %B %Y')}\n"
        f"⏰ *Time:* {slot.start_time} – {slot.end_time}\n\n"
        f"🔖 *Your Tracking ID:* `{appointment.tracking_id}`\n"
        f"🔗 Track status: {tracking_url}\n\n"
        f"To cancel or reschedule, reply to this message or contact {business.phone}."
    )

    # Format the customer's phone as a WhatsApp address
    # Phone must include country code: e.g., +91 9876543210 → whatsapp:+919876543210
    customer_whatsapp = f"whatsapp:{appointment.customer_phone}"
    from_number = current_app.config["TWILIO_WHATSAPP_FROM"]

    message = client.messages.create(
        body=message_body,
        from_=from_number,
        to=customer_whatsapp,
    )

    print(f"📱 WhatsApp sent to {customer_whatsapp} | SID: {message.sid}")
    return True


def send_status_update(appointment) -> bool:
    """
    Sends a WhatsApp update when business changes appointment status.
    
    Args:
        appointment: Appointment model instance

    Returns:
        True if message sent successfully
    """
    client = _get_twilio_client()

    slot = appointment.slot
    service = slot.service
    business = service.business

    status_emoji = {
        "confirmed": "✅",
        "cancelled": "❌",
        "completed": "🎉",
        "pending": "⏳",
    }

    emoji = status_emoji.get(appointment.status, "📋")

    message_body = (
        f"{emoji} *Appointment Update — Slotify*\n\n"
        f"Hi {appointment.customer_name}, your appointment status has been updated.\n\n"
        f"📋 *Status:* {appointment.status.upper()}\n"
        f"💼 *Service:* {service.name} at {business.name}\n"
        f"📅 *Date:* {slot.date.strftime('%d %B %Y')} at {slot.start_time}\n"
        f"🔖 *Tracking ID:* {appointment.tracking_id}\n\n"
        f"Questions? Contact {business.phone}"
    )

    customer_whatsapp = f"whatsapp:{appointment.customer_phone}"
    from_number = current_app.config["TWILIO_WHATSAPP_FROM"]

    message = client.messages.create(
        body=message_body,
        from_=from_number,
        to=customer_whatsapp,
    )

    print(f"📱 Status update sent | SID: {message.sid}")
    return True
