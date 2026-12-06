import json
from datetime import date

from gastos import cli


def _w(path, items):
    path.write_text(json.dumps({"version": 1, "gastos": [
        {"fecha": f, "categoria": c, "monto": m, "nota": n} for f, c, m, n in items]}))


def test_mayor_mes_actual_y_formato(ruta_gastos, capsys):
    mes = date.today().strftime("%Y-%m")
    _w(ruta_gastos, [(f"{mes}-03", "comida", "10.00", "almuerzo"), (f"{mes}-10", "transporte", "45.50", "taxi aeropuerto"),
                     (f"{mes}-20", "ocio", "20.00", "cine")])
    assert cli.main(["mayor"]) == 0
    assert capsys.readouterr().out == f"{mes}-10 transporte 45.50 taxi aeropuerto\n"


def test_mayor_sin_nota_no_deja_espacio_final(ruta_gastos, capsys):
    _w(ruta_gastos, [("2026-10-01", "comida", "5.00", "x"), ("2026-10-03", "ocio", "7.00", "")])
    assert cli.main(["mayor", "--mes", "2026-10"]) == 0
    assert capsys.readouterr().out == "2026-10-03 ocio 7.00\n"


def test_mayor_desempates(ruta_gastos, capsys):
    _w(ruta_gastos, [("2026-11-05", "comida", "20.00", "A"), ("2026-11-03", "ocio", "20.00", "B"),
                     ("2026-11-03", "transporte", "20.00", "C")])
    assert cli.main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-03 ocio 20.00 B\n"


def test_mayor_mes_vacio_y_no_crea(ruta_gastos, capsys):
    assert cli.main(["mayor", "--mes", "2026-09"]) == 0
    assert capsys.readouterr().out == "No hay gastos en 2026-09\n"
    assert not ruta_gastos.exists()


def test_mayor_errores(ruta_gastos, capsys):
    assert cli.main(["mayor", "--mes", "2026-13"]) == 1
    assert capsys.readouterr().err
    assert cli.main(["mayor", "--foo"]) == 1
    assert capsys.readouterr().err


def test_mayor_solo_lectura_y_corrupto(ruta_gastos, capsys):
    _w(ruta_gastos, [("2026-10-01", "x", "1.00", "")])
    antes = ruta_gastos.read_bytes()
    assert cli.main(["mayor", "--mes", "2026-10"]) == 0
    assert ruta_gastos.read_bytes() == antes
    for contenido in (b"{no es json", b""):
        ruta_gastos.write_bytes(contenido)
        assert cli.main(["mayor"]) == 1
        assert capsys.readouterr().err
        assert ruta_gastos.read_bytes() == contenido
