import sqlite3
import unittest
from sqlite_diff_log import SQLiteDiffLog

class TestSQLiteDiffLog(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.audit = SQLiteDiffLog(self.conn)
        
        with self.conn:
            self.conn.execute("""
                CREATE TABLE products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    price REAL NOT NULL
                )
            """)
        self.audit.attach_to_table("products")

    def test_insert_trigger(self):
        with self.conn:
            self.conn.execute("INSERT INTO products (name, price) VALUES ('Teclado', 49.99)")
        
        logs = self.audit.get_logs("products")
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["action"], "INSERT")
        self.assertIsNone(logs[0]["old_data"])
        self.assertEqual(logs[0]["new_data"]["name"], "Teclado")

    def test_update_trigger(self):
        with self.conn:
            self.conn.execute("INSERT INTO products (name, price) VALUES ('Raton', 19.99)")
            self.conn.execute("UPDATE products SET price = 25.00 WHERE id = 1")

        logs = self.audit.get_logs("products")
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[1]["action"], "UPDATE")
        self.assertEqual(logs[1]["old_data"]["price"], 19.99)
        self.assertEqual(logs[1]["new_data"]["price"], 25.00)

    def test_delete_trigger(self):
        with self.conn:
            self.conn.execute("INSERT INTO products (name, price) VALUES ('Monitor', 199.99)")
            self.conn.execute("DELETE FROM products WHERE id = 1")

        logs = self.audit.get_logs("products")
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[1]["action"], "DELETE")
        self.assertEqual(logs[1]["old_data"]["name"], "Monitor")
        self.assertIsNone(logs[1]["new_data"])

    def test_missing_table_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.audit.attach_to_table("non_existent_table")

    def test_invalid_pk_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.audit.attach_to_table("products", pk_col="invalid_id")

    def test_escaped_table_name_with_single_quote(self):
        table_name = "user's_data"
        with self.conn:
            self.conn.execute(f'CREATE TABLE "{table_name}" (id INTEGER PRIMARY KEY, val TEXT)')
        
        self.audit.attach_to_table(table_name)
        with self.conn:
            self.conn.execute(f'INSERT INTO "{table_name}" (val) VALUES (\'test\')')
            
        logs = self.audit.get_logs(table_name)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["table_name"], table_name)
        self.assertEqual(logs[0]["new_data"]["val"], "test")

    def tearDown(self):
        self.conn.close()

if __name__ == "__main__":
    unittest.main()
