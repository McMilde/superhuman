"""«Spart» regnes i øl (0,5 l Isbjørn Lite ≈ 140 kcal) og per hele uke (man–søn)."""
from datetime import date

import pytest

import livsstil


def _sett(db, dato, alkohol=False, ol=None):
    livsstil.lagre_dagssjekk(db, dato, False, alkohol, ol, False, False, "")


def test_bare_hele_uker_teller(db):
    livsstil.lagre_alkohol_utgangspunkt(db, 14, 40)
    _sett(db, "2026-11-16")
    _sett(db, "2026-11-21", True, 2)
    _sett(db, "2026-11-24", True, 3)          # denne uka – trekkes ikke fra ennå
    s = livsstil.alkohol_spart(db, date(2026, 11, 26))
    assert s["enheter_spart"] == 12           # 14 − 2 for uka 16.–22.
    assert s["kr"] == 480 and s["kalorier"] == 12 * 140
    assert s["denne_uka_brukt"] == 3 and s["vanlig_per_uke"] == 14
    assert s["til_dato"] == "2026-11-22"


def test_forste_uke_teller_bare_dager_etter_start(db):
    livsstil.lagre_alkohol_utgangspunkt(db, 14, 40)
    _sett(db, "2026-11-19")                   # torsdag – start midt i uka
    s = livsstil.alkohol_spart(db, date(2026, 11, 23))
    assert s["enheter_spart"] == 8            # 4 dager × 2 øl


def test_ingen_hel_uke_ennaa(db):
    livsstil.lagre_alkohol_utgangspunkt(db, 14, 40)
    _sett(db, "2026-11-23", True, 2)
    s = livsstil.alkohol_spart(db, date(2026, 11, 25))
    assert s["enheter_spart"] == 0 and s["til_dato"] is None and s["denne_uka_brukt"] == 2


def test_kalorier_per_ol():
    assert livsstil.KALORIER_PER_OL == 140
