"""Pruebas de contrato CLI para ripley-py y sus satélites."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ripley_py.cli import app_daedalus, app_hal, app_kaneda, app_ripley, app_spunkmeyer

runner = CliRunner()


@pytest.mark.parametrize(
    "app",
    [app_ripley, app_daedalus, app_spunkmeyer, app_kaneda, app_hal],
)
def test_contrato_cli_basico(app):
    res_help = runner.invoke(app, ["-h"])
    assert res_help.exit_code == 0

    res_ver = runner.invoke(app, ["--version"])
    assert res_ver.exit_code == 0

    res_doc = runner.invoke(app, ["doctor", "--json"])
    assert res_doc.exit_code == 0
    datos_doc = json.loads(res_doc.stdout)
    assert datos_doc["ok"] is True
    assert any(c["nombre"] == "python" for c in datos_doc["chequeos"])


def test_check_json_archivo_limpio(tmp_path: Path):
    archivo = tmp_path / "limpio.py"
    archivo.write_text("def sumar(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")

    res = runner.invoke(app_daedalus, ["check", str(archivo), "--json"])
    assert res.exit_code == 0
    datos = json.loads(res.stdout)
    assert datos["ok"] is True
    assert datos["hallazgos"] == []
