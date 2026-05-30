"""
Patrón: DECORATOR (Estructural)

Uso real:
  - Capas transversales sobre servicios de registro: auditoría SOX, métricas,
    caché de lectura, control de acceso — sin modificar RegistroNavieras ni Naviera.
  - En microservicios esto suele ser middleware; en dominio monolítico, Decorator.

Modelo aquí:
  - RegistroNavierasEnvuelto define la misma interfaz mínima (registrar/obtener/listar).
  - Decoradores concretos envuelven otro RegistroNavierasEnvuelto o el Singleton base.

Quién llama:
  - Facade construye la cadena: Logging(Auditoria(RegistroNavieras())).

Crítica:
  - Python tiene @functools.wraps y decoradores de función; el patrón GOF con clases
    escala mejor cuando necesitas COMBINAR varios comportamientos dinámicamente.
  - No confundir con herencia: Decorator compone, no extiende por is-a.
  - La lógica de negocio (dar_de_baja) NO va aquí — solo cross-cutting concerns.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402

from Singleton.registro_navieras import RegistroNavieras  # noqa: E402


class RegistroNavierasEnvuelto(ABC):
    """
    Component (interfaz común). Tanto el Singleton como los decoradores la implementan.
    """

    @abstractmethod
    def registrar(self, naviera: Naviera) -> None:
        pass

    @abstractmethod
    def obtener(self, id_naviera: int) -> Naviera:
        pass

    @abstractmethod
    def listar(self) -> List[Naviera]:
        pass

    @abstractmethod
    def existe(self, id_naviera: int) -> bool:
        pass


class RegistroNavierasComponente(RegistroNavierasEnvuelto):
    """
    Adaptador del Singleton real al rol de 'componente' del Decorator.
    Facade usa este wrapper como núcleo de la cadena.
    """

    def __init__(self) -> None:
        self._registro = RegistroNavieras()

    def registrar(self, naviera: Naviera) -> None:
        self._registro.registrar(naviera)

    def obtener(self, id_naviera: int) -> Naviera:
        return self._registro.obtener(id_naviera)

    def listar(self) -> List[Naviera]:
        return self._registro.listar()

    def existe(self, id_naviera: int) -> bool:
        return self._registro.existe(id_naviera)


class RegistroNavierasDecorator(RegistroNavierasEnvuelto):
    """Decorator base: delega en _envuelto (puede ser componente u otro decorator)."""

    def __init__(self, envuelto: RegistroNavierasEnvuelto) -> None:
        self._envuelto = envuelto

    def registrar(self, naviera: Naviera) -> None:
        self._envuelto.registrar(naviera)

    def obtener(self, id_naviera: int) -> Naviera:
        return self._envuelto.obtener(id_naviera)

    def listar(self) -> List[Naviera]:
        return self._envuelto.listar()

    def existe(self, id_naviera: int) -> bool:
        return self._envuelto.existe(id_naviera)


class RegistroLoggingDecorator(RegistroNavierasDecorator):
    """
    Caso real: trazabilidad en consola/archivo para operadores de terminal.
    Se ejecuta ANTES y DESPUÉS de la operación delegada.
    """

    def registrar(self, naviera: Naviera) -> None:
        print(f"[LOG] Alta solicitada: id={naviera.id_naviera} omi={naviera.codigo_omi}")
        super().registrar(naviera)
        print(f"[LOG] Alta confirmada: {naviera.nombre}")

    def obtener(self, id_naviera: int) -> Naviera:
        print(f"[LOG] Lectura id={id_naviera}")
        naviera = super().obtener(id_naviera)
        print(f"[LOG] Lectura OK: {naviera.nombre}")
        return naviera


class RegistroAuditoriaDecorator(RegistroNavierasDecorator):
    """
    Caso real: sello de auditoría (quién/cuándo) — aquí simplificado a timestamp ISO.
    En producción escribiría a tabla audit_log inmutable.
    """

    def registrar(self, naviera: Naviera) -> None:
        from datetime import datetime, timezone

        sello = datetime.now(timezone.utc).isoformat()
        print(f"[AUDIT] {sello} REGISTRO id={naviera.id_naviera} por canal=APLICACION")
        super().registrar(naviera)


def construir_registro_instrumentado() -> RegistroNavierasEnvuelto:
    """
    Ensambla la pila de decoradores. Llamado UNA vez desde Facade.__init__.
    Orden: Logging exterior → Auditoria → Componente(Singleton).
    """
    nucleo = RegistroNavierasComponente()
    con_auditoria = RegistroAuditoriaDecorator(nucleo)
    return RegistroLoggingDecorator(con_auditoria)
