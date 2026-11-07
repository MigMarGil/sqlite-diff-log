import sqlite3
import json
from typing import List, Dict, Any, Optional

class SQLiteDiffLog:
    """Motor de auditoría basado en triggers nativos para SQLite."""
    """[EN] Audit engine based on native triggers for SQLite."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.row_factory = sqlite3.Row
        self._init_audit_table()

    def _quote_identifier(self, identifier: str) -> str:
        """Escapa identificadores (nombres de tablas, columnas y triggers) contra SQL Injection."""
        """[EN] Escape identifiers (table, column, and trigger names) to protect against SQL injection."""
        escaped = identifier.replace('"', '""')
        return f'"{escaped}"'

    def _quote_literal(self, value: str) -> str:
        """Escapa literales de texto para consultas de SQLite."""
        """[EN] Escape text literals for SQLite queries."""
        escaped = value.replace("'", "''")
        return f"'{escaped}'"

    def _init_audit_table(self) -> None:
        """Crea la tabla central de auditoría si no existe."""
        """[EN] Create the central audit table if it does not exist."""
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS _audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    table_name TEXT NOT NULL,
                    action TEXT NOT NULL CHECK (action IN ('INSERT', 'UPDATE', 'DELETE')),
                    row_id ANY,
                    old_data TEXT,
                    new_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def attach_to_table(self, table_name: str, pk_col: str = "id") -> None:
        """
        Instala triggers automáticos (INSERT, UPDATE, DELETE) en la tabla objetivo.
        Soporta claves primarias de una sola columna.
        """
        """
        [EN] Installs automatic triggers (INSERT, UPDATE, DELETE) on the target table.
        Supports single-column primary keys.
        """
        cursor = self.conn.cursor()

        # Validar existencia de la tabla en el esquema
        # [EN] Validate the existence of the table in the schema
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?", 
            (table_name,)
        )
        if not cursor.fetchone():
            raise ValueError(f"La tabla '{table_name}' no existe en la base de datos.")

        # Obtener y validar las columnas de la tabla
        # [EN] Obtain and validate the table columns
        cursor.execute(f"PRAGMA table_info({self._quote_identifier(table_name)})")
        columns = [row[1] for row in cursor.fetchall()]
        
        if pk_col not in columns:
            raise ValueError(f"La clave primaria '{pk_col}' no existe en la tabla '{table_name}'.")

        quoted_table = self._quote_identifier(table_name)
        quoted_pk = self._quote_identifier(pk_col)
        escaped_table_literal = self._quote_literal(table_name)

        quoted_trig_insert = self._quote_identifier(f"_audit_{table_name}_insert")
        quoted_trig_update = self._quote_identifier(f"_audit_{table_name}_update")
        quoted_trig_delete = self._quote_identifier(f"_audit_{table_name}_delete")

        json_old = ", ".join([f"'{c}', OLD.{self._quote_identifier(c)}" for c in columns])
        json_new = ", ".join([f"'{c}', NEW.{self._quote_identifier(c)}" for c in columns])

        trig_insert = f"""
        CREATE TRIGGER IF NOT EXISTS {quoted_trig_insert}
        AFTER INSERT ON {quoted_table}
        BEGIN
            INSERT INTO _audit_log (table_name, action, row_id, old_data, new_data)
            VALUES (
                {escaped_table_literal}, 'INSERT', NEW.{quoted_pk},
                NULL, json_object({json_new})
            );
        END;
        """

        trig_update = f"""
        CREATE TRIGGER IF NOT EXISTS {quoted_trig_update}
        AFTER UPDATE ON {quoted_table}
        BEGIN
            INSERT INTO _audit_log (table_name, action, row_id, old_data, new_data)
            VALUES (
                {escaped_table_literal}, 'UPDATE', OLD.{quoted_pk},
                json_object({json_old}), json_object({json_new})
            );
        END;
        """

        trig_delete = f"""
        CREATE TRIGGER IF NOT EXISTS {quoted_trig_delete}
        AFTER DELETE ON {quoted_table}
        BEGIN
            INSERT INTO _audit_log (table_name, action, row_id, old_data, new_data)
            VALUES (
                {escaped_table_literal}, 'DELETE', OLD.{quoted_pk},
                json_object({json_old}), NULL
            );
        END;
        """

        with self.conn:
            self.conn.execute(trig_insert)
            self.conn.execute(trig_update)
            self.conn.execute(trig_delete)

    def get_logs(self, table_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Recupera los registros de auditoría parseados como diccionarios de Python."""
        """[EN] Retrieve the parsed audit logs as Python dictionaries."""
        cursor = self.conn.cursor()
        if table_name:
            cursor.execute(
                "SELECT * FROM _audit_log WHERE table_name = ? ORDER BY id ASC", 
                (table_name,)
            )
        else:
            cursor.execute("SELECT * FROM _audit_log ORDER BY id ASC")
        
        results = []
        for row in cursor.fetchall():
            results.append({
                "id": row["id"],
                "table_name": row["table_name"],
                "action": row["action"],
                "row_id": row["row_id"],
                "old_data": json.loads(row["old_data"]) if row["old_data"] else None,
                "new_data": json.loads(row["new_data"]) if row["new_data"] else None,
                "created_at": row["created_at"]
            })
        return results
