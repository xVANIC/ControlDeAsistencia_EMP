from src.sistema_asistencia import SistemaAsistencia, Empleado, Asistencia
from sqlalchemy.orm import joinedload  # Importar joinedload para la función de mostrar
import sys
import os

# ----------------------------------------------------
# Configuración del Entorno
# ----------------------------------------------------
# Definición de la URL de la base de datos de "producción"
DB_URL = "sqlite:///asistencia_prod.db"


def inicializar_sistema():
    """Inicializa el sistema y la base de datos."""
    sistema = SistemaAsistencia(db_url=DB_URL)
    sistema.inicializar_db()

    # OP. 1: Precargar un empleado inicial para probar
    try:
        sistema.registrar_empleado("12345678", "Juan Perez")
    except ValueError:
        pass  # Ignora si ya existe

    return sistema


# ----------------------------------------------------
# Lógica de la Consola
# ----------------------------------------------------


def manejar_registro_empleado(sistema, dni):
    """Verifica si el empleado existe, si no, lo registra."""
    session = sistema.Session()
    empleado = session.query(Empleado).filter_by(dni=dni).first()
    session.close()

    if not empleado:
        print(f"Empleado con DNI {dni} no registrado.")
        nombre = input("Ingrese nombre para registrar al empleado: ").strip()

        try:
            sistema.registrar_empleado(dni, nombre)
            print(f"✅ Empleado {nombre} registrado con éxito.")
        except ValueError as e:
            print(f"⚠️ Error al registrar empleado: {e}")
            return False

    return True


def mostrar_todos_registros(sistema):
    """Muestra todos los registros de asistencia con el DNI del empleado."""
    session = sistema.Session()

    registros = (
        session.query(Asistencia)
        .options(joinedload(Asistencia.empleado))
        .order_by(Asistencia.hora_entrada.desc())
        .all()
    )

    if not registros:
        print("\n[INFO] No hay registros de asistencia.")
        session.close()
        return

    print("\n--- REGISTROS DE ASISTENCIA ---")
    print(
        "{:<5} {:<10} {:<20} {:<25} {:<25}".format(
            "ID", "DNI", "NOMBRE", "ENTRADA", "SALIDA"
        )
    )
    print("-" * 85)

    for r in registros:
        dni = r.empleado.dni if r.empleado else "N/A"
        nombre = r.empleado.nombre if r.empleado else "Desconocido"
        salida = (
            r.hora_salida.strftime("%Y-%m-%d %H:%M:%S")
            if r.hora_salida
            else "PENDIENTE"
        )

        print(
            "{:<5} {:<10} {:<20} {:<25} {:<25}".format(
                r.id, dni, nombre, r.hora_entrada.strftime("%Y-%m-%d %H:%M:%S"), salida
            )
        )
    session.close()


def menu():
    sistema = inicializar_sistema()

    print("\n--- SISTEMA DE ASISTENCIA PROFESIONAL ---")
    print(f"Base de Datos: {DB_URL.replace('sqlite:///', '')}")

    while True:
        print("\n--- MENÚ PRINCIPAL ---")
        print("1. Registrar Entrada (Check-In)")
        print("2. Registrar Salida (Check-Out)")
        print("3. Mostrar Registros")
        print("4. Salir")

        opcion = input("Elija una opción: ").strip()
        dni = ""

        try:
            if opcion in ["1", "2"]:
                dni = input("Ingrese DNI del empleado: ").strip()

                # Manejar la creación del empleado si no existe
                if not manejar_registro_empleado(sistema, dni):
                    continue

            if opcion == "1":
                sistema.registrar_entrada(dni)
                print(f"\n✅ ENTRADA registrada para DNI {dni}.")

            elif opcion == "2":
                sistema.registrar_salida(dni)
                print(f"\n✅ SALIDA registrada para DNI {dni}.")

            elif opcion == "3":
                mostrar_todos_registros(sistema)

            elif opcion == "4":
                print("Saliendo del sistema...")
                sys.exit(0)

            else:
                print("\n❌ Opción inválida. Intente de nuevo.")

        except ValueError as e:
            print(f"\n⚠️ ERROR DE LÓGICA: {e}")
        except Exception as e:
            print(f"\n❌ ERROR INESPERADO: {type(e).__name__}: {e}")


if __name__ == "__main__":
    menu()
