from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class Naviera:
    """
    Entidad del dominio que representa a una empresa naviera.

    Solo contiene la estructura de datos que le pertenece directamente y
    los comportamientos que mutan su propio estado.
    """

    # Identidad de la entidad (Obligatorio para que sea considerada una Entidad)
    id_naviera: int
    codigo_omi: str  # Código IMO (Organización Marítima Internacional), único por empresa

    # Atributos descriptivos
    nombre: str  # Razón social
    pais_registro: str  # Jurisdicción legal de la naviera
    fecha_fundacion: date  # Fecha en la que inició operaciones

    # Estado y atributos opcionales
    activa: bool = True  # Indica si la empresa sigue operando (útil para "soft deletes")
    sitio_web: Optional[str] = None  # URL oficial, declarado como opcional (puede ser nulo)

    def dar_de_baja(self) -> None:
        """
        Regla de negocio interna:
        Cambia el estado operativo de la naviera a inactiva.
        """
        self.activa = False

    def reactivar(self) -> None:
        """
        Regla de negocio interna:
        Devuelve el estado operativo a la naviera.
        """
        self.activa = True

    def actualizar_sitio_web(self, nueva_url: str) -> None:
        """
        Actualiza el atributo del sitio web.
        En una entidad más compleja, aquí iría la validación del formato URL.
        """
        self.sitio_web = nueva_url
