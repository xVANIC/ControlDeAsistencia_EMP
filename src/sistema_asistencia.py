from sqlalchemy import create_engine, Column, Integer, DateTime, ForeignKey, String

# Se importa joinedload para la carga ansiosa (eager loading)
from sqlalchemy.orm import sessionmaker, declarative_base, relationship, joinedload
from datetime import datetime
from sqlalchemy.exc import IntegrityError

# Declaración de la Base de ORM
Base = declarative_base()

# ----------------------------------------------------
# Modelos de Datos (ORM - SQLAlchemy)
# ----------------------------------------------------


class Empleado(Base):
    """Tabla que representa a los empleados."""

    __tablename__ = "empleados"

    id = Column(Integer, primary_key=True)
    dni = Column(String(15), unique=True, nullable=False)
    nombre = Column(String(100), nullable=False)

    # Relación con la tabla de Asistencia
    asistencias = relationship("Asistencia", back_populates="empleado")

    def __repr__(self):
        return f"<Empleado(id={self.id}, dni='{self.dni}', nombre='{self.nombre}')>"


class Asistencia(Base):
    """Tabla que registra los movimientos de entrada y salida."""

    __tablename__ = "asistencia"

    id = Column(Integer, primary_key=True)
    empleado_id = Column(Integer, ForeignKey("empleados.id"))
    hora_entrada = Column(DateTime, nullable=False)
    hora_salida = Column(DateTime, nullable=True)

    # Relación con la tabla de Empleado
    empleado = relationship("Empleado", back_populates="asistencias")

    def __repr__(self):
        return (
            f"<Asistencia(id={self.id}, empleado_id={self.empleado_id}, "
            f"entrada={self.hora_entrada}, salida={self.hora_salida})>"
        )


# ----------------------------------------------------
# Clase Principal del Sistema de Asistencia
# ----------------------------------------------------


class SistemaAsistencia:
    """Clase principal para la lógica del control de asistencia."""

    def __init__(self, db_url="sqlite:///asistencia_prod.db"):
        self.engine = create_engine(db_url)
        self.Session = sessionmaker(bind=self.engine)

    def inicializar_db(self):
        """Crea las tablas en la base de datos."""
        Base.metadata.create_all(self.engine)

    def registrar_empleado(self, dni, nombre):
        """
        Registra un nuevo empleado si su DNI no existe.
        """
        session = self.Session()
        try:
            # Verifica si el DNI ya existe
            existe = session.query(Empleado).filter_by(dni=dni).first()
            if existe:
                # Esto permite que el menú sepa que el empleado ya existe y no debe pedir el nombre
                raise ValueError(f"El empleado con DNI {dni} ya existe.")

            nuevo_empleado = Empleado(dni=dni, nombre=nombre)
            session.add(nuevo_empleado)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def registrar_entrada(self, dni):
        """
        Registra la hora de entrada de un empleado, evitando entradas duplicadas (Kata TDD).
        """
        session = self.Session()
        try:
            empleado = session.query(Empleado).filter_by(dni=dni).first()
            if not empleado:
                # El menú ahora maneja esta excepción para registrarlo primero.
                raise ValueError(f"Empleado con DNI {dni} no encontrado.")

            # --- VALIDACIÓN DE KATA TDD: Evitar Doble Entrada ---
            registro_pendiente = (
                session.query(Asistencia)
                .filter(Asistencia.empleado_id == empleado.id)
                .filter(Asistencia.hora_salida.is_(None))
                .first()
            )

            if registro_pendiente:
                raise ValueError(f"El empleado {dni} ya tiene una entrada pendiente.")
            # ---------------------------------------------------

            nuevo_registro = Asistencia(
                empleado_id=empleado.id, hora_entrada=datetime.now()
            )
            session.add(nuevo_registro)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def registrar_salida(self, dni):
        """
        Busca el registro pendiente y actualiza la hora de salida (Kata TDD).
        """
        session = self.Session()
        try:
            empleado = session.query(Empleado).filter_by(dni=dni).first()
            if not empleado:
                raise ValueError(f"Empleado con DNI {dni} no encontrado.")

            # 1. Encontrar el registro pendiente (con hora_salida = NULL)
            registro_pendiente = (
                session.query(Asistencia)
                .filter(Asistencia.empleado_id == empleado.id)
                .filter(Asistencia.hora_salida.is_(None))
                .first()
            )

            # 2. VALIDACIÓN DE KATA TDD: Salida sin Entrada Pendiente
            if not registro_pendiente:
                raise ValueError(
                    "No existe una entrada pendiente para registrar la salida."
                )

            # 3. Actualizar la hora de salida
            registro_pendiente.hora_salida = datetime.now()
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def obtener_ultimo_registro(self, dni):
        """
        Método auxiliar para tests/uso, usa joinedload y expunge para evitar errores.
        """
        session = self.Session()
        registro = (
            session.query(Asistencia)
            .join(Empleado)
            .filter(Empleado.dni == dni)
            .options(joinedload(Asistencia.empleado))
            .order_by(Asistencia.hora_entrada.desc())
            .first()
        )

        if registro:
            # Desvincula el objeto de la sesión para usarlo después de session.close()
            session.expunge(registro)

        session.close()
        return registro
