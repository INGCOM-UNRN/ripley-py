"""Pruebas unitarias y de CLI para ripley-py y sus satélites."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from ripley_py import __version__, cli
from ripley_py.analizadores import traducir_traceback

runner = CliRunner()


def test_contrato_version_y_doctor_todos_los_comandos():
    apps = [
        ("ripley-py", cli.app_ripley),
        ("daedalus-py", cli.app_daedalus),
        ("hal-py", cli.app_hal),
        ("spunkmeyer-py", cli.app_spunkmeyer),
        ("kaneda-py", cli.app_kaneda),
    ]
    for nombre, app in apps:
        res_v = runner.invoke(app, ["--version"])
        assert res_v.exit_code == 0, res_v.output
        assert f"{nombre} {__version__}" in res_v.output

        res_doc = runner.invoke(app, ["doctor", "--json"])
        assert res_doc.exit_code == 0, res_doc.output
        datos = json.loads(res_doc.output)
        assert datos["herramienta"] == nombre
        assert datos["ok"] is True


def test_check_json_detecta_hallazgos_y_codigo_limpio(tmp_path: Path):
    malo = tmp_path / "malo.py"
    malo.write_text(
        "estado = []\n"
        "def riesgosa(x, a, b, c, d, e, f, g, h, i, j, k):\n"
        "    if a and b and c and d:\n"
        "        return eval(x)\n"
        "    if e or f or g or h:\n"
        "        return 1\n"
        "    if i and j and k:\n"
        "        return 2\n"
        "    return 0\n",
        encoding="utf-8",
    )

    res_rip = runner.invoke(cli.app_ripley, ["check", str(malo), "--json"])
    assert res_rip.exit_code == 1
    data = json.loads(res_rip.output)
    codigos = {h["codigo"] for h in data["hallazgos"]}
    assert "KPY001" in codigos
    assert "SPY001" in codigos
    assert "SPY002" in codigos

    roto = tmp_path / "roto.py"
    roto.write_text("def f(\n", encoding="utf-8")
    res_dae = runner.invoke(cli.app_daedalus, ["check", str(roto), "--json"])
    assert res_dae.exit_code == 1
    assert json.loads(res_dae.output)["hallazgos"][0]["codigo"] == "DPY001"

    limpio = tmp_path / "limpio.py"
    limpio.write_text("def sumar(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
    res_ok = runner.invoke(cli.app_ripley, ["check", str(limpio), "--json"])
    assert res_ok.exit_code == 0
    assert json.loads(res_ok.output)["ok"] is True


def test_hal_py_traduce_traceback(tmp_path: Path):
    traza = (
        'Traceback (most recent call last):\n'
        '  File "main.py", line 12, in <module>\n'
        '    resultado = total / cantidad\n'
        'ZeroDivisionError: division by zero\n'
    )
    f = tmp_path / "trace.txt"
    f.write_text(traza, encoding="utf-8")
    res = runner.invoke(cli.app_hal, ["check", str(f), "--json"])
    assert res.exit_code == 1
    datos = json.loads(res.output)
    assert datos["hallazgos"][0]["codigo"] == "HPY001"
    assert datos["hallazgos"][0]["linea"] == 12
    assert "División por cero" in datos["hallazgos"][0]["mensaje"]
    assert traducir_traceback("") == []
