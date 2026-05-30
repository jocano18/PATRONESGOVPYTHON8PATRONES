"""
Patrón: BUILDER (Creacional)

Uso real:
  - Formularios de registro marítimo multipaso (identidad → jurisdicción → operación).
  - APIs que reciben JSON parcial en varias llamadas antes de confirmar el alta.
  - Evita constructores con 15 parámetros opcionales y Naviera incompleta en tránsito.

Por qué encaja con Naviera:
  - Muchos campos obligatorios (id, OMI, nombre, país, fecha); el Builder acumula
    paso a paso y solo al final llama a Naviera(...) cuando el objeto es válido.

Quién llama:
  - Facade.registrar_por_pasos() o CLI que simula wizard.
  - NO reemplaza Factory Method: Builder = ensamblaje gradual; Factory = familia
    de algoritmos de creación según canal.

Crítica:
  - Para 5 campos simples, un dataclass con defaults bastaría. Builder se justifica
    cuando hay validación entre pasos o combinaciones opcionales costosas.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Optional

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402

from Factory_Method.creador_naviera import (  # noqa: E402
    normalizar_codigo_omi,
    validar_codigo_omi,
)
class NavieraBuilder:
    """
    Construcción fluida (fluent): cada método devuelve self para encadenar.

    Estado interno separado de Naviera hasta build() — la entidad nunca está "a medias".
    """

    def __init__(self) -> None:
        self._reset()

    def _reset(self) -> None:
        """Llamado tras build() para reutilizar el mismo builder en otro alta."""
        self._id_naviera: Optional[int] = None
        self._codigo_omi: Optional[str] = None
        self._nombre: Optional[str] = None
        self._pais_registro: Optional[str] = None
        self._fecha_fundacion: Optional[date] = None
        self._sitio_web: Optional[str] = None
        self._activa: bool = True

    def con_identidad(self, id_naviera: int, codigo_omi: str) -> "NavieraBuilder":
        """Paso 1 típico en portales: IMO + ID interno."""
        self._id_naviera = id_naviera
        self._codigo_omi = normalizar_codigo_omi(codigo_omi)
        return self

    def con_razon_social(self, nombre: str) -> "NavieraBuilder":
        """Paso 2: datos legales."""
        self._nombre = nombre.strip()
        return self

    def con_jurisdiccion(self, pais_registro: str) -> "NavieraBuilder":
        """Paso 3: flag / país de registro."""
        self._pais_registro = pais_registro.strip().upper()
        return self

    def con_inicio_operaciones(self, fecha_fundacion: date) -> "NavieraBuilder":
        """Paso 4: antigüedad operativa (due diligence)."""
        self._fecha_fundacion = fecha_fundacion
        return self

    def con_presencia_web(self, url: str) -> "NavieraBuilder":
        """Paso opcional: marketing / compliance web."""
        self._sitio_web = url.strip()
        return self

    def build(self) -> Naviera:
        """
        Materializa Naviera y la deja lista para el dominio.
        No registra en Singleton — eso lo hace Facade para un solo punto de persistencia.
        """
        faltantes = [
            nombre
            for nombre, valor in [
                ("id_naviera", self._id_naviera),
                ("codigo_omi", self._codigo_omi),
                ("nombre", self._nombre),
                ("pais_registro", self._pais_registro),
                ("fecha_fundacion", self._fecha_fundacion),
            ]
            if valor is None
        ]
        if faltantes:
            raise ValueError(f"Builder incompleto. Faltan: {', '.join(faltantes)}")

        assert self._codigo_omi is not None
        if not validar_codigo_omi(self._codigo_omi):
            raise ValueError(f"OMI inválido en builder: {self._codigo_omi}")

        naviera = Naviera(
            id_naviera=self._id_naviera,  # type: ignore[arg-type]
            codigo_omi=self._codigo_omi,
            nombre=self._nombre,  # type: ignore[arg-type]
            pais_registro=self._pais_registro,  # type: ignore[arg-type]
            fecha_fundacion=self._fecha_fundacion,  # type: ignore[arg-type]
            activa=self._activa,
            sitio_web=self._sitio_web,
        )
        self._reset()
        return naviera
