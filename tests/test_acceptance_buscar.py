"""Aceptación de `gastos buscar` (US-22 a US-26)."""
import json
from pathlib import Path

from gastos.cli import main

ROOT = Path(__file__).resolve().parents[1]
G = [("2026-11-20", "ocio", "20.00", "Cine con Ana"), ("2026-09-03", "comida", "10.00", "pizza"),
     ("2026-10-10", "transporte", "3.50", "taxi al cine"), ("2026-10-12", "comida", "5.00", "")]


def _datos(ruta, items=G):
    ruta.write_text(json.dumps({"version": 1, "gastos": [
        {"fecha": f, "categoria": c, "monto": m, "nota": n} for f, c, m, n in items]}))


def test_us22_1_orden_formato_codigo(ruta_gastos, capsys):
    """US-22.1: una línea por gasto, antiguo a reciente."""
    _datos(ruta_gastos)
    assert main(["buscar", "cine"]) == 0
    l = capsys.readouterr().out.splitlines()
    assert l[:2] == ["2026-10-10 transporte 3.50 taxi al cine", "2026-11-20 ocio 20.00 Cine con Ana"]
    assert len(l) == 3


def test_us22_2_coincide_por_categoria(ruta_gastos, capsys):
    """US-22.2: coincide por categoría aunque la nota no lo contenga."""
    _datos(ruta_gastos)
    assert main(["buscar", "comida"]) == 0
    l = capsys.readouterr().out.splitlines()
    assert [x.rstrip() for x in l[:2]] == ["2026-09-03 comida 10.00 pizza", "2026-10-12 comida 5.00"]
    assert l[2] == "2 gastos, total: 15.00"


def test_us22_3_pie(ruta_gastos, capsys):
    """US-22.3: pie con cantidad y total."""
    _datos(ruta_gastos)
    main(["buscar", "cine"])
    assert capsys.readouterr().out.splitlines()[-1] == "2 gastos, total: 23.50"


def test_us22_4_todos_los_meses(ruta_gastos, capsys):
    """US-22.4: sin --mes busca en todos los meses y años."""
    _datos(ruta_gastos, [("2024-01-05", "ocio", "1.00", "taxi"), ("2026-10-05", "ocio", "2.00", "taxi")])
    main(["buscar", "taxi"])
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("2024-01-05") and out[-1] == "2 gastos, total: 3.00"


def test_us22_5_misma_fecha_orden_registro(ruta_gastos, capsys):
    """US-22.5: misma fecha, orden de registro."""
    _datos(ruta_gastos, [("2026-10-05", "ocio", "9.00", "taxi b"), ("2026-10-05", "ocio", "1.00", "taxi a"),
                         ("2026-10-01", "ocio", "2.00", "taxi")])
    main(["buscar", "taxi"])
    l = capsys.readouterr().out.splitlines()
    assert l[1].endswith("taxi b") and l[2].endswith("taxi a")


def test_us23_1_mayusculas(ruta_gastos, capsys):
    """US-23.1: ignora mayúsculas en nota y categoría."""
    _datos(ruta_gastos)
    assert main(["buscar", "CINE"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "2 gastos, total: 23.50"
    assert main(["buscar", "OcIo"]) == 0
    l = capsys.readouterr().out.splitlines()
    assert l == ["2026-11-20 ocio 20.00 Cine con Ana", "1 gastos, total: 20.00"]


def test_us23_2_filtro_mes(ruta_gastos, capsys):
    """US-23.2: --mes limita lista y suma."""
    _datos(ruta_gastos, [("2026-09-05", "a", "1.00", "taxi"), ("2026-10-07", "a", "2.50", "taxi")])
    assert main(["buscar", "taxi", "--mes", "2026-10"]) == 0
    assert capsys.readouterr().out.splitlines() == ["2026-10-07 a 2.50 taxi", "1 gastos, total: 2.50"]


def test_us23_3_mes_invalido(ruta_gastos, capsys):
    """US-23.3: mes inválido igual que resumen, código 1."""
    _datos(ruta_gastos)
    for m in ("2026-13", "abc"):
        main(["resumen", "--mes", m])
        esperado = capsys.readouterr().err
        assert esperado
        assert main(["buscar", "taxi", "--mes", m]) == 1
        cap = capsys.readouterr()
        assert cap.err == esperado and cap.out == ""


def test_us23_4_espacios(ruta_gastos, capsys):
    """US-23.4: recorta espacios del texto."""
    _datos(ruta_gastos)
    assert main(["buscar", "  taxi  "]) == 0
    assert capsys.readouterr().out.splitlines() == ["2026-10-10 transporte 3.50 taxi al cine",
                                                    "1 gastos, total: 3.50"]


def test_us24_1_sin_coincidencias(ruta_gastos, capsys):
    """US-24.1: mensaje sin coincidencias."""
    _datos(ruta_gastos)
    assert main(["buscar", "viajes"]) == 0
    assert capsys.readouterr().out == 'No hay gastos que coincidan con "viajes"\n'


def test_us24_2_texto_vacio(ruta_gastos, capsys):
    """US-24.2: texto vacío o espacios es error."""
    _datos(ruta_gastos)
    for t in ("", "   "):
        assert main(["buscar", t]) == 1
        cap = capsys.readouterr()
        assert "Error: el texto de búsqueda no puede estar vacío" in cap.err and cap.out == ""


def test_us24_3_uso(ruta_gastos, capsys):
    """US-24.3: sin texto o argumento desconocido."""
    _datos(ruta_gastos)
    assert main(["buscar"]) == 1
    assert capsys.readouterr().err
    assert main(["buscar", "taxi", "--foo"]) == 1
    assert capsys.readouterr().err


def test_us25_1_sin_archivo(ruta_gastos, capsys):
    """US-25.1: sin gastos.json no se crea."""
    assert main(["buscar", "taxi"]) == 0
    assert capsys.readouterr().out == 'No hay gastos que coincidan con "taxi"\n'
    assert not ruta_gastos.exists()


def test_us25_2_solo_lectura(ruta_gastos):
    """US-25.2: archivo idéntico byte a byte."""
    _datos(ruta_gastos)
    antes = ruta_gastos.read_bytes()
    assert main(["buscar", "taxi"]) == 0
    assert ruta_gastos.read_bytes() == antes


def test_us25_3_corrupto(ruta_gastos, capsys):
    """US-25.3: JSON corrupto, error y archivo intacto."""
    ruta_gastos.write_bytes(b"{no es json")
    assert main(["buscar", "taxi"]) == 1
    cap = capsys.readouterr()
    assert cap.err and cap.out == ""
    assert ruta_gastos.read_bytes() == b"{no es json"


def test_us26_1_readme():
    """US-26.1: README documenta buscar."""
    t = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "gastos buscar cine" in t and "gastos buscar taxi --mes 2026-10" in t
    assert any("buscar" in l and "resumen" in l and "exportar" in l for l in t.splitlines())


def test_us26_2_changelog():
    """US-26.2: CHANGELOG en Sin publicar, 0.1.0 intacto."""
    t = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    sin, _, resto = t.partition("## [0.1.0]")
    assert "buscar" in sin and "buscar" not in resto
    assert "## [Sin publicar]" in sin


def test_us26_3_suite_existe():
    """US-26.3: existen pruebas de buscar."""
    assert (ROOT / "tests" / "test_buscar.py").exists()
