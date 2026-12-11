"""Ingen kryss på alkohol = ingen alkohol – også på dager som står helt tomme."""
from datetime import date, timedelta

import livsstil


def _sett(db, dato, alkohol=False, enheter=None, fastet=False):
    livsstil.lagre_dagssjekk(db, dato, fastet, alkohol, enheter, False, False, "")


def _oura(db, dato, verdi):
    db.execute("INSERT OR REPLACE INTO oura_malinger (dato, type, verdi) VALUES (?, 'restitusjon_score', ?)", (dato, verdi))
    db.commit()


def test_tomme_hverdager_teller_som_alkoholfrie(db):
    _sett(db, "2026-11-30", fastet=True)  # mandag, registrert
    # tirsdag–torsdag helt tomme
    assert livsstil.rekke_status(db, date(2026, 12, 4))["naa"] == 4


def test_dagens_tomme_dag_teller_ikke_ennaa(db):
    _sett(db, "2026-11-30")
    assert livsstil.rekke_status(db, date(2026, 12, 1))["naa"] == 1


def test_alkoholdag_er_fortsatt_glipp(db):
    _sett(db, "2026-11-30")
    _sett(db, "2026-12-01", alkohol=True, enheter=2)
    _sett(db, "2026-12-03", alkohol=True, enheter=2)  # to glipper innen en uke
    assert livsstil.rekke_status(db, date(2026, 12, 4))["naa"] == 0


def test_ingen_registrering_ingen_rekke(db):
    assert livsstil.rekke_status(db, date(2026, 12, 4))["naa"] == 0


def test_effekt_bruker_tomme_dager_som_uten_alkohol(db):
    start = date(2026, 10, 1)
    _sett(db, start.isoformat())
    for i in range(12):
        d = start + timedelta(days=i)
        if i in (1, 3, 5, 7, 9):
            _sett(db, d.isoformat(), alkohol=True, enheter=3)
        _oura(db, (d + timedelta(days=1)).isoformat(), 60 if i in (1, 3, 5, 7, 9) else 80)
    e = livsstil.alkohol_effekt(db, date(2026, 10, 20))
    assert e["nok_data"] is True and e["dager_med"] == 5 and e["dager_uten"] == 7


def test_spart_teller_tomme_dager(db):
    livsstil.lagre_alkohol_utgangspunkt(db, 14, 40)
    _sett(db, "2026-11-16")
    _sett(db, "2026-11-21", alkohol=True, enheter=2)
    s = livsstil.alkohol_spart(db, date(2026, 11, 22))  # 16.–22. = 7 dager, 22. tom (i dag) teller ikke
    assert s["dager"] == 6 and s["enheter_spart"] == 10


def test_ukestatistikk_tomme_hverdager_alkoholfrie(db):
    _sett(db, "2026-11-16")
    _sett(db, "2026-11-18", alkohol=True, enheter=2)
    st = livsstil.ukestatistikk(db, date(2026, 11, 16), date(2026, 11, 25))
    assert st["alkoholfrie_hverdager"] == 3 and st["registrerte_hverdager"] == 4


def test_historikk_prosent_med_tomme_dager(client, db):
    i_dag = livsstil.i_dag_oslo()
    mandag = livsstil.mandag_for(i_dag) - timedelta(days=7)
    _sett(db, mandag.isoformat())
    _sett(db, (mandag + timedelta(days=1)).isoformat(), alkohol=True, enheter=2)
    # resten av hverdagene tomme → alkoholfrie
    prosent = client.get("/api/historikk").json["stats"]["alkoholfrie_hverdager_prosent"]
    assert 50 < prosent < 100
