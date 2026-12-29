"""Entrypoint WSGI. A primeira inicialização prepara o Postgres dedicado."""

import os

from django.core.management import call_command
from django.db import connection, transaction

from atelier.wsgi import application


def initialize():
    from django.contrib.auth.models import User

    # Serialize bootstraps across concurrent serverless workers.
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(85433189)")
        cursor.execute("SELECT to_regclass('public.atelier_event')")
        if cursor.fetchone()[0] is None:
            call_command("migrate", interactive=False, verbosity=0)
        if not User.objects.exists():
            password = os.environ["ATELIER_PASSWORD"]
            if len(password) < 14:
                raise ValueError(
                    "ATELIER_PASSWORD precisa de pelo menos 14 caracteres."
                )
            User.objects.create_user(username="atelier", password=password)


if os.environ.get("VERCEL") != "1" or os.getenv("VERCEL_ENV") != "production":
    raise RuntimeError("Esta função exige o ambiente Production da Vercel")
initialize()
app = application
