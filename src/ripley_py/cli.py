"""Interfaces de línea de comandos para ripley-py y sus satélites."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Callable

import typer

from yutani.cli import crear_app
from yutani.doctor import Chequeo, agregar_doctor, binario

from ripley_py import __version__
from ripley_py.analizadores import (
    analizar_complejidad,
    analizar_seguridad,
    analizar_sintaxis,
    ejecutar_suite,
    traducir_traceback,
)


def _chequeos_py() -> list[Chequeo]:
    v = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    return [
        Chequeo(
            "python",
            True,
            sys.version_info >= (3, 11),
            v,
            "Intérprete y módulo ast de la biblioteca estándar",
            "" if sys.version_info >= (3, 11) else "Actualizá a Python 3.11 o posterior.",
        ),
        binario("python3", "Ejecución de scripts Python", requerido=False),
    ]


def _emitir_resultado(herramienta: str, hallazgos: list[dict[str, Any]], salida_json: bool) -> int:
    tiene_error = any(h.get("severidad") == "error" for h in hallazgos)
    if salida_json:
        typer.echo(
            json.dumps(
                {
                    "herramienta": herramienta,
                    "version": __version__,
                    "ok": not tiene_error,
                    "hallazgos": hallazgos,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        if not hallazgos:
            typer.echo(f"✓ {herramienta}: sin observaciones.")
        for h in hallazgos:
            loc = f"{h.get('archivo') or '-'}:{h.get('linea') or '-'}"
            typer.echo(f"[{h['severidad']}] {h['codigo']} ({loc}): {h['mensaje']}")
    return 1 if tiene_error else 0


def _construir_cli(
    nombre: str,
    ayuda: str,
    analizador: Callable[[Path], list[dict[str, Any]]],
    *,
    acepta_texto: bool = False,
) -> typer.Typer:
    app = crear_app(nombre, __version__, ayuda)
    agregar_doctor(app, nombre, __version__, _chequeos_py)

    @app.command("check")
    def check(
        ruta: Path = typer.Argument(Path("."), help="Archivo o directorio Python a analizar (o traceback para hal-py)."),
        json_salida: bool = typer.Option(False, "--json", help="Emitir informe en JSON con hallazgos Yutani."),
    ) -> None:
        """Analiza el objetivo y reporta hallazgos en el esquema común."""
        if not ruta.exists():
            raise FileNotFoundError(str(ruta))
        if acepta_texto and ruta.is_file():
            hallazgos = traducir_traceback(ruta.read_text(encoding="utf-8", errors="replace"))
        else:
            hallazgos = analizador(ruta)
        rc = _emitir_resultado(nombre, hallazgos, json_salida)
        raise typer.Exit(rc)

    return app


app_ripley = _construir_cli("ripley-py", "Orquestador pedagógico de verificación Python.", ejecutar_suite)
app_daedalus = _construir_cli("daedalus-py", "Verificación sintáctica pedagógica de Python.", analizar_sintaxis)
app_spunkmeyer = _construir_cli(
    "spunkmeyer-py",
    "Análisis de complejidad ciclomática y estado global en Python.",
    analizar_complejidad,
)
app_kaneda = _construir_cli("kaneda-py", "Auditoría de seguridad estática para Python.", analizar_seguridad)
app_hal = _construir_cli(
    "hal-py",
    "Traductor pedagógico de tracebacks de Python.",
    lambda r: traducir_traceback(r.read_text(encoding="utf-8", errors="replace")) if r.is_file() else [],
    acepta_texto=True,
)
