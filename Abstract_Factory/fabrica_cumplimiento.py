"""
Patrón: ABSTRACT FACTORY (Creacional)

Uso real:
  - Cumplimiento regulatorio marítimo: la misma Naviera debe exportarse a formatos
    distintos según jurisdicción (Unión Europea / EMSA, Panamá open registry, etc.).
  - Cada jurisdicción exige un PAQUETE coherente de artefactos (informe + sello +
    metadatos). Abstract Factory garantiza que no mezcles sello EU con plantilla PA.

Familia de productos (interfaces simples):
  - InformeCumplimiento.generar(naviera)
  - CertificadoOperativo.emitir(naviera)

Quién llama:
  - Facade.exportar_cumplimiento(id, jurisdiccion) obtiene la fábrica correcta.

Crítica:
  - Si solo cambia UN producto, Factory Method basta. Abstract Factory paga cuando
    hay VARIOS productos relacionados que deben ser consistentes entre sí.
  - No genera PDFs reales: strings estructurados — suficiente para demostrar el patrón.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Type

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402


class InformeCumplimiento(ABC):
    @abstractmethod
    def generar(self, naviera: Naviera) -> str:
        """Producto A de la familia."""


class CertificadoOperativo(ABC):
    @abstractmethod
    def emitir(self, naviera: Naviera) -> str:
        """Producto B de la familia — debe ser coherente con el informe de la misma fábrica."""


class FabricaCumplimiento(ABC):
    """Abstract Factory: crea la familia completa sin nombrar clases concretas."""

    @abstractmethod
    def crear_informe(self) -> InformeCumplimiento:
        pass

    @abstractmethod
    def crear_certificado(self) -> CertificadoOperativo:
        pass

    def paquete_completo(self, naviera: Naviera) -> Dict[str, str]:
        """
        Orquestación típica en despachos de compliance: un solo punto pide ambos productos.
        Llamado por Facade.exportar_cumplimiento().
        """
        informe = self.crear_informe()
        certificado = self.crear_certificado()
        return {
            "informe": informe.generar(naviera),
            "certificado": certificado.emitir(naviera),
            "jurisdiccion": self.etiqueta_jurisdiccion(),
        }

    @abstractmethod
    def etiqueta_jurisdiccion(self) -> str:
        pass


# --- Familia Unión Europea (EMSA / ISM reporting simplificado) ---


class InformeEU(InformeCumplimiento):
    def generar(self, naviera: Naviera) -> str:
        estado = "ACTIVA" if naviera.activa else "INACTIVA"
        return (
            f"[EU-EMSA] Operador {naviera.nombre} | OMI {naviera.codigo_omi} | "
            f"Estado {estado} | País {naviera.pais_registro} | "
            f"Fundación {naviera.fecha_fundacion.isoformat()}"
        )


class CertificadoEU(CertificadoOperativo):
    def emitir(self, naviera: Naviera) -> str:
        return (
            f"[EU-CERT] Certificado de operador reconocido en espacio económico europeo. "
            f"ID interno {naviera.id_naviera} — vigente si activa={naviera.activa}."
        )


class FabricaCumplimientoEU(FabricaCumplimiento):
    def crear_informe(self) -> InformeCumplimiento:
        return InformeEU()

    def crear_certificado(self) -> CertificadoOperativo:
        return CertificadoEU()

    def etiqueta_jurisdiccion(self) -> str:
        return "EU"


# --- Familia Offshore / Open Registry (ej. Panamá, Liberia — formato distinto) ---


class InformeOffshore(InformeCumplimiento):
    def generar(self, naviera: Naviera) -> str:
        return (
            f"[OFFSHORE-REG] Vessel Operator Filing: {naviera.nombre.upper()} | "
            f"IMO Co. {naviera.codigo_omi} | Flag {naviera.pais_registro} | "
            f"Since {naviera.fecha_fundacion.year}"
        )


class CertificadoOffshore(CertificadoOperativo):
    def emitir(self, naviera: Naviera) -> str:
        web = naviera.sitio_web or "N/A"
        return (
            f"[OFFSHORE-CERT] Registry endorsement for operator {naviera.id_naviera}. "
            f"Corporate site on file: {web}"
        )


class FabricaCumplimientoOffshore(FabricaCumplimiento):
    def crear_informe(self) -> InformeCumplimiento:
        return InformeOffshore()

    def crear_certificado(self) -> CertificadoOperativo:
        return CertificadoOffshore()

    def etiqueta_jurisdiccion(self) -> str:
        return "OFFSHORE"


# Selector usado por Facade — evita if/elif dispersos en main.py
FABRICAS: Dict[str, Type[FabricaCumplimiento]] = {
    "EU": FabricaCumplimientoEU,
    "OFFSHORE": FabricaCumplimientoOffshore,
}


def obtener_fabrica(jurisdiccion: str) -> FabricaCumplimiento:
    clave = jurisdiccion.strip().upper()
    if clave not in FABRICAS:
        raise ValueError(
            f"Jurisdicción '{jurisdiccion}' no soportada. Use: {', '.join(FABRICAS)}"
        )
    return FABRICAS[clave]()
