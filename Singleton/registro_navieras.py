"""
Patrón: SINGLETON (Creacional)

Uso real en la industria marítima / enterprise:
  - Un único "Registro maestro" por proceso (como la ventana de sesión de un ERP
    portuario o el pool de conexión a IMO GISIS / base corporativa).
  - Garantiza que todas las capas (CLI, importación, exportación) lean y escriban
    el MISMO catálogo de navieras, sin copias divergentes en memoria.

Por qué encaja con Naviera:
  - La entidad tiene identidad (id_naviera). El registro indexa por esa clave.
  - No duplicamos lógica de negocio: solo almacena instancias de Naviera.

Crítica (Python senior):
  - En Python idiomático, un módulo importado ya es singleton de facto.
  - __new__ + bandera _inicializado es didáctico para GOF; en producción muchos
    equipos usan DI (inyección de dependencias) en lugar de Singleton global.
  - Aquí es válido para demo CLI monoproceso; en microservicios sería anti-patrón.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional

# Permite importar naviera.py desde la raíz del proyecto sin empaquetar pip.
_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402  — única entidad de dominio; no redefinirla.


class RegistroNavieras:
    """
    Única instancia viva del catálogo de navieras en esta ejecución.

    Quién la llama:
      - Factory_Method, Builder, Adapter → tras crear/importar una Naviera.
      - Facade → para listar, obtener, dar de baja, etc.
      - Decorator → envuelve ESTA misma instancia (no crea otro catálogo).
    """

    _instancia: Optional["RegistroNavieras"] = None
    _inicializado: bool = False

    def __new__(cls) -> "RegistroNavieras":
        # Paso 1 GOF: controlar la creación del objeto (no del estado interno).
        if cls._instancia is None:
            cls._instancia = super().__new__(cls)
        return cls._instancia

    def __init__(self) -> None:
        # __init__ se invoca en cada RegistroNavieras(); evitamos reinicializar.
        if RegistroNavieras._inicializado:
            return
        self._navieras: Dict[int, Naviera] = {}
        RegistroNavieras._inicializado = True

    def registrar(self, naviera: Naviera) -> None:
        """
        Persistencia en memoria. Regla: id_naviera único (como IMO en registros reales).

        Llamado por: creadores (Factory/Builder/Adapter) vía Facade o directamente.
        """
        if naviera.id_naviera in self._navieras:
            raise ValueError(
                f"Ya existe naviera con id={naviera.id_naviera}. "
                "En producción esto sería violación de unicidad en BD."
            )
        self._navieras[naviera.id_naviera] = naviera

    def obtener(self, id_naviera: int) -> Naviera:
        """Llamado por Facade / GestorConEventos antes de mutar la entidad."""
        if id_naviera not in self._navieras:
            raise KeyError(f"No hay naviera registrada con id={id_naviera}")
        return self._navieras[id_naviera]

    def listar(self) -> List[Naviera]:
        """Llamado por CLI 'listar' y por exportaciones masivas."""
        return list(self._navieras.values())

    def existe(self, id_naviera: int) -> bool:
        """Consulta ligera sin lanzar excepción (útil en validaciones de importación)."""
        return id_naviera in self._navieras
