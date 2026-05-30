"""
Patrón: STRATEGY (Comportamental)

Uso real en el sector marítimo:
  - Antes de autorizar escala, fletamento o línea de crédito, las autoridades y
    bancos aplican DISTINTOS modelos de scoring sobre la MISMA naviera:
      * Puerto UE (EMSA): criterios estrictos (activa, antigüedad, transparencia web).
      * Corredor estándar: balance riesgo/oportunidad.
      * Registro offshore: umbrales permisivos (competencia entre flags).
  - El algoritmo es intercambiable en runtime sin cambiar la entidad Naviera ni el
    código cliente (Facade/CLI) — solo se inyecta otra EstrategiaEvaluacionRiesgo.

Diferencia con otros patrones del proyecto:
  - Factory Method / Builder / Adapter → CREAN o ADAPTAN Naviera.
  - Abstract Factory → crea familias de documentos de cumplimiento (informe+cert).
  - Strategy → calcula un RESULTADO (score + dictamen) con algoritmos alternativos
    sobre una Naviera ya existente.

Quién llama:
  - Facade.evaluar_riesgo(id, politica) → ContextoEvaluacionRiesgo.ejecutar(naviera).

Crítica:
  - Si solo hubiera un score fijo, bastaría una función; Strategy paga cuando las
    reglas de negocio cambian según canal/región y deben intercambiarse en caliente.
  - No confundir con State: State cambia comportamiento de la propia entidad según
    su estado interno; Strategy externaliza algoritmos al contexto.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Dict, Type

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402


@dataclass(frozen=True)
class ResultadoEvaluacionRiesgo:
    """
    Salida común de todas las estrategias — el cliente no depende del algoritmo interno.
    """

    puntuacion: int  # 0-100 (100 = menor riesgo percibido)
    nivel: str  # BAJO | MEDIO | ALTO | CRITICO
    dictamen: str
    politica: str


class EstrategiaEvaluacionRiesgo(ABC):
    """Strategy: interfaz del algoritmo intercambiable."""

    @abstractmethod
    def evaluar(self, naviera: Naviera) -> ResultadoEvaluacionRiesgo:
        pass

    @abstractmethod
    def nombre_politica(self) -> str:
        pass


class EstrategiaRiesgoConservadora(EstrategiaEvaluacionRiesgo):
    """
    Caso real: autoridad portuaria europea / banco emisor de LC.
    Penaliza fuerte inactividad, operadores jóvenes y falta de web corporativa.
    """

    def nombre_politica(self) -> str:
        return "CONSERVADORA"

    def evaluar(self, naviera: Naviera) -> ResultadoEvaluacionRiesgo:
        score = 100
        motivos: list[str] = []

        if not naviera.activa:
            score -= 50
            motivos.append("operador inactivo (soft delete)")
        if naviera.sitio_web is None:
            score -= 20
            motivos.append("sin sitio web verificable")
        antiguedad = date.today().year - naviera.fecha_fundacion.year
        if antiguedad < 10:
            score -= 15
            motivos.append(f"antigüedad operativa baja ({antiguedad} años)")

        score = max(0, score)
        nivel = _clasificar_nivel(score)
        detalle = "; ".join(motivos) if motivos else "perfil dentro de parámetros EU"
        return ResultadoEvaluacionRiesgo(
            puntuacion=score,
            nivel=nivel,
            dictamen=f"[EU-STRICT] {detalle}",
            politica=self.nombre_politica(),
        )


class EstrategiaRiesgoEstandar(EstrategiaEvaluacionRiesgo):
    """
    Caso real: due diligence de afretador o asegurador P&I intermedio.
    """

    def nombre_politica(self) -> str:
        return "ESTANDAR"

    def evaluar(self, naviera: Naviera) -> ResultadoEvaluacionRiesgo:
        score = 80 if naviera.activa else 40
        if naviera.sitio_web:
            score += 10
        score = min(100, score)
        nivel = _clasificar_nivel(score)
        return ResultadoEvaluacionRiesgo(
            puntuacion=score,
            nivel=nivel,
            dictamen=f"[STANDARD] Operador {naviera.nombre} evaluado con criterio de mercado.",
            politica=self.nombre_politica(),
        )


class EstrategiaRiesgoOffshore(EstrategiaEvaluacionRiesgo):
    """
    Caso real: registro abierto (PA, LR) — prioriza captar operador, mínima fricción.
    Solo rechaza perfil crítico si está inactivo.
    """

    def nombre_politica(self) -> str:
        return "OFFSHORE"

    def evaluar(self, naviera: Naviera) -> ResultadoEvaluacionRiesgo:
        if not naviera.activa:
            return ResultadoEvaluacionRiesgo(
                puntuacion=10,
                nivel="CRITICO",
                dictamen="[OFFSHORE] Inactivo — requiere reactivación antes de endoso.",
                politica=self.nombre_politica(),
            )
        return ResultadoEvaluacionRiesgo(
            puntuacion=95,
            nivel="BAJO",
            dictamen=(
                f"[OFFSHORE] Flag {naviera.pais_registro} — expediente rápido para {naviera.codigo_omi}."
            ),
            politica=self.nombre_politica(),
        )


def _clasificar_nivel(score: int) -> str:
    if score >= 80:
        return "BAJO"
    if score >= 60:
        return "MEDIO"
    if score >= 40:
        return "ALTO"
    return "CRITICO"


# Mapa usado por Facade/CLI — intercambio de estrategia sin if/elif en el cliente.
ESTRATEGIAS: Dict[str, Type[EstrategiaEvaluacionRiesgo]] = {
    "CONSERVADORA": EstrategiaRiesgoConservadora,
    "ESTANDAR": EstrategiaRiesgoEstandar,
    "OFFSHORE": EstrategiaRiesgoOffshore,
}


def obtener_estrategia(politica: str) -> EstrategiaEvaluacionRiesgo:
    clave = politica.strip().upper()
    if clave not in ESTRATEGIAS:
        raise ValueError(
            f"Política '{politica}' no soportada. Use: {', '.join(ESTRATEGIAS)}"
        )
    return ESTRATEGIAS[clave]()


class ContextoEvaluacionRiesgo:
    """
    Context del patrón Strategy: mantiene referencia a la estrategia actual y delega.

    Facade puede llamar contexto.establecer_estrategia(...) o pasar estrategia en cada
    evaluación (como hacemos aquí — stateless por llamada).
    """

    def __init__(self, estrategia: EstrategiaEvaluacionRiesgo) -> None:
        self._estrategia = estrategia

    def establecer_estrategia(self, estrategia: EstrategiaEvaluacionRiesgo) -> None:
        """Permite cambiar algoritmo en runtime (p. ej. usuario cambia política en CLI)."""
        self._estrategia = estrategia

    def ejecutar(self, naviera: Naviera) -> ResultadoEvaluacionRiesgo:
        """
        Punto único de delegación — NO contiene lógica de scoring (eso es Strategy).
        Llamado por Facade.evaluar_riesgo().
        """
        return self._estrategia.evaluar(naviera)
