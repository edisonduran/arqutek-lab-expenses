"""Aceptación de `gastos mayor` (US-27 a US-31)."""
import json
from datetime import date
from pathlib import Path

from gastos import cli

ROOT = Path(__file__).resolve().parents[1]


def _datos(ruta, items):
    ruta.write_text(json.dumps({"version": 1, "gastos": [
        {"fecha": f, "categoria": c, "monto": m, "nota": n} for f, c, m, n in items]}))


def test_us27_mayor_mes_actual(ruta_gastos, capsys):
    mes = date.today().strftime("%Y-%m")
    _datos(ruta_gastos, [(f"{mes}-03", "comida", "10.00", "almuerzo"), (f"{mes}-10", "transporte", "45.50", "taxi aeropuerto"),
                         (f"{mes}-20", "ocio", "20.00", "cine")])
    assert cli.main(["mayor"]) == 0
    assert capsys.readouterr().out == f"{mes}-10 transporte 45.50 taxi aeropuerto\n"


def test_us27_filtra_por_mes(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-10-03", "comida", "10.00", "a"), ("2026-10-20", "ocio", "20.00", "b"),
                         ("2026-11-10", "transporte", "45.50", "c")])
    assert cli.main(["mayor", "--mes", "2026-10"]) == 0
    assert capsys.readouterr().out == "2026-10-20 ocio 20.00 b\n"


def test_us27_sin_nota_sin_espacio_final(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-10-03", "comida", "10.00", ""), ("2026-10-10", "ocio", "11.00", "")])
    assert cli.main(["mayor", "--mes", "2026-10"]) == 0
    assert capsys.readouterr().out == "2026-10-10 ocio 11.00\n"


def test_us28_desempates_deterministas(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-11-05", "comida", "20.00", "A"), ("2026-11-03", "ocio", "20.00", "B"),
                         ("2026-11-03", "transporte", "20.00", "C")])
    assert cli.main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-03 ocio 20.00 B\n"


def test_us29_mes_sin_gastos(ruta_gastos, capsys):
    assert cli.main(["mayor", "--mes", "2026-09"]) == 0
    assert capsys.readouterr().out == "No hay gastos en 2026-09\n"
    _datos(ruta_gastos, [("2026-10-01", "comida", "1.00", "")])
    assert cli.main(["mayor", "--mes", "2026-09"]) == 0
    assert capsys.readouterr().out == "No hay gastos en 2026-09\n"


def test_us30_robustez_y_errores(ruta_gastos, capsys):
    assert cli.main(["mayor"]) == 0
    assert not ruta_gastos.exists()
    assert cli.main(["mayor", "--mes", "2026-13"]) == 1
    assert capsys.readouterr().err
    assert cli.main(["mayor", "--mes", "abc"]) == 1
    assert capsys.readouterr().err
    assert cli.main(["mayor", "--foo"]) == 1
    assert capsys.readouterr().err


def test_us30_archivo_intacto_y_corrupto(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-10-01", "a", "1.00", ""), ("2026-10-02", "b", "2.00", "")])
    antes = ruta_gastos.read_bytes()
    assert cli.main(["mayor", "--mes", "2026-10"]) == 0
    capsys.readouterr()
    assert ruta_gastos.read_bytes() == antes
    for contenido in (b"{no es json", b""):
        ruta_gastos.write_bytes(contenido)
        assert cli.main(["mayor"]) == 1
        cap = capsys.readouterr()
        assert cap.err and cap.out == ""
        assert ruta_gastos.read_bytes() == contenido


def test_us31_docs_y_suite():
    readme = (ROOT / "README.md").read_text()
    assert "gastos mayor" in readme and "gastos mayor --mes 2026-10" in readme
    assert any("mayor" in l and "resumen" in l and "categorias" in l and "listar" in l and "meses" in l and "buscar" in l
               and "exportar" in l for l in readme.splitlines())
    changelog = (ROOT / "CHANGELOG.md").read_text()
    sin_publicar, _, resto = changelog.partition("## [0.1.0]")
    assert "## [Sin publicar]" in sin_publicar and "gastos mayor" in sin_publicar and "gastos mayor" not in resto
    assert (ROOT / "tests" / "test_mayor.py").exists()
