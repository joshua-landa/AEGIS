
import os

from psycopg2 import sql
from database import engine


def configure_reader():

    password = os.getenv("DB_READER_PASSWORD")

    if not password:
        raise RuntimeError(
            "DB_READER_PASSWORD is not configured"
        )

    with engine.begin() as connection:

        with connection.connection.cursor() as cursor:

            cursor.execute("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1
                        FROM pg_roles
                        WHERE rolname = 'aegis_reader'
                    ) THEN
                        CREATE ROLE aegis_reader;
                    END IF;
                END
                $$;
            """)

            cursor.execute(
                """
                ALTER ROLE aegis_reader
                WITH LOGIN
                NOSUPERUSER
                NOCREATEDB
                NOCREATEROLE
                NOREPLICATION
                NOBYPASSRLS
                PASSWORD %s;
                """,
                (password,)
            )

            cursor.execute(
                sql.SQL("""
                    GRANT CONNECT ON DATABASE {}
                    TO aegis_reader;
                """).format(
                    sql.Identifier(engine.url.database)
                )
            )

            cursor.execute("""
                GRANT USAGE ON SCHEMA public
                TO aegis_reader;
            """)

            cursor.execute("""
                REVOKE ALL PRIVILEGES
                ON ALL TABLES IN SCHEMA public
                FROM aegis_reader;
            """)

            cursor.execute("""
                GRANT SELECT ON public.incidents
                TO aegis_reader;
            """)

            cursor.execute("""
                ALTER ROLE aegis_reader
                SET default_transaction_read_only = on;
            """)

    print("Read-only AI database role configured.")


if __name__ == "__main__":

    configure_reader()
