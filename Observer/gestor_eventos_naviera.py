"""
Patrón: OBSERVER (Comportamental)

Uso real:
  - Cuando una naviera cambia de estado (baja, reactivación, URL), múltiples sistemas
    reaccionan: auditoría, notificaciones a compliance, dashboards, webhooks a ERP.
  - Publicador no conoce a los suscriptores concretos (desacoplamiento).

Diseño respetando Naviera:
  - La entidad NO implementa Observer (evitamos acoplar dominio a infraestructura).
  - GestorNavieraConEventos envuelve mutaciones: llama métodos de Naviera y luego notifica.

Quién llama:
  - Facade.dar_de_baja / reactivar / actualizar_web → GestorNavieraConEventos.

Crítica:
  - En producción moderna muchos usan event bus (Kafka) o domain events + handlers.
  - Observer en memoria es válido para monolito y para esta demo CLI.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402

from Singleton.registro_navieras import RegistroNavieras  # noqa: E402


@dataclass(frozen=True)
class EventoNaviera:
    """
    Payload inmutable del evento — evita que observadores muten el mensaje.
    tipo: identificador de negocio (no confundir con clase Python Event).
    """

    tipo: str
    naviera: Naviera
    detalle: str = ""


class ObservadorNaviera(ABC):
    @abstractmethod
    def actualizar(self, evento: EventoNaviera) -> None:
        """Invocado por el sujeto tras cada cambio de estado relevante."""


class ObservadorAuditoriaCompliance(ObservadorNaviera):
    """
    Caso real: registro inmutable para autoridad marítima (quién cambió qué).
    """

    def actualizar(self, evento: EventoNaviera) -> None:
        n = evento.naviera
        print(
            f"[COMPLIANCE] Evento={evento.tipo} | id={n.id_naviera} | "
            f"OMI={n.codigo_omi} | activa={n.activa} | {evento.detalle}"
        )


class ObservadorNotificacionERP(ObservadorNaviera):
    """
    Caso real: webhook simulado hacia SAP/Oracle para sincronizar maestro de operadores.
    """

    def actualizar(self, evento: EventoNaviera) -> None:
        n = evento.naviera
        print(
            f"[ERP-SYNC] Propagando {evento.tipo} al módulo MM: "
            f"codigo_omi={n.codigo_omi}, nombre={n.nombre}"
        )


class GestorNavieraConEventos:
    """
    Sujeto (Subject) del patrón: mantiene lista de observadores y los notifica.

    ÚNICO lugar que debe invocar dar_de_baja/reactivar/actualizar_sitio_web en operaciones
    gestionadas por la aplicación (coherencia con Facade).
    """

    def __init__(self, observadores: List[ObservadorNaviera] | None = None) -> None:
        self._registro = RegistroNavieras()
        self._observadores: List[ObservadorNaviera] = observadores or [
            ObservadorAuditoriaCompliance(),
            ObservadorNotificacionERP(),
        ]

    def suscribir(self, observador: ObservadorNaviera) -> None:
        """Permite añadir listeners en runtime (p. ej. plugin de analytics)."""
        self._observadores.append(observador)

    def _notificar(self, evento: EventoNaviera) -> None:
        for observador in self._observadores:
            observador.actualizar(evento)

    def dar_de_baja(self, id_naviera: int) -> Naviera:
        """
        Flujo: obtener del Singleton → mutar entidad (regla en Naviera) → notificar.
        """
        naviera = self._registro.obtener(id_naviera)
        naviera.dar_de_baja()  # Lógica de dominio SOLO dentro de la entidad.
        self._notificar(
            EventoNaviera(tipo="BAJA_OPERATIVA", naviera=naviera, detalle="Soft delete")
        )
        return naviera

    def reactivar(self, id_naviera: int) -> Naviera:
        naviera = self._registro.obtener(id_naviera)
        naviera.reactivar()
        self._notificar(
            EventoNaviera(tipo="REACTIVACION", naviera=naviera, detalle="Operador activo")
        )
        return naviera

    def actualizar_sitio_web(self, id_naviera: int, nueva_url: str) -> Naviera:
        naviera = self._registro.obtener(id_naviera)
        naviera.actualizar_sitio_web(nueva_url)  # Validación URL iría en entidad en prod.
        self._notificar(
            EventoNaviera(
                tipo="ACTUALIZACION_WEB",
                naviera=naviera,
                detalle=f"Nueva URL: {nueva_url}",
            )
        )
        return naviera
