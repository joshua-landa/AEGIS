
import pytest

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from database import reader_engine

import assistant_tools


# Verify AI tools use the restricted engine

def test_assistant_uses_reader_engine():

    assert assistant_tools.engine is reader_engine


# Verify database identity

def test_reader_identity():

    with reader_engine.connect() as connection:

        result = connection.execute(
            text("SELECT current_user")
        ).scalar()

    assert result == "aegis_reader"


# Verify read access

def test_reader_can_select():

    with reader_engine.connect() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM incidents")
        ).scalar()

    assert count >= 0


# Verify read-only transactions

def test_read_only_transaction():

    with reader_engine.connect() as connection:

        result = connection.execute(
            text("SHOW transaction_read_only")
        ).scalar()

    assert result == "on"


# Verify restricted role attributes

@pytest.mark.parametrize(
    "attribute",
    [
        "rolsuper",
        "rolcreatedb",
        "rolcreaterole",
        "rolreplication",
        "rolbypassrls"
    ]
)
def test_restricted_role(attribute):

    with reader_engine.connect() as connection:

        result = connection.execute(
            text(f"""
                SELECT {attribute}
                FROM pg_roles
                WHERE rolname = current_user
            """)
        ).scalar()

    assert result is False


# Verify actual table permissions

@pytest.mark.parametrize(
    "privilege",
    [
        "INSERT",
        "UPDATE",
        "DELETE",
        "TRUNCATE",
        "REFERENCES",
        "TRIGGER"
    ]
)
def test_denied_table_privileges(privilege):

    with reader_engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT has_table_privilege(
                    current_user,
                    'public.incidents',
                    :privilege
                )
            """),
            {"privilege": privilege}
        ).scalar()

    assert result is False


# Verify SELECT privilege

def test_select_privilege():

    with reader_engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT has_table_privilege(
                    current_user,
                    'public.incidents',
                    'SELECT'
                )
            """)
        ).scalar()

    assert result is True


# Verify PostgreSQL rejects write statements

@pytest.mark.parametrize(
    "statement",
    [
        """
        INSERT INTO public.incidents (
            incident_key,
            type,
            title,
            source
        )
        SELECT 'SECURITY:TEST', 'Earthquake',
               'Permission Test', 'Test'
        WHERE FALSE
        """,
        """
        UPDATE public.incidents
        SET title = 'Permission Test'
        WHERE FALSE
        """,
        """
        DELETE FROM public.incidents
        WHERE FALSE
        """
    ]
)
def test_write_operations_blocked(statement):

    with reader_engine.connect() as connection:

        transaction = connection.begin()

        try:

            # Disable the default read-only setting
            # to verify actual table permissions.
            connection.execute(
                text("SET TRANSACTION READ WRITE")
            )

            with pytest.raises(DBAPIError) as error:

                connection.execute(
                    text(statement)
                )

            assert error.value.orig.pgcode == "42501"

        finally:

            transaction.rollback()
