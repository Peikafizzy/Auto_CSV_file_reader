
import logging
import re

from src.services.outputs.output_model import AlarmOutputRecord


logger = logging.getLogger(__name__)

FIELD_ORDER = (
    "data",
    "ip",
    "machine_num",
    "product_num",
    "recipe",
    "alarm_on",
    "alarm_off",
)

IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _quote_identifier(identifier: str) -> str:
    """Validate and quote a MySQL table or column identifier."""
    if not IDENTIFIER_PATTERN.fullmatch(identifier):
        raise ValueError(
            f"Invalid MySQL identifier: {identifier!r}"
        )

    return f"`{identifier}`"


def _quote_table_name(table_name: str) -> str:
    """Allow either table_name or database_name.table_name."""
    parts = table_name.split(".")

    if not 1 <= len(parts) <= 2:
        raise ValueError("Invalid MySQL table name.")

    return ".".join(_quote_identifier(part) for part in parts)


def insert_records(
    connection,
    records: list[AlarmOutputRecord],
    table_name: str,
    column_names: dict[str, str],
) -> int:
    """
    Insert Plasma alarm records into an existing MySQL table.

    `column_names` maps internal field names to actual database columns.
    Example:
        {
            "data": "DATA",
            "ip": "IP",
            "machine_num": "Machine_Num",
            ...
        }

    The function does not create or modify database tables.
    The caller supplies the connection and owns its configuration.
    """
    if not records:
        return 0

    if set(column_names) != set(FIELD_ORDER):
        raise ValueError(
            "column_names must map all seven outputs fields."
        )

    for record in records:
        if not isinstance(record, AlarmOutputRecord):
            raise TypeError(
                "MySQL writer expects AlarmOutputRecord instances."
            )

    table_sql = _quote_table_name(table_name)

    columns_sql = [
        _quote_identifier(column_names[field])
        for field in FIELD_ORDER
    ]

    insert_columns = ", ".join(columns_sql)
    select_values = ", ".join(["%s"] * len(FIELD_ORDER))

    duplicate_conditions = " AND ".join(
        f"{column} <=> %s"
        for column in columns_sql
    )

    sql = f"""
        INSERT INTO {table_sql} ({insert_columns})
        SELECT {select_values}
        FROM DUAL
        WHERE NOT EXISTS (
            SELECT 1
            FROM {table_sql}
            WHERE {duplicate_conditions}
        )
    """

    inserted_count = 0
    cursor = connection.cursor()

    try:
        for record in records:
            values = record.to_mysql_tuple()

            cursor.execute(
                sql,
                values + values,
            )

            inserted_count += cursor.rowcount

        connection.commit()

        logger.info(
            "Inserted %s new Plasma alarm records into %s",
            inserted_count,
            table_name,
        )

        return inserted_count

    except Exception:
        connection.rollback()
        logger.exception(
            "Failed to insert Plasma alarm records into %s",
            table_name,
        )
        raise

    finally:
        cursor.close()
