import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-secret-key-change-in-production")
DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() == "true"
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "unfold",
    "unfold.contrib.filters",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "events",
    "api",
    "dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"

import socket

_db_host = os.environ.get("POSTGRES_HOST", "localhost")
_postgres_available = False
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    sock.connect((_db_host, int(os.environ.get("POSTGRES_PORT", "5432"))))
    sock.close()
    _postgres_available = True
except (socket.timeout, ConnectionRefusedError, OSError):
    _postgres_available = False

if _postgres_available:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "traceability"),
            "USER": os.environ.get("POSTGRES_USER", "tcc"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "tcc_pass"),
            "HOST": _db_host,
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True
LOCALE_PATHS = [BASE_DIR / "locale"]

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

UNFOLD = {
    "SITE_TITLE": "Rastreabilidade TCC",
    "SITE_HEADER": "Rastreabilidade TCC",
    "SITE_URL": "/",
    "SITE_ICON": lambda request: None,
    "COLORS": {
        "primary": {
            "50": "240 249 255",
            "100": "224 242 254",
            "200": "186 230 253",
            "300": "125 211 252",
            "400": "56 189 248",
            "500": "14 165 233",
            "600": "2 132 199",
            "700": "3 105 161",
            "800": "7 89 133",
            "900": "12 74 110",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": True,
        "navigation": [
            {
                "title": "Navegação",
                "items": [
                    {"title": "Dashboard", "icon": "dashboard", "link": "/"},
                    {"title": "Eventos", "icon": "event", "link": "/admin/events/event/"},
                    {"title": "Métricas", "icon": "bar_chart", "link": "/admin/events/processingmetrics/"},
                    {"title": "Tags RFID", "icon": "tag", "link": "/admin/events/rfidtag/"},
                    {"title": "Ativos", "icon": "inventory_2", "link": "/admin/events/asset/"},
                    {"title": "Locais", "icon": "location_on", "link": "/admin/events/location/"},
                ],
            },
        ],
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} | {levelname:8} | {name:35} | {message}",
            "style": "{",
        },
        "json": {
            "format": '{{"timestamp":"{asctime}","level":"{levelname}","logger":"{name}","message":"{message}"}}',
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": BASE_DIR / "logs" / "traceability.log",
            "maxBytes": 10 * 1024 * 1024,
            "backupCount": 5,
            "formatter": "verbose",
        },
        "json_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": BASE_DIR / "logs" / "traceability.json.log",
            "maxBytes": 10 * 1024 * 1024,
            "backupCount": 5,
            "formatter": "json",
        },
    },
    "root": {
        "handlers": ["console", "file"],
        "level": "INFO",
    },
    "loggers": {
        "events.services": {"level": "DEBUG", "handlers": ["console", "file", "json_file"], "propagate": False},
        "events.models": {"level": "DEBUG", "handlers": ["console", "file", "json_file"], "propagate": False},
        "api.endpoints": {"level": "DEBUG", "handlers": ["console", "file", "json_file"], "propagate": False},
        "events.management.commands.run_mqtt_consumer": {
            "level": "DEBUG", "handlers": ["console", "file", "json_file"], "propagate": False,
        },
        "events.management.commands.run_simulator": {
            "level": "INFO", "handlers": ["console", "file"], "propagate": False,
        },
        "dashboard.views": {"level": "INFO", "handlers": ["console", "file"], "propagate": False},
    },
}
