"""
Patrón: FACADE (Estructural)

Uso real:
  - Un operador de terminal no invoca 8 subsistemas: llama a "Gestión de Navieras"
    con operaciones de alto nivel (alta, baja, exportar cumplimiento).
  - Facade oculta Singleton + Factory + Builder + Adapter + Abstract Factory +
    Decorator stack + Observer + Strategy.

Quién llama:
  - main.py (CLI) — ÚNICO punto de entrada de usuario.

Principio "sin lógica duplicada":
  - Creación → patrones creacionales/estructural Adapter.
  - Persistencia → siempre self._registro (Decorator sobre Singleton).
  - Mutaciones de estado → GestorNavieraConEventos (Observer), nunca CLI directo a Naviera.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from naviera import Naviera  # noqa: E402

from Abstract_Factory.fabrica_cumplimiento import obtener_fabrica  # noqa: E402
from Adapter.adaptador_legacy import AdaptadorRegistroLegacyNaviera  # noqa: E402
from Builder.constructor_naviera import NavieraBuilder  # noqa: E402
from Decorator.decoradores_registro import (  # noqa: E402
    RegistroNavierasEnvuelto,
    construir_registro_instrumentado,
)
from Factory_Method.creador_naviera import (  # noqa: E402
    CreadorNavieraBroker,
    CreadorNavieraFormulario,
)
from Observer.gestor_eventos_naviera import GestorNavieraConEventos  # noqa: E402
from Strategy.estrategia_riesgo_naviera import (  # noqa: E402
    ContextoEvaluacionRiesgo,
    ResultadoEvaluacionRiesgo,
    obtener_estrategia,
)


class FachadaGestionNavieras:
    """
    API simplificada del sistema completo de patrones GOF aplicados a Naviera.

    Instanciada una vez en main(); reutiliza el mismo registro instrumentado y gestor.
    """

    def __init__(self) -> None:
        # Decorator → Singleton (auditoría + logs en cada alta/lectura)
        self._registro: RegistroNavierasEnvuelto = construir_registro_instrumentado()
        # Observer → envuelve mutaciones de la entidad
        self._gestor_eventos = GestorNavieraConEventos()
        self._adaptador_legacy = AdaptadorRegistroLegacyNaviera()

    def _persistir(self, naviera: Naviera) -> Naviera:
        """Único método interno de alta en catálogo — evita registrar dos veces."""
        if self._registro.existe(naviera.id_naviera):
            raise ValueError(f"Ya existe naviera con id={naviera.id_naviera}")
        self._registro.registrar(naviera)
        return naviera

    # --- Factory Method ---

    def registrar_formulario(
        self,
        id_naviera: int,
        codigo_omi: str,
        nombre: str,
        pais_registro: str,
        fecha_fundacion: date,
        sitio_web: Optional[str] = None,
    ) -> Naviera:
        """
        Alta manual (portal). Usa CreadorNavieraFormulario → persistencia decorada.
        """
        creador = CreadorNavieraFormulario()
        naviera = creador.crear(
            id_naviera, codigo_omi, nombre, pais_registro, fecha_fundacion, sitio_web
        )
        return self._persistir(naviera)

    def registrar_broker(
        self,
        id_naviera: int,
        codigo_omi: str,
        nombre: str,
        pais_registro: str,
        fecha_fundacion: date,
        sitio_web: Optional[str] = None,
    ) -> Naviera:
        """Alta desde feed de broker (reglas más permisivas)."""
        creador = CreadorNavieraBroker()
        naviera = creador.crear(
            id_naviera, codigo_omi, nombre, pais_registro, fecha_fundacion, sitio_web
        )
        return self._persistir(naviera)

    # --- Builder ---

    def registrar_builder(
        self,
        id_naviera: int,
        codigo_omi: str,
        nombre: str,
        pais_registro: str,
        fecha_fundacion: date,
        sitio_web: Optional[str] = None,
    ) -> Naviera:
        """Simula wizard multipaso encadenando el Builder."""
        builder = (
            NavieraBuilder()
            .con_identidad(id_naviera, codigo_omi)
            .con_razon_social(nombre)
            .con_jurisdiccion(pais_registro)
            .con_inicio_operaciones(fecha_fundacion)
        )
        if sitio_web:
            builder = builder.con_presencia_web(sitio_web)
        naviera = builder.build()
        return self._persistir(naviera)

    # --- Adapter ---

    def importar_legacy(self, registro_legacy: Mapping[str, Any]) -> Naviera:
        """Integra UN registro de sistema antiguo."""
        naviera = self._adaptador_legacy.adaptar(registro_legacy)
        return self._persistir(naviera)

    def importar_archivo_legacy(self, ruta: Path) -> List[Naviera]:
        """Batch JSON: lista de registros legacy."""
        contenido = json.loads(ruta.read_text(encoding="utf-8"))
        if not isinstance(contenido, list):
            raise ValueError("El archivo debe contener un array JSON de registros legacy.")
        importadas: List[Naviera] = []
        for item in contenido:
            importadas.append(self.importar_legacy(item))
        return importadas

    # --- Lecturas (Singleton vía Decorator) ---

    def listar(self) -> List[Naviera]:
        return self._registro.listar()

    def obtener(self, id_naviera: int) -> Naviera:
        return self._registro.obtener(id_naviera)

    # --- Observer (mutaciones) ---

    def dar_de_baja(self, id_naviera: int) -> Naviera:
        return self._gestor_eventos.dar_de_baja(id_naviera)

    def reactivar(self, id_naviera: int) -> Naviera:
        return self._gestor_eventos.reactivar(id_naviera)

    def actualizar_sitio_web(self, id_naviera: int, nueva_url: str) -> Naviera:
        return self._gestor_eventos.actualizar_sitio_web(id_naviera, nueva_url)

    # --- Abstract Factory ---

    def exportar_cumplimiento(self, id_naviera: int, jurisdiccion: str) -> Dict[str, str]:
        naviera = self._registro.obtener(id_naviera)
        fabrica = obtener_fabrica(jurisdiccion)
        return fabrica.paquete_completo(naviera)

    # --- Strategy (evaluación de riesgo intercambiable) ---

    def evaluar_riesgo(self, id_naviera: int, politica: str) -> ResultadoEvaluacionRiesgo:
        """
        Aplica la estrategia de scoring elegida sobre la Naviera del registro.
        Llamado por: main.py evaluar | demo paso Strategy.
        """
        naviera = self._registro.obtener(id_naviera)
        estrategia = obtener_estrategia(politica)
        contexto = ContextoEvaluacionRiesgo(estrategia)
        return contexto.ejecutar(naviera)

    # --- Demo integrada ---

    def ejecutar_demo_completa(self) -> None:
        """
        Recorrido CLI que ejercita los 8 patrones en secuencia coherente.
        Llamado por: python main.py demo
        """
        print("\n=== DEMO: 8 patrones GOF sobre entidad Naviera ===\n")

        print("--- 1) Factory Method (formulario) ---")
        self.registrar_formulario(
            id_naviera=1,
            codigo_omi="IMO5637119",
            nombre="Maersk Line",
            pais_registro="DK",
            fecha_fundacion=date(1904, 4, 16),
            sitio_web="https://www.maersk.com",
        )

        print("\n--- 2) Factory Method (broker) ---")
        self.registrar_broker(
            id_naviera=2,
            codigo_omi="9074729",
            nombre="MSC",
            pais_registro="CH",
            fecha_fundacion=date(1970, 7, 1),
        )

        print("\n--- 3) Builder (wizard) ---")
        self.registrar_builder(
            id_naviera=3,
            codigo_omi="IMO9299783",
            nombre="CMA CGM",
            pais_registro="FR",
            fecha_fundacion=date(1978, 9, 13),
            sitio_web="https://www.cma-cgm.com",
        )

        print("\n--- 4) Adapter (legacy) ---")
        self.importar_legacy(AdaptadorRegistroLegacyNaviera.ejemplo_legacy())

        print("\n--- 5) Observer (baja operativa) ---")
        self.dar_de_baja(2)

        print("\n--- 6) Observer (reactivar + web) ---")
        self.reactivar(2)
        self.actualizar_sitio_web(2, "https://www.msc.com")

        print("\n--- 7) Strategy (riesgo conservador vs offshore, misma naviera) ---")
        for politica in ("CONSERVADORA", "ESTANDAR", "OFFSHORE"):
            resultado = self.evaluar_riesgo(1, politica)
            print(
                f"  [{resultado.politica}] score={resultado.puntuacion} "
                f"nivel={resultado.nivel} | {resultado.dictamen}"
            )

        print("\n--- 8) Abstract Factory (cumplimiento EU) ---")
        paquete_eu = self.exportar_cumplimiento(1, "EU")
        print(paquete_eu["informe"])
        print(paquete_eu["certificado"])

        print("\n--- 9) Abstract Factory (offshore) ---")
        paquete_off = self.exportar_cumplimiento(900, "OFFSHORE")
        print(paquete_off["informe"])
        print(paquete_off["certificado"])

        print("\n--- Listado final (Facade + Singleton + Decorator) ---")
        for n in self.listar():
            estado = "activa" if n.activa else "inactiva"
            print(
                f"  id={n.id_naviera} | {n.codigo_omi} | {n.nombre} | "
                f"{n.pais_registro} | {estado} | web={n.sitio_web}"
            )
        print("\n=== Fin demo ===\n")
