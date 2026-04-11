"""
config.py - Slotify Configuration
All environment settings live here. Never hardcode secrets in code.
Switch between DevelopmentConfig and ProductionConfig via ENV variable.
"""

import os
from dotenv import load_dotenv

# Load .env file into environment variables
load_dotenv()


class BaseConfig:
    """Settings shared across all environments."""
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Admin panel secret — part of the URL, e.g. /admin/mysecret123
    ADMIN_SECRET_KEY = os.getenv("ADMIN_SECRET_KEY", "admin-secret-change-this")

    # Twilio WhatsApp credentials
    TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
    TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")

    # Base URL used to build tracking links in WhatsApp messages
    BASE_URL = os.getenv("BASE_URL", "http://localhost:5000")


class DevelopmentConfig(BaseConfig):
    """Local development — uses SQLite for zero setup."""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///slotify_dev.db"


class ProductionConfig(BaseConfig):
    """Production — uses PostgreSQL on Render / Railway / AWS."""
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")

    # Render sets DATABASE_URL as postgres:// but SQLAlchemy needs postgresql://
    @classmethod
    def init_app(cls, app):
        uri = cls.SQLALCHEMY_DATABASE_URI
        if uri and uri.startswith("postgres://"):
            cls.SQLALCHEMY_DATABASE_URI = uri.replace("postgres://", "postgresql://", 1)


# Map string names to config classes — used in run.py
config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
