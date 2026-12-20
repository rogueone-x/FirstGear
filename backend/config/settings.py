"""Django settings. Everything that varies or is secret comes from the environment."""

import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote, urlsplit

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Real environment variables win over the file.
load_dotenv(BASE_DIR.parent / ".env")


def required(name):
    value = os.environ.get(name)
    if not value:
        raise ImproperlyConfigured(f"Set {name}. See .env.example.")
    return value


SECRET_KEY = required("SECRET_KEY")
APP_URL = required("APP_URL").rstrip("/")
DEMO_MODE = os.environ.get("DEMO_MODE", "false").lower() in ("1", "true", "yes")

if SECRET_KEY == "replace-me-with-a-long-random-string" and not DEMO_MODE:
    raise ImproperlyConfigured("SECRET_KEY is still the public example. Anyone could forge logins.")

# Off everywhere, so errors keep the API's shape. Tracebacks go to the log.
DEBUG = False
# "api" is this server's name in Docker Compose, which the web app's proxy calls.
ALLOWED_HOSTS = ["api", "localhost", "127.0.0.1", urlsplit(APP_URL).hostname]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "rest_framework",
    "drf_spectacular",
    "accounts",
    "analytics",
    "automation",
    "courses",
    "crm",
    "documents",
    "finance",
    "fleet",
    "instructors",
    "learners",
    "learning",
    "licensing",
    "notifications",
    "scheduling",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
APPEND_SLASH = False

DATABASES = {"default": dj_database_url.parse(required("DATABASE_URL"))}
if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured("DATABASE_URL must point at PostgreSQL.")
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.Argon2PasswordHasher"]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_SCHEMA_CLASS": "common.schema.ApiSchema",
    # How many proxies in front of the API add to X-Forwarded-For. The rate limit trusts only those.
    "NUM_PROXIES": int(os.environ.get("TRUSTED_PROXIES", "1")),
    "EXCEPTION_HANDLER": "common.errors.exception_handler",
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "FirstGear",
    "VERSION": "1",
    "SCHEMA_PATH_PREFIX": "/api",
    "PATH_CONVERTER_OVERRIDES": {"int": str},  # Ids are strings everywhere in the JSON
    "ENUM_NAME_OVERRIDES": {
        "VehicleTypeEnum": "common.models.VehicleType",
        "LicenceKindEnum": ["learners", "full"],
        "LicenceReminderKindEnum": ["eligible", "expiry", "expired"],
        "LessonKindEnum": "scheduling.models.LessonKind",
        "StatusEnum": "scheduling.models.LessonStatus",
        "OverridableNeedEnum": ["LEARNER_AVAILABLE", "ONE_A_DAY", "WOMAN_INSTRUCTOR"],
        "NeedEnum": "scheduling.engine.Need",
    },
}

SIMPLE_JWT = {"ACCESS_TOKEN_LIFETIME": timedelta(hours=12)}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"  # Shown in this zone. Always stored in UTC.
USE_I18N = False
USE_TZ = True

MEDIA_ROOT = BASE_DIR / required("FILES_DIR")


def email_settings(url):
    if not url:
        return {"EMAIL_BACKEND": "django.core.mail.backends.console.EmailBackend"}
    parts = urlsplit(url)
    if parts.scheme not in ("smtp", "smtp+tls", "smtps") or not parts.hostname:
        raise ImproperlyConfigured("SMTP_URL must look like smtp+tls://user:password@host:587")
    return {
        "EMAIL_HOST": parts.hostname,
        "EMAIL_PORT": parts.port or {"smtp": 25, "smtp+tls": 587, "smtps": 465}[parts.scheme],
        "EMAIL_HOST_USER": unquote(parts.username or ""),
        "EMAIL_HOST_PASSWORD": unquote(parts.password or ""),
        "EMAIL_USE_TLS": parts.scheme == "smtp+tls",
        "EMAIL_USE_SSL": parts.scheme == "smtps",
        "EMAIL_TIMEOUT": 10,
    }


# Sets EMAIL_BACKEND, or EMAIL_HOST and the other EMAIL_ settings.
globals().update(email_settings(os.environ.get("SMTP_URL")))
DEFAULT_FROM_EMAIL = required("MAIL_FROM")

LICENCE_EXPIRY_WARNING_DAYS = 30

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"log": {"class": "logging.StreamHandler"}},
    "loggers": {"django": {"handlers": ["log"], "level": "INFO", "propagate": False}},
}
