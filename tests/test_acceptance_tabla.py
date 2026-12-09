"""Pruebas de aceptación US-32..US-36 (comando tabla)."""
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest
from tabulate import tabulate

from gastos import service
from gastos.cli import main

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture
def env(tmp_path, monkeypatch):
    f = tmp_path / "gastos.json"
    monkeypatch.setenv("GASTOS_FILE", str(f))

    class FakeDate(date):
        @classmethod
        def today(cls):
            return date(2026, 11, 15)

    monkeypatch.setattr(service, "date", FakeDate)
    return f


def _reg(*args):
    assert main(["registrar", *args]) == 0


def _datos():
    _reg("20.00", "ocio", "--fecha", "2026-11-20", "--nota", "cine")
    _reg("10", "comida", "--fecha", "2026-11-03")
    _reg("3.5", "transporte", "--fecha", "2026-11-10", "--nota", "taxi")
    _reg("7.25", "comida", "--fecha", "2026-10-05", "--nota", "pan")


ESPERADA = tabulate(
    [("2026-11-03", "comida", "10.00", ""),
     ("2026-11-10", "transporte", "3.50", "taxi"),
     ("2026-11-20", "ocio", "20.00", "cine")],
    headers=["Fecha", "Categoría", "Monto", "Nota"], tablefmt="simple",
    disable_numparse=True, colalign=("left", "left", "right", "left"))


def test_us32_salida_tabulate_simple(env, capsys):
    _datos()
    capsys.readouterr()
    assert main(["tabla"]) == 0
    out = capsys.readouterr().out
    assert out.rstrip("\n") == ESPERADA.rstrip("\n")


def test_us32_cabeceras_y_filas(env, capsys):
    _datos()
    capsys.readouterr()
    main(["tabla"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["Fecha", "Categoría", "Monto", "Nota"]
    assert re.fullmatch(r"[- ]+", lines[1])
    assert [l.split()[0] for l in lines[2:]] == ["2026-11-03", "2026-11-10", "2026-11-20"]
    assert "2026-10-05" not in "\n".join(lines)


def test_us32_monto_dos_decimales_derecha(env, capsys):
    _datos()
    capsys.readouterr()
    main(["tabla"])
    lines = capsys.readouterr().out.splitlines()
    fin = lines[0].index("Monto") + len("Monto")
    for fila, monto in zip(lines[2:], ["10.00", "3.50", "20.00"]):
        assert fila[:fin].rstrip().endswith(monto)
    # Nota vacía en la fila sin nota
    assert lines[2].rstrip().endswith("10.00")
    # Fecha y categoría a la izquierda
    assert lines[2].startswith("2026-11-03")
    assert lines[3].startswith("2026-11-10")


def test_us32_empate_fecha_orden_registro(env, capsys):
    _reg("1", "aaa", "--fecha", "2026-11-03")
    _reg("2", "zzz", "--fecha", "2026-11-03")
    capsys.readouterr()
    main(["tabla"])
    out = capsys.readouterr().out
    assert out.index("aaa") < out.index("zzz")
    d = json.loads(env.read_text())
    d["gastos"].reverse()
    env.write_text(json.dumps(d))
    capsys.readouterr()
    main(["tabla"])
    out = capsys.readouterr().out
    assert out.index("zzz") < out.index("aaa")


def test_us32_mes_octubre(env, capsys):
    _datos()
    capsys.readouterr()
    assert main(["tabla", "--mes", "2026-10"]) == 0
    out = capsys.readouterr().out
    assert "2026-10-05" in out and "7.25" in out and "pan" in out
    assert "2026-11" not in out


def test_us32_sin_pie_ni_total(env, capsys):
    _datos()
    capsys.readouterr()
    main(["tabla"])
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 5
    assert "total" not in out.lower()
    assert "gastos" not in out.lower()


def test_us33_mes_vacio(env, capsys):
    _datos()
    capsys.readouterr()
    assert main(["tabla", "--mes", "2026-09"]) == 0
    cap = capsys.readouterr()
    assert cap.out == "No hay gastos en 2026-09\n"
    assert "Fecha" not in cap.out


def test_us33_sin_archivo(env, capsys):
    assert main(["tabla", "--mes", "2026-09"]) == 0
    assert capsys.readouterr().out == "No hay gastos en 2026-09\n"


@pytest.mark.parametrize("mes", ["2026-13", "abc"])
def test_us33_mes_invalido_igual_que_listar(env, capsys, mes):
    assert main(["listar", "--mes", mes]) == 1
    esperado = capsys.readouterr().err
    assert esperado
    assert main(["resumen", "--mes", mes]) == 1
    assert capsys.readouterr().err == esperado
    assert main(["tabla", "--mes", mes]) == 1
    cap = capsys.readouterr()
    assert cap.err == esperado
    assert cap.out == ""


def test_us33_argumento_desconocido(env, capsys):
    assert main(["tabla", "--foo"]) == 1
    cap = capsys.readouterr()
    assert cap.err
    assert cap.out == ""


def test_us34_sin_archivo_no_se_crea(env):
    assert main(["tabla"]) == 0
    assert not env.exists()


def test_us34_archivo_valido_intacto(env):
    _datos()
    antes = env.read_bytes()
    assert main(["tabla"]) == 0
    assert main(["tabla", "--mes", "2026-10"]) == 0
    assert env.read_bytes() == antes


def test_us34_json_corrupto(env, capsys):
    env.write_bytes(b"{no es json")
    assert main(["listar"]) == 1
    esperado = capsys.readouterr().err
    assert esperado
    assert main(["tabla"]) == 1
    cap = capsys.readouterr()
    assert cap.err == esperado
    assert cap.out == ""
    assert env.read_bytes() == b"{no es json"


def test_us35_pyproject_dependencias():
    import tomllib
    data = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["dependencies"] == ["tabulate==0.10.0"]
    assert data["project"]["optional-dependencies"]["test"] == ["pytest"]


def test_us35_tabulate_instalado():
    from importlib.metadata import version
    assert version("tabulate") == "0.10.0"


def test_us36_readme_y_changelog():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert "gastos tabla" in readme
    assert "gastos tabla --mes 2026-10" in readme
    assert "tabulate" in readme and "única dependencia" in readme
    ch = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
    sin, _, resto = ch.partition("[Sin publicar]")
    assert resto
    nuevo, _, viejo = resto.partition("[0.1.0]")
    assert "tabla" in nuevo and "tabulate" in nuevo
    assert "tabla" not in viejo.lower().split("## ")[0]


def test_us32_cli_subproceso(tmp_path):
    f = tmp_path / "gastos.json"
    env = {"GASTOS_FILE": str(f), "PATH": "/usr/bin:/bin"}
    r = subprocess.run([sys.executable, "-m", "gastos", "tabla", "--mes", "2026-09"],
                       capture_output=True, text=True, cwd=RAIZ, env=env)
    if "No module named gastos.__main__" in r.stderr:
        pytest.skip("sin __main__")
    assert r.returncode == 0
    assert r.stdout == "No hay gastos en 2026-09\n"
