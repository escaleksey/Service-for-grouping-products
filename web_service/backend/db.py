from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor

from .config import settings


@contextmanager
def get_cursor():
    connection = psycopg2.connect(settings.dsn, cursor_factory=RealDictCursor)
    try:
        with connection.cursor() as cursor:
            yield cursor
    finally:
        connection.close()
