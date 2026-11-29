import json

from gastos.cli import main

G = [("2026-11-20", "ocio", "20.00", "Cine con Ana"), ("2026-09-03", "comida", "10.00", "pizza"),
     ("2026-10-10", "transporte", "3.50", "taxi al cine"), ("2026-10-12", "comida", "5.00", "")]


def _datos(tmp_path, monkeypatch, gastos=G):
    f = tmp_path / "gastos.json"
    monkeypatch.setenv("GASTOS_FILE", str(f))
    if gastos is not None:
        f.write_text(json.dumps({"version": 1, "gastos": [
            {"fecha": a, "categoria": b, "monto": c, "nota": d} for a, b, c, d in gastos]}))
    return f


def test_orden_nota_pie(tmp_path, monkeypatch, capsys):
    _datos(tmp_path, monkeypatch)
    assert main(["buscar", "cine"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "2026-10-10 transporte 3.50 taxi al cine", "2026-11-20 ocio 20.00 Cine con Ana",
        "2 gastos, total: 23.50"]


def test_categoria_mayusculas_mes_y_espacios(tmp_path, monkeypatch, capsys):
    _datos(tmp_path, monkeypatch)
    main(["buscar", "COMIDA"])
    assert capsys.readouterr().out.splitlines()[-1] == "2 gastos, total: 15.00"
    main(["buscar", "  CINE  ", "--mes", "2026-10"])
    assert capsys.readouterr().out.splitlines()[-1] == "1 gastos, total: 3.50"


def test_sin_coincidencias_y_errores(tmp_path, monkeypatch, capsys):
    f = _datos(tmp_path, monkeypatch, None)
    assert main(["buscar", "viajes"]) == 0
    assert capsys.readouterr().out == 'No hay gastos que coincidan con "viajes"\n'
    assert not f.exists()
    assert main(["buscar", "  "]) == 1
    assert "el texto de búsqueda no puede estar vacío" in capsys.readouterr().err
    assert main(["buscar", "x", "--mes", "2026-13"]) == 1
    assert main(["buscar"]) == 1
    assert main(["buscar", "x", "--foo"]) == 1


def test_solo_lectura_y_corrupto(tmp_path, monkeypatch, capsys):
    f = _datos(tmp_path, monkeypatch)
    antes = f.read_bytes()
    main(["buscar", "cine"])
    assert f.read_bytes() == antes
    f.write_bytes(b"{no es json")
    assert main(["buscar", "taxi"]) == 1
    assert f.read_bytes() == b"{no es json"
