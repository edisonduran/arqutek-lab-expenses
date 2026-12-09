import json

import pytest

pytest.importorskip("tabulate")

from gastos.cli import main


def _reg(args):
    assert main(["registrar", *args]) == 0


@pytest.fixture
def env(tmp_path, monkeypatch):
    f = tmp_path / "gastos.json"
    monkeypatch.setenv("GASTOS_FILE", str(f))
    return f


def test_formato_alineacion_y_orden(env, capsys):
    _reg(["20", "ocio", "--fecha", "2026-11-20", "--nota", "cine"])
    _reg(["10", "comida", "--fecha", "2026-11-03"])
    _reg(["3.5", "transporte", "--fecha", "2026-11-10", "--nota", "taxi"])
    _reg(["7.25", "comida", "--fecha", "2026-10-05"])
    capsys.readouterr()
    assert main(["tabla", "--mes", "2026-11"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["Fecha", "Categoría", "Monto", "Nota"]
    assert set(lines[1]) == {"-", " "}
    assert [l.split()[0] for l in lines[2:]] == ["2026-11-03", "2026-11-10", "2026-11-20"]
    assert len(lines) == 5
    assert lines[0].index("Monto") + 5 == lines[2].index("10.00") + 5


def test_empate_fecha(env, capsys):
    _reg(["1", "a", "--fecha", "2026-11-03"])
    _reg(["2", "b", "--fecha", "2026-11-03"])
    capsys.readouterr()
    main(["tabla", "--mes", "2026-11"])
    out = capsys.readouterr().out
    assert out.index(" a ") < out.index(" b ")


def test_mes_vacio_no_crea(env, capsys):
    assert main(["tabla", "--mes", "2026-09"]) == 0
    assert capsys.readouterr().out.strip() == "No hay gastos en 2026-09"
    assert not env.exists()


def test_errores(env, capsys):
    assert main(["tabla", "--mes", "2026-13"]) == 1
    assert main(["tabla", "--mes", "abc"]) == 1
    assert main(["tabla", "--foo"]) == 1
    assert capsys.readouterr().err


def test_solo_lectura_y_corrupto(env):
    _reg(["1", "a", "--fecha", "2026-11-03"])
    antes = env.read_bytes()
    main(["tabla", "--mes", "2026-11"])
    assert env.read_bytes() == antes
    env.write_bytes(b"{no es json")
    assert main(["tabla"]) == 1
    assert env.read_bytes() == b"{no es json"
