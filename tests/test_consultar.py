import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "consultar.py"


class ConsultaTicketsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "prueba de tickets.db"
        with closing(sqlite3.connect(self.db)) as conn:
            conn.execute(
                "CREATE TABLE tickets (id INTEGER PRIMARY KEY, sede TEXT, tipo TEXT, "
                "latencia_ms INTEGER, prioridad TEXT, estado TEXT)"
            )
            conn.commit()

    def correr_consulta(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--db", str(self.db), *args],
            capture_output=True, text=True, encoding="utf-8", check=False,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )

    def agregar_ejemplo(self):
        with closing(sqlite3.connect(self.db)) as conn:
            conn.executemany(
                "INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?)",
                [(1, "Norte", "Latencia", 135, "Media", "Abierto"),
                 (2, "Centro", "Latencia", 165, "Alta", "Cerrado")],
            )
            conn.commit()

    def test_consultar_no_cambia_el_estado_del_ticket_uno(self):
        self.agregar_ejemplo()
        anterior = self.db.read_bytes()
        salida = self.correr_consulta()
        self.assertEqual(salida.returncode, 0)
        self.assertIn("150.00 ms", salida.stdout)
        self.assertIn("Cantidad de tickets: 2", salida.stdout)
        self.assertEqual(self.db.read_bytes(), anterior)

    def test_filtra_estado_y_calcula_sobre_los_resultados(self):
        self.agregar_ejemplo()
        salida = self.correr_consulta("--estado", "Abierto")
        self.assertEqual(salida.returncode, 0)
        self.assertIn("Norte", salida.stdout)
        self.assertNotIn("Centro", salida.stdout)
        self.assertIn("135.00 ms", salida.stdout)
        self.assertIn("Cantidad de tickets: 1", salida.stdout)

    def test_tabla_vacia_muestra_resumen_sin_datos(self):
        salida = self.correr_consulta()
        self.assertEqual(salida.returncode, 0)
        self.assertIn("Latencia promedio: sin datos", salida.stdout)
        self.assertIn("Cantidad de tickets: 0", salida.stdout)

    def test_no_crea_archivo_si_la_base_no_existe(self):
        self.db = self.db.with_name("inexistente.db")
        salida = self.correr_consulta()
        self.assertEqual(salida.returncode, 1)
        self.assertIn("No se pudo consultar", salida.stderr)
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
