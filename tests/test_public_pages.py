"""Pagine pubbliche oltre alla landing: documenti legali e recupero password.

Hanno lo stesso aspetto del sito (static/sito/documento.css). La data scritta nei
documenti è legata alla versione salvata nel server: se cambia l'una, va
cambiata anche l'altra.
"""
import html
import re

import pytest

import app as app_module
from models import LEGAL_PRIVACY_VERSION, LEGAL_TERMS_VERSION, User, db

LEGAL_PAGES = (
    "/static/privacy_policy.html",
    "/static/terms_and_conditions.html",
    "/static/community_rules.html",
)
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre")
TOKEN = "codice-di-prova"


def _data_in_pagina(versione):
    anno, mese, giorno = (int(parte) for parte in versione.split("-"))
    return f"Ultimo aggiornamento: {giorno} {MESI[mese - 1]} {anno}"


def _html(res):
    assert res.status_code == 200, res.request.path
    testo = html.unescape(res.get_data(as_text=True))
    res.close()
    return testo


def _site_files_exist(client, page):
    for path in sorted(set(re.findall(r"/static/sito/[\w./-]+", page))):
        res = client.get(path)
        assert res.status_code == 200, path
        res.close()


def _user_with_reset_link(make_user):
    return make_user(password_reset_token=TOKEN, password_reset_sent_at=app_module.local_now())


@pytest.mark.parametrize("path", LEGAL_PAGES)
def test_legal_page_has_the_site_look(anon_client, path):
    page = _html(anon_client.get(path))
    assert "/static/sito/documento.css" in page
    assert "wordmark-web.png" not in page
    _site_files_exist(anon_client, page)


def test_legal_pages_show_the_version_saved_on_the_server(anon_client):
    assert _data_in_pagina(LEGAL_PRIVACY_VERSION) in _html(anon_client.get(LEGAL_PAGES[0]))
    assert _data_in_pagina(LEGAL_TERMS_VERSION) in _html(anon_client.get(LEGAL_PAGES[1]))


def test_reset_page_explains_an_invalid_link(anon_client):
    page = _html(anon_client.get("/reset-password/non-esiste"))
    assert "Questo link non e' piu' valido" in page
    assert 'name="password"' not in page
    _site_files_exist(anon_client, page)


def test_reset_page_shows_the_form_for_a_valid_link(anon_client, make_user):
    _user_with_reset_link(make_user)
    page = _html(anon_client.get(f"/reset-password/{TOKEN}"))
    assert 'name="password"' in page and 'name="confirm_password"' in page
    assert "Salva nuova password" in page
    _site_files_exist(anon_client, page)


def test_reset_page_reports_passwords_that_do_not_match(anon_client, make_user):
    _user_with_reset_link(make_user)
    page = _html(anon_client.post(
        f"/reset-password/{TOKEN}",
        data={"password": "nuova-123", "confirm_password": "altra-456"},
    ))
    assert "Le due password non coincidono." in page
    assert 'name="confirm_password"' in page


def test_reset_page_saves_the_new_password(anon_client, make_user):
    user_id = _user_with_reset_link(make_user).id
    page = _html(anon_client.post(
        f"/reset-password/{TOKEN}",
        data={"password": "nuova-123", "confirm_password": "nuova-123"},
    ))
    assert "Password aggiornata con successo." in page
    db.session.expire_all()
    user = db.session.get(User, user_id)
    assert user.check_password("nuova-123")
    assert not user.password_reset_token
