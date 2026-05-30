"""
Patrón: ADAPTER (Estructural)

Uso real:
  - Integración con sistemas legados (mainframe portuario, Excel de los 90s, API
    antigua de Lloyd's) cuyo JSON/XML NO coincide con el modelo de dominio Naviera.
  - El adaptador traduce la interfaz externa → objetos Naviera que el resto del
    sistema ya entiende, sin contaminar la entidad con campos legacy.

Ejemplo de payload legacy (clave distinta a nuestro dominio):
  {
    "ship_operator_id": 42,
    "imo_company": "1234567",
    "legal_name": "Mediterranean Shipping Co",
    "flag_state": "ch",
    "ops_start": "1970-07-01",
    "website": "https://www.msc.com"
  }

Quién llama:
  - Facade.importar_legacy(dict) → AdaptadorRegistroLegacyNaviera.adaptar()

Crítica:
  - Si controlamos ambos lados del API, mejor alinear el contrato (anti-corruption
    layer en DDD) que mantener adaptadores eternos. El adaptador es puente temporal
    o permanente ante terceros que no cambian.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Any, Dict, Mapping

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402

from Factory_Method.creador_naviera import normalizar_codigo_omi  # noqa: E402
class AdaptadorRegistroLegacyNaviera:
    """
    Target (nuestro dominio): Naviera
    Adaptee (legacy): dict con claves ship_operator_id, imo_company, etc.

    No heredamos de dict: composición — traducimos y devolvemos Naviera nueva.
    """

    @staticmethod
    def _parsear_fecha(valor: Any) -> date:
        if isinstance(valor, date):
            return valor
        texto = str(valor).strip()
        # ISO 8601 típico en exports legacy
        partes = texto.split("-")
        if len(partes) != 3:
            raise ValueError(f"Fecha legacy no reconocida: {valor}")
        return date(int(partes[0]), int(partes[1]), int(partes[2]))

    def adaptar(self, registro_legacy: Mapping[str, Any]) -> Naviera:
        """
        Convierte UN registro externo → Naviera.
        Llamado por Facade antes de registrar en Singleton.
        """
        try:
            id_naviera = int(registro_legacy["ship_operator_id"])
            codigo_omi = normalizar_codigo_omi(str(registro_legacy["imo_company"]))
            nombre = str(registro_legacy["legal_name"]).strip()
            pais = str(registro_legacy["flag_state"]).strip().upper()
            fecha = self._parsear_fecha(registro_legacy["ops_start"])
        except KeyError as exc:
            raise ValueError(
                f"Registro legacy incompleto. Falta clave: {exc.args[0]}"
            ) from exc

        sitio_web = registro_legacy.get("website")
        if sitio_web is not None:
            sitio_web = str(sitio_web).strip() or None

        return Naviera(
            id_naviera=id_naviera,
            codigo_omi=codigo_omi,
            nombre=nombre,
            pais_registro=pais,
            fecha_fundacion=fecha,
            sitio_web=sitio_web,
        )

    @staticmethod
    def ejemplo_legacy() -> Dict[str, Any]:
        """Payload de demostración para CLI 'demo' y pruebas sin archivo externo."""
        return {
            "ship_operator_id": 900,
            "imo_company": "9074729",
            "legal_name": "Evergreen Marine Corp.",
            "flag_state": "TW",
            "ops_start": "1968-09-06",
            "website": "https://www.evergreen-marine.com",
        }
