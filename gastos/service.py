"""Casos de uso: registrar, resumen, exportar."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from gastos import domain, storage
from gastos.exporter import exportar_csv


def _mes(mes, hoy):
    if mes is None:
        h = hoy or date.today()
        return h.year, h.month
    return domain.parse_mes(mes)


def registrar(ruta, monto, categoria, fecha=None, nota="", hoy=None) -> domain.Gasto:
    m = domain.parse_monto(monto)
    cat = domain.normalizar_categoria(categoria)
    f = domain.parse_fecha(fecha) if fecha is not None else (hoy or date.today())
    g = domain.Gasto(f, cat, m, nota or "")
    gastos = storage.cargar(ruta)
    gastos.append(g)
    storage.guardar(ruta, gastos)
    return g


def resumen(ruta, mes=None, hoy=None) -> tuple[dict[str, Decimal], Decimal]:
    a, m = _mes(mes, hoy)
    sel = domain.filtrar_mes(storage.cargar(ruta), a, m)
    t = domain.totales_por_categoria(sel)
    return t, sum(t.values(), Decimal("0.00"))


def exportar(ruta, destino, mes=None, hoy=None) -> int:
    a, m = _mes(mes, hoy)
    d = Path(destino)
    if d.exists():
        raise domain.GastoError(f"Error: {destino} ya existe; no se sobrescribe")
    sel = domain.filtrar_mes(storage.cargar(ruta), a, m)
    exportar_csv(Path(destino), sel)
    return len(sel)


def categorias(ruta, mes=None, hoy=None):
    """Devuelve (lista ordenada, total, (año, mes)); solo lectura."""
    a, m = _mes(mes, hoy)
    sel = domain.filtrar_mes(storage.cargar(ruta), a, m)
    t: dict[str, Decimal] = {}
    for g in sel:
        c = g.categoria.strip().lower()
        t[c] = t.get(c, Decimal("0.00")) + g.monto
    return domain.ordenar_categorias(t), sum(t.values(), Decimal("0.00")), (a, m)


def listar(ruta, mes=None, categoria=None, hoy=None):
    """Devuelve (gastos ordenados, total, (año, mes)); solo lectura."""
    a, m = _mes(mes, hoy)
    sel = domain.filtrar_mes(storage.cargar(ruta), a, m)
    if categoria is not None:
        sel = domain.filtrar_categoria(sel, categoria)
    sel = domain.ordenar_por_fecha(sel)
    return sel, sum((g.monto for g in sel), Decimal("0.00")), (a, m)


def meses(ruta, categoria=None):
    """Devuelve (lista (mes, cantidad, total), total general); solo lectura."""
    sel = storage.cargar(ruta)
    if categoria is not None:
        sel = domain.filtrar_categoria(sel, categoria)
    lista = domain.agrupar_por_mes(sel)
    return lista, sum((t for _, _, t in lista), Decimal("0.00"))


def buscar(ruta, texto, mes=None):
    """Devuelve (gastos coincidentes por fecha, total); solo lectura."""
    q = texto.strip().lower()
    if not q:
        raise domain.GastoError("Error: el texto de búsqueda no puede estar vacío")
    sel = storage.cargar(ruta)
    if mes is not None:
        a, m = domain.parse_mes(mes)
        sel = domain.filtrar_mes(sel, a, m)
    sel = [g for g in sel if q in g.nota.lower() or q in g.categoria.lower()]
    sel = domain.ordenar_por_fecha(sel)
    return sel, sum((g.monto for g in sel), Decimal("0.00"))


def mayor(ruta, mes=None, hoy=None):
    """Devuelve (gasto mayor o None, (año, mes)); solo lectura."""
    a, m = _mes(mes, hoy)
    sel = domain.filtrar_mes(storage.cargar(ruta), a, m)
    best = None
    for g in sel:
        if best is None or g.monto > best.monto:
            best = g
        elif g.monto == best.monto and g.fecha < best.fecha:
            best = g
    return best, (a, m)
