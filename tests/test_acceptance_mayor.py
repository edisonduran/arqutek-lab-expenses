"""Aceptación de `gastos mayor` (US-27 a US-30)."""
import json
from datetime import date
from pathlib import Path

from gastos.cli import main

ROOT = Path(__file__).resolve().parents[1]


def _datos(ruta, items):
    ruta.write_text(json.dumps({"version": 1, "gastos": [
        {"fecha": f, "categoria": c, "monto": m, "nota": n} for f, c, m, n in items]}))


def test_us27_1_mayor_mes_explicito(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-11-03", "comida", "10.00", "super"), ("2026-11-10", "transporte", "35.50", "taxi"),
                         ("2026-11-20", "ocio", "20.00", "cine")])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    cap = capsys.readouterr()
    assert cap.out == "2026-11-10 transporte 35.50 taxi\n" and cap.err == ""


def test_us27_2_mayor_mes_actual_por_defecto(ruta_gastos, capsys):
    mes_actual = date.today().strftime("%Y-%m")
    _datos(ruta_gastos, [(f"{mes_actual}-03", "comida", "10.00", "super"), (f"{mes_actual}-10", "transporte", "35.50", "taxi"),
                         ("2000-01-01", "ocio", "999.00", "viejo")])
    assert main(["mayor"]) == 0
    cap = capsys.readouterr()
    assert cap.out == f"{mes_actual}-10 transporte 35.50 taxi\n" and cap.err == ""


def test_us27_3_mes_invalido_mismo_mensaje_que_resumen(ruta_gastos, capsys):
    for mes in ("2026-13", "abc"):
        assert main(["resumen", "--mes", mes]) == 1
        esperado = capsys.readouterr().err
        assert esperado
        assert main(["mayor", "--mes", mes]) == 1
        cap = capsys.readouterr()
        assert cap.err == esperado and cap.out == ""


def test_us28_1_desempate_monto_por_fecha_antigua(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-11-05", "comida", "50.00", "a"), ("2026-11-02", "ocio", "50.00", "b")])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-02 ocio 50.00 b\n"


def test_us28_2_desempate_final_por_orden_registro(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-11-02", "ocio", "50.00", "primero"), ("2026-11-02", "comida", "50.00", "segundo")])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-02 ocio 50.00 primero\n"


def test_us29_1_archivo_ausente_no_crea(ruta_gastos, capsys):
    assert main(["mayor", "--mes", "2026-11"]) == 0
    cap = capsys.readouterr()
    assert cap.out == "No hay gastos en 2026-11\n" and cap.err == ""
    assert not ruta_gastos.exists()


def test_us29_2_archivo_valido_sin_modificar(ruta_gastos):
    _datos(ruta_gastos, [("2026-11-01", "a", "1.00", "x"), ("2026-11-02", "b", "2.00", "y")])
    antes = ruta_gastos.read_bytes()
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert ruta_gastos.read_bytes() == antes


def test_us29_3_archivo_corrupto_error_e_intacto(ruta_gastos, capsys):
    ruta_gastos.write_bytes(b'{"gastos": [')
    antes = ruta_gastos.read_bytes()
    assert main(["mayor", "--mes", "2026-11"]) == 1
    cap = capsys.readouterr()
    assert cap.err and cap.out == ""
    assert ruta_gastos.read_bytes() == antes


def test_us30_1_readme_uso_mayor():
    t = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "gastos mayor" in t and "gastos mayor --mes 2026-10" in t


def test_us30_2_readme_garantias_solo_lectura_mayor():
    t = (ROOT / "README.md").read_text(encoding="utf-8")
    lineas = [l for l in t.splitlines() if "no crean `gastos.json`" in l]
    assert any("mayor" in l for l in lineas) or "buscar` y `mayor` también son de solo lectura" in t


def test_us30_3_mes_sin_gastos(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-10-01", "comida", "1.00", "")])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "No hay gastos en 2026-11\n"
