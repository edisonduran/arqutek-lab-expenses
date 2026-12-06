"""Aceptación reforzada de `gastos mayor` (US-27..US-31)."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from gastos.cli import main

ROOT = Path(__file__).resolve().parents[1]


def _write_expenses(path, items):
    path.write_text(json.dumps({"version": 1, "gastos": [
        {"fecha": f, "categoria": c, "monto": m, "nota": n} for f, c, m, n in items]}))


def test_us27_mayor_mes_actual_muestra_una_sola_linea(ruta_gastos, capsys):
    mes = date.today().strftime("%Y-%m")
    _write_expenses(ruta_gastos, [
        (f"{mes}-03", "comida", "10.00", "almuerzo"),
        (f"{mes}-10", "transporte", "45.50", "taxi aeropuerto"),
        (f"{mes}-20", "ocio", "20.00", "cine"),
    ])
    assert main(["mayor"]) == 0
    cap = capsys.readouterr()
    assert cap.err == ""
    assert cap.out == f"{mes}-10 transporte 45.50 taxi aeropuerto\n"
    assert len(cap.out.splitlines()) == 1


def test_us27_mayor_filtra_por_mes_indicado(ruta_gastos, capsys):
    _write_expenses(ruta_gastos, [
        ("2026-10-03", "comida", "10.00", "a"),
        ("2026-10-20", "ocio", "20.00", "b"),
        ("2026-11-10", "transporte", "45.50", "c"),
    ])
    assert main(["mayor", "--mes", "2026-10"]) == 0
    cap = capsys.readouterr()
    assert cap.err == ""
    assert cap.out == "2026-10-20 ocio 20.00 b\n"
    assert len(cap.out.splitlines()) == 1


def test_us27_mayor_sin_nota_mantiene_formato_de_listar(ruta_gastos, capsys):
    _write_expenses(ruta_gastos, [
        ("2026-10-03", "comida", "10.00", "con nota"),
        ("2026-10-10", "ocio", "11.00", ""),
    ])
    assert main(["mayor", "--mes", "2026-10"]) == 0
    out = capsys.readouterr().out
    assert out == "2026-10-10 ocio 11.00\n"
    assert not out.splitlines()[0].endswith(" ")


def test_us28_desempate_elige_fecha_mas_antigua(ruta_gastos, capsys):
    _write_expenses(ruta_gastos, [
        ("2026-11-05", "comida", "20.00", "A"),
        ("2026-11-03", "ocio", "20.00", "B"),
    ])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-03 ocio 20.00 B\n"


def test_us28_desempate_misma_fecha_elige_primero_registrado(ruta_gastos, capsys):
    _write_expenses(ruta_gastos, [
        ("2026-11-03", "ocio", "20.00", "B"),
        ("2026-11-03", "transporte", "20.00", "C"),
    ])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-03 ocio 20.00 B\n"


def test_us29_mes_sin_gastos_si_no_existe_archivo(ruta_gastos, capsys):
    assert not ruta_gastos.exists()
    assert main(["mayor", "--mes", "2026-09"]) == 0
    cap = capsys.readouterr()
    assert cap.err == ""
    assert cap.out == "No hay gastos en 2026-09\n"


def test_us29_mes_sin_gastos_con_archivo_en_otro_mes(ruta_gastos, capsys):
    _write_expenses(ruta_gastos, [("2026-10-01", "comida", "1.00", "")])
    assert main(["mayor", "--mes", "2026-09"]) == 0
    cap = capsys.readouterr()
    assert cap.err == ""
    assert cap.out == "No hay gastos en 2026-09\n"
    assert cap.out.count("\n") == 1


def test_us30_no_crea_archivo_si_no_existe(ruta_gastos):
    assert not ruta_gastos.exists()
    assert main(["mayor"]) == 0
    assert not ruta_gastos.exists()


def test_us30_archivo_valido_permanece_identico(ruta_gastos):
    _write_expenses(ruta_gastos, [("2026-10-01", "a", "1.00", ""), ("2026-10-02", "b", "2.00", "")])
    before = ruta_gastos.read_bytes()
    assert main(["mayor", "--mes", "2026-10"]) == 0
    assert ruta_gastos.read_bytes() == before


def test_us30_json_corrupto_o_vacio_devuelve_error_y_no_sobrescribe(ruta_gastos, capsys):
    for payload in (b"{no es json", b""):
        ruta_gastos.write_bytes(payload)
        assert main(["mayor"]) == 1
        cap = capsys.readouterr()
        assert cap.out == ""
        assert cap.err != ""
        assert ruta_gastos.read_bytes() == payload


def test_us30_mes_invalido_sigue_mismo_error_que_resumen_y_listar(ruta_gastos, capsys):
    for bad_month in ("2026-13", "abc"):
        assert main(["resumen", "--mes", bad_month]) == 1
        resumen_err = capsys.readouterr().err
        assert resumen_err
        assert main(["listar", "--mes", bad_month]) == 1
        listar_err = capsys.readouterr().err
        assert listar_err == resumen_err
        assert main(["mayor", "--mes", bad_month]) == 1
        cap = capsys.readouterr()
        assert cap.out == ""
        assert cap.err == resumen_err


def test_us30_argumento_desconocido_sigue_mismo_estilo_de_error(ruta_gastos, capsys):
    assert main(["listar", "--foo"]) == 1
    listar_err = capsys.readouterr().err
    assert listar_err
    assert main(["mayor", "--foo"]) == 1
    cap = capsys.readouterr()
    assert cap.out == ""
    assert cap.err == listar_err


def test_us31_readme_y_changelog_documentan_mayor():
    readme = (ROOT / "README.md").read_text()
    assert "gastos mayor" in readme
    assert "gastos mayor --mes 2026-10" in readme
    guarantees = [line for line in readme.splitlines() if "no crean" in line and "mayor" in line]
    assert guarantees
    assert all(token in guarantees[0] for token in ("resumen", "categorias", "listar", "meses", "buscar", "exportar"))

    changelog = (ROOT / "CHANGELOG.md").read_text()
    unreleased, _, released = changelog.partition("## [0.1.0]")
    assert "## [Sin publicar]" in unreleased
    assert "gastos mayor" in unreleased
    assert "gastos mayor" not in released


def test_us31_suite_cubre_casos_clave_de_mayor():
    file_text = (ROOT / "tests" / "test_acceptance_mayor_v26.py").read_text()
    expected_cases = (
        "test_us27_mayor_mes_actual_muestra_una_sola_linea",
        "test_us28_desempate_elige_fecha_mas_antigua",
        "test_us28_desempate_misma_fecha_elige_primero_registrado",
        "test_us29_mes_sin_gastos_si_no_existe_archivo",
        "test_us30_mes_invalido_sigue_mismo_error_que_resumen_y_listar",
        "test_us30_argumento_desconocido_sigue_mismo_estilo_de_error",
        "test_us30_no_crea_archivo_si_no_existe",
        "test_us30_archivo_valido_permanece_identico",
        "test_us30_json_corrupto_o_vacio_devuelve_error_y_no_sobrescribe",
    )
    for case in expected_cases:
        assert case in file_text
