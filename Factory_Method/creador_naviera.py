"""
Patrón: FACTORY METHOD (Creacional)

Uso real:
  - Sistemas de onboarding marítimo: el mismo "alta de operador" se alimenta desde
    formulario web (validación estricta), carga masiva CSV (validación relajada) o
    API de broker (mapeo distinto). Cada canal es una subclase que sabe CONSTRUIR
    la Naviera; el flujo de registro es común (plantilla).

Por qué no poner esto dentro de Naviera:
  - La entidad solo muta su estado; no conoce CSV, APIs ni formularios (DDD).

Quién llama:
  - Facade.registrar_manual() → CreadorNavieraFormulario
  - Facade.registrar_desde_broker() → CreadorNavieraBroker

Crítica:
  - Si solo hubiera un tipo de alta, sería sobre-ingeniería; Factory Method paga
    cuando las REGLAS DE CONSTRUCCIÓN divergen, no solo los datos.
"""

from __future__ import annotations

import re
import sys
from abc import ABC, abstractmethod
from datetime import date
from pathlib import Path
from typing import Optional

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402

# Validación compartida (único lugar): evita duplicar regex en Builder/Adapter.
_PATRON_OMI = re.compile(r"^IMO\d{7}$")


def normalizar_codigo_omi(codigo: str) -> str:
    """
    Formato real IMO Company Number: prefijo IMO + 7 dígitos (simplificado).
    Usado por todos los creadores antes de instanciar Naviera.
    """
    limpio = codigo.strip().upper().replace(" ", "")
    if not limpio.startswith("IMO"):
        limpio = f"IMO{limpio}"
    return limpio


def validar_codigo_omi(codigo: str) -> bool:
    return bool(_PATRON_OMI.match(normalizar_codigo_omi(codigo)))


class CreadorNaviera(ABC):
    """
    Plantilla (Template Method informal): define el algoritmo de alta;
    las subclases implementan _fabricar_naviera con reglas propias.
    """

    def crear(
        self,
        id_naviera: int,
        codigo_omi: str,
        nombre: str,
        pais_registro: str,
        fecha_fundacion: date,
        sitio_web: Optional[str] = None,
    ) -> Naviera:
        # Delegación polimórfica — aquí vive el "Factory Method".
        # La persistencia la hace Facade vía registro decorado (evita saltarse auditoría).
        return self._fabricar_naviera(
            id_naviera, codigo_omi, nombre, pais_registro, fecha_fundacion, sitio_web
        )

    @abstractmethod
    def _fabricar_naviera(
        self,
        id_naviera: int,
        codigo_omi: str,
        nombre: str,
        pais_registro: str,
        fecha_fundacion: date,
        sitio_web: Optional[str],
    ) -> Naviera:
        """Subclases deciden validaciones y valores por defecto."""


class CreadorNavieraFormulario(CreadorNaviera):
    """
    Caso real: alta manual en portal de autoridad portuaria.
    Validación estricta de IMO y nombre (no vacío, longitud mínima).
    """

    def _fabricar_naviera(
        self,
        id_naviera: int,
        codigo_omi: str,
        nombre: str,
        pais_registro: str,
        fecha_fundacion: date,
        sitio_web: Optional[str],
    ) -> Naviera:
        omi = normalizar_codigo_omi(codigo_omi)
        if not validar_codigo_omi(omi):
            raise ValueError(
                f"Código OMI inválido '{codigo_omi}'. Se espera formato IMO1234567."
            )
        nombre_limpio = nombre.strip()
        if len(nombre_limpio) < 3:
            raise ValueError("Razón social demasiado corta para registro oficial.")
        return Naviera(
            id_naviera=id_naviera,
            codigo_omi=omi,
            nombre=nombre_limpio,
            pais_registro=pais_registro.strip().upper(),
            fecha_fundacion=fecha_fundacion,
            sitio_web=sitio_web,
        )


class CreadorNavieraBroker(CreadorNaviera):
    """
    Caso real: feed de un broker (Clarksons, etc.) con nombres abreviados y países ISO2.
    Reglas más permisivas: rellena nombre si viene corto, no exige sitio_web.
    """

    def _fabricar_naviera(
        self,
        id_naviera: int,
        codigo_omi: str,
        nombre: str,
        pais_registro: str,
        fecha_fundacion: date,
        sitio_web: Optional[str],
    ) -> Naviera:
        omi = normalizar_codigo_omi(codigo_omi)
        if not validar_codigo_omi(omi):
            raise ValueError(f"Broker envió OMI inválido: {codigo_omi}")
        nombre_final = nombre.strip() or f"Operador-{omi}"
        return Naviera(
            id_naviera=id_naviera,
            codigo_omi=omi,
            nombre=nombre_final,
            pais_registro=pais_registro.strip().upper()[:2],
            fecha_fundacion=fecha_fundacion,
            sitio_web=sitio_web,
        )
