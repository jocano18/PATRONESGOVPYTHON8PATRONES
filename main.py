#!/usr/bin/env python3
"""
Punto de entrada CLI — unifica los 8 patrones GOF vía Facade.

Uso:
  python main.py demo
  python main.py listar
  python main.py registrar --canal formulario --id 1 --omi IMO1234567 ...
  python main.py importar --archivo datos_legacy.json
  python main.py baja --id 2
  python main.py exportar --id 1 --jurisdiccion EU
  python main.py evaluar --id 1 --politica CONSERVADORA

Quién llama a qué:
  main → FachadaGestionNavieras → (patrón correspondiente) → Naviera / Registro
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

# Raíz del proyecto en sys.path para imports de carpetas de patrones.
_RAIZ = Path(__file__).resolve().parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from Facade.fachada_naviera import FachadaGestionNavieras  # noqa: E402


def _parsear_fecha(texto: str) -> date:
    partes = texto.split("-")
    if len(partes) != 3:
        raise argparse.ArgumentTypeError("Use formato YYYY-MM-DD")
    return date(int(partes[0]), int(partes[1]), int(partes[2]))


def _formatear_naviera(n) -> str:
    estado = "ACTIVA" if n.activa else "INACTIVA"
    web = n.sitio_web or "(sin web)"
    return (
        f"id={n.id_naviera} | {n.codigo_omi} | {n.nombre} | "
        f"país={n.pais_registro} | fundación={n.fecha_fundacion} | "
        f"{estado} | web={web}"
    )


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gestión de navieras — 8 patrones GOF (dominio: Naviera)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    sub.add_parser("demo", help="Demostración integrada de los 8 patrones")

    sub.add_parser("listar", help="Lista el registro maestro (Singleton)")

    p_reg = sub.add_parser("registrar", help="Alta vía Factory Method o Builder")
    p_reg.add_argument(
        "--canal",
        choices=["formulario", "broker", "builder"],
        required=True,
        help="formulario/broker=Factory Method; builder=Builder",
    )
    p_reg.add_argument("--id", type=int, required=True, dest="id_naviera")
    p_reg.add_argument("--omi", required=True, help="Código IMO, ej. IMO1234567")
    p_reg.add_argument("--nombre", required=True)
    p_reg.add_argument("--pais", required=True, help="País de registro, ej. PA")
    p_reg.add_argument("--fecha", type=_parsear_fecha, required=True, help="YYYY-MM-DD")
    p_reg.add_argument("--web", default=None, help="URL opcional")

    p_imp = sub.add_parser("importar", help="Adapter: JSON legacy")
    p_imp.add_argument("--archivo", type=Path, required=True)

    p_baja = sub.add_parser("baja", help="Observer: soft delete")
    p_baja.add_argument("--id", type=int, required=True, dest="id_naviera")

    p_react = sub.add_parser("reactivar", help="Observer: reactivar operador")
    p_react.add_argument("--id", type=int, required=True, dest="id_naviera")

    p_web = sub.add_parser("web", help="Observer: actualizar sitio web")
    p_web.add_argument("--id", type=int, required=True, dest="id_naviera")
    p_web.add_argument("--url", required=True)

    p_exp = sub.add_parser("exportar", help="Abstract Factory: paquete cumplimiento")
    p_exp.add_argument("--id", type=int, required=True, dest="id_naviera")
    p_exp.add_argument(
        "--jurisdiccion",
        choices=["EU", "OFFSHORE"],
        required=True,
    )

    p_eval = sub.add_parser(
        "evaluar",
        help="Strategy: scoring de riesgo con política intercambiable",
    )
    p_eval.add_argument("--id", type=int, required=True, dest="id_naviera")
    p_eval.add_argument(
        "--politica",
        choices=["CONSERVADORA", "ESTANDAR", "OFFSHORE"],
        required=True,
        help="Algoritmo de riesgo: EU estricta, mercado, offshore",
    )

    p_ver = sub.add_parser("ver", help="Consulta una naviera (Decorator+Singleton)")
    p_ver.add_argument("--id", type=int, required=True, dest="id_naviera")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)
    fachada = FachadaGestionNavieras()

    try:
        if args.comando == "demo":
            fachada.ejecutar_demo_completa()
            return 0

        if args.comando == "listar":
            navieras = fachada.listar()
            if not navieras:
                print("Registro vacío.")
            for n in navieras:
                print(_formatear_naviera(n))
            return 0

        if args.comando == "registrar":
            kwargs = dict(
                id_naviera=args.id_naviera,
                codigo_omi=args.omi,
                nombre=args.nombre,
                pais_registro=args.pais,
                fecha_fundacion=args.fecha,
                sitio_web=args.web,
            )
            if args.canal == "formulario":
                n = fachada.registrar_formulario(**kwargs)
            elif args.canal == "broker":
                n = fachada.registrar_broker(**kwargs)
            else:
                n = fachada.registrar_builder(**kwargs)
            print(f"Registrada: {_formatear_naviera(n)}")
            return 0

        if args.comando == "importar":
            importadas = fachada.importar_archivo_legacy(args.archivo)
            for n in importadas:
                print(f"Importada: {_formatear_naviera(n)}")
            return 0

        if args.comando == "baja":
            n = fachada.dar_de_baja(args.id_naviera)
            print(f"Baja aplicada: {_formatear_naviera(n)}")
            return 0

        if args.comando == "reactivar":
            n = fachada.reactivar(args.id_naviera)
            print(f"Reactivada: {_formatear_naviera(n)}")
            return 0

        if args.comando == "web":
            n = fachada.actualizar_sitio_web(args.id_naviera, args.url)
            print(f"Web actualizada: {_formatear_naviera(n)}")
            return 0

        if args.comando == "exportar":
            paquete = fachada.exportar_cumplimiento(args.id_naviera, args.jurisdiccion)
            print(f"Jurisdicción: {paquete['jurisdiccion']}")
            print(paquete["informe"])
            print(paquete["certificado"])
            return 0

        if args.comando == "evaluar":
            resultado = fachada.evaluar_riesgo(args.id_naviera, args.politica)
            print(
                f"Política={resultado.politica} | Score={resultado.puntuacion}/100 | "
                f"Nivel={resultado.nivel}"
            )
            print(resultado.dictamen)
            return 0

        if args.comando == "ver":
            n = fachada.obtener(args.id_naviera)
            print(_formatear_naviera(n))
            return 0

    except (ValueError, KeyError, FileNotFoundError, json.JSONDecodeError) as exc:
        # Errores de negocio/validación → mensaje claro al operador CLI.
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
