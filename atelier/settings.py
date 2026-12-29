import os
import secrets
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("ATELIER_DATA", BASE / ".private"))
SERVERLESS = os.environ.get("VERCEL") == "1"
if SERVERLESS:
    SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
    if len(SECRET_KEY) < 50:
        raise ValueError(
            "DJANGO_SECRET_KEY precisa de 50 ou mais caracteres aleatórios."
        )
    WHITENOISE_USE_FINDERS = True
else:
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = DATA / "key"
    if not key.exists():
        with key.open("x") as f:
            f.write(secrets.token_urlsafe(64))
    SECRET_KEY = key.read_text()
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "atelier",
]
DATABASES: dict[str, Any] = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA / "atelier.sqlite3",
    }
}
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "atelier.views.private",
]
STATIC_URL = "/static/"
STATIC_ROOT = BASE / "assets"
STATICFILES_DIRS = [BASE / "static"]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.contrib.auth.context_processors.auth",
                "django.template.context_processors.request",
            ]
        },
    }
]
ROOT_URLCONF = "atelier.urls"
LOGIN_URL = "/entrar/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = LOGIN_URL
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SESSION_COOKIE_AGE = 43200
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + v}
    for v in [
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    ]
]
DATABASES["default"]["OPTIONS"] = {"transaction_mode": "IMMEDIATE"}

# Em hospedagem, a conta é provisionada no console, antes de servir requisições.
if SERVERLESS:
    import dj_database_url

    url = os.environ["DATABASE_URL"]
    if not url.startswith(("postgres://", "postgresql://")):
        raise ValueError("DATABASE_URL deve apontar para PostgreSQL")
    database = dj_database_url.parse(url, conn_max_age=0, ssl_require=True)
    database["DISABLE_SERVER_SIDE_CURSORS"] = True
    database["OPTIONS"]["prepare_threshold"] = None
    DATABASES = {"default": database}

HOSTED = SERVERLESS or "ATELIER_HOST" in os.environ
if HOSTED:
    import re

    from django.core.exceptions import ImproperlyConfigured

    host = (
        os.getenv("ATELIER_HOST")
        or os.getenv("VERCEL_PROJECT_PRODUCTION_URL")
        or os.getenv("VERCEL_URL")
        or ""
    ).lower()
    if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host):
        raise ImproperlyConfigured("Informe um domínio sem protocolo ou caminho")
    ALLOWED_HOSTS = [host]
    CSRF_TRUSTED_ORIGINS = ["https://" + host]
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600
    SECURE_REFERRER_POLICY = "same-origin"
