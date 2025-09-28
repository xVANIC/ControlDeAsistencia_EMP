import unittest
import os
from datetime import datetime

# Importamos las clases ORM y el sistema
from src.sistema_asistencia import SistemaAsistencia, Empleado, Asistencia


class TestSistemaAsistencia(unittest.TestCase):

    DB_TEST_PATH = "test_asistencia.db"

    def setUp(self):
        """Prepara la BD temporal para cada test."""
        # Usamos una BD SQLite en memoria para máxima velocidad y aislamiento,
        # pero para demostrar la eliminación de archivos, usaremos un archivo temporal.
        self.sistema = SistemaAsistencia(db_url=f"sqlite:///{self.DB_TEST_PATH}")
        self.sistema.inicializar_db()

        # Pre-cargamos datos para algunos tests
        self._cargar_empleado_prueba()

    def tearDown(self):
        """Limpia el entorno: elimina el archivo de la BD de prueba."""
        self.sistema.engine.dispose()
        if os.path.exists(self.DB_TEST_PATH):
            os.remove(self.DB_TEST_PATH)

    def _cargar_empleado_prueba(self):
        """Inserta un empleado de prueba directamente para las pruebas."""
        session = self.sistema.Session()
        if not session.query(Empleado).filter_by(dni="12345678").first():
            empleado = Empleado(dni="12345678", nombre="Ana Garcia")
            session.add(empleado)
            session.commit()
        session.close()

    # ----------------------------------------------------
    # 🔴 TDD: Prueba 1 - Registrar Entrada (Fase RED)
    # ----------------------------------------------------
    def test_registrar_entrada_exitosa(self):
        """
        Verifica que se pueda registrar una entrada y que 'hora_salida' sea NULL.
        """
        dni_prueba = "12345678"

        # AQUÍ PROVOCAREMOS EL FALLO (AttributeError o AttributeError)
        self.sistema.registrar_entrada(dni_prueba)

        registro = self.sistema.obtener_ultimo_registro(dni_prueba)

        self.assertIsNotNone(registro, "Debe existir un registro de asistencia.")
        self.assertIsInstance(registro.hora_entrada, datetime)
        self.assertIsNone(
            registro.hora_salida, "La hora de salida debe ser nula en la entrada."
        )
        self.assertEqual(registro.empleado.dni, dni_prueba)

    # ----------------------------------------------------
    # 🔴 TDD/Kata: Prueba 2 - Evitar Doble Entrada (Fase RED)
    # ----------------------------------------------------
    def test_doble_entrada_rechazada(self):
        """
        Verifica que se rechace una nueva entrada si ya existe un registro pendiente (hora_salida IS NULL).
        """
        dni_prueba = "12345678"

        self.sistema.registrar_entrada(dni_prueba)

        # AQUÍ PROVOCAREMOS EL FALLO si la implementación aún no tiene la validación
        with self.assertRaisesRegex(ValueError, "ya tiene una entrada pendiente"):
            self.sistema.registrar_entrada(dni_prueba)

        # 3. Verificar que solo haya un registro en total (encabezado + 1)
        session = self.sistema.Session()
        registros_totales = session.query(Asistencia).count()
        session.close()
        self.assertEqual(registros_totales, 1, "Solo debe haber un registro en la BD.")

    # ----------------------------------------------------
    # 🔴 TDD/Kata: Prueba 3 - Registrar Salida Exitosa (Fase RED)
    # ----------------------------------------------------
    def test_registrar_salida_exitosa(self):
        """
        Verifica que la salida se registre en el último registro pendiente.
        """
        dni_prueba = "12345678"

        # Precondición: Registrar una entrada
        self.sistema.registrar_entrada(dni_prueba)

        # ESTO FALLARÁ (AttributeError)
        self.sistema.registrar_salida(dni_prueba)

        registro_final = self.sistema.obtener_ultimo_registro(dni_prueba)

        self.assertIsNotNone(
            registro_final.hora_salida, "La hora de salida debe estar registrada."
        )
        self.assertTrue(
            registro_final.hora_salida > registro_final.hora_entrada,
            "La hora de salida debe ser posterior a la de entrada.",
        )

    # ----------------------------------------------------
    # 🔴 TDD/Kata: Prueba 4 - Salida sin Entrada Pendiente (Fase RED)
    # ----------------------------------------------------
    def test_registrar_salida_sin_entrada_pendiente(self):
        """
        Verifica que falle si se intenta registrar una salida sin una entrada abierta.
        """
        dni_prueba = "12345678"
        # El empleado no tiene registros abiertos (sólo la entrada de setUp si se ejecutó).

        # 1. Ejecutar la acción y esperar la excepción (FALLARÁ hasta la implementación)
        with self.assertRaisesRegex(ValueError, "No existe una entrada pendiente"):
            self.sistema.registrar_salida(dni_prueba)
