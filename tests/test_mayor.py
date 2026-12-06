import json
from datetime import date

from gastos.cli import main


def _datos(ruta, items):
    ruta.write_text(json.dumps({"version": 1, "gastos": [
        {"fecha": f, "categoria": c, "monto": m, "nota": n} for f, c, m, n in items]}))


def test_mayor_exito_mes_explicito(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-11-03", "comida", "10.00", "super"), ("2026-11-10", "transporte", "35.50", "taxi"),
                         ("2026-11-20", "ocio", "20.00", "cine")])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-10 transporte 35.50 taxi\n"


def test_mayor_mes_actual_por_defecto(ruta_gastos, capsys):
    mes_actual = date.today().strftime("%Y-%m")
    _datos(ruta_gastos, [(f"{mes_actual}-01", "a", "1.00", "x"), (f"{mes_actual}-02", "b", "3.00", "y"),
                         ("2001-01-01", "c", "999.00", "z")])
    assert main(["mayor"]) == 0
    assert capsys.readouterr().out == f"{mes_actual}-02 b 3.00 y\n"


def test_mayor_desempate_por_fecha_antigua(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-11-05", "comida", "50.00", "a"), ("2026-11-02", "ocio", "50.00", "b")])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-02 ocio 50.00 b\n"


def test_mayor_desempate_final_por_orden_registro(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-11-02", "ocio", "50.00", "primero"), ("2026-11-02", "comida", "50.00", "segundo")])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "2026-11-02 ocio 50.00 primero\n"


def test_mayor_mes_invalido_mismo_mensaje_que_resumen(ruta_gastos, capsys):
    for mes in ("2026-13", "abc"):
        assert main(["resumen", "--mes", mes]) == 1
        esperado = capsys.readouterr().err
        assert esperado
        assert main(["mayor", "--mes", mes]) == 1
        cap = capsys.readouterr()
        assert cap.err == esperado and cap.out == ""


def test_mayor_mes_sin_gastos(ruta_gastos, capsys):
    _datos(ruta_gastos, [("2026-10-01", "a", "1.00", "")])
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "No hay gastos en 2026-11\n"


def test_mayor_archivo_ausente_no_crea(ruta_gastos, capsys):
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert capsys.readouterr().out == "No hay gastos en 2026-11\n"
    assert not ruta_gastos.exists()


def test_mayor_no_modifica_archivo_valido(ruta_gastos):
    _datos(ruta_gastos, [("2026-11-01", "a", "1.00", "x"), ("2026-11-02", "b", "2.00", "y")])
    antes = ruta_gastos.read_bytes()
    assert main(["mayor", "--mes", "2026-11"]) == 0
    assert ruta_gastos.read_bytes() == antes


def test_mayor_json_corrupto_intacto(ruta_gastos, capsys):
    ruta_gastos.write_bytes(b'{"gastos": [')
    assert main(["mayor", "--mes", "2026-11"]) == 1
    cap = capsys.readouterr()
    assert cap.err and cap.out == ""
    assert ruta_gastos.read_bytes() == b'{"gastos": ['
