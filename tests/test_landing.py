"""Pagina pubblica di approfittoffro.it.

L'app è pubblica su App Store e Google Play: la pagina deve dirlo e non deve più
parlare di beta, perché i motori di ricerca riassumono quello che leggono qui.
"""
import json
import re

APP_STORE = "https://apps.apple.com/it/app/approfittoffro/id6833612760"
GOOGLE_PLAY = "https://play.google.com/store/apps/details?id=com.mellutecno.approfittoffro"


def _landing_html(client):
    res = client.get("/")
    assert res.status_code == 200
    return res.get_data(as_text=True)


def test_landing_links_both_stores(anon_client):
    html = _landing_html(anon_client)

    assert APP_STORE in html
    assert GOOGLE_PLAY in html
    assert "iPhone" in html
    assert "Android" in html


def test_landing_has_no_beta_wording(anon_client):
    html = _landing_html(anon_client).lower()

    assert "beta" not in html


def test_landing_structured_data_lists_both_stores(anon_client):
    html = _landing_html(anon_client)
    block = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    assert block is not None

    graph = json.loads(block.group(1))["@graph"]
    mobile_app = next(node for node in graph if node["@type"] == "MobileApplication")

    assert mobile_app["installUrl"] == [APP_STORE, GOOGLE_PLAY]
    assert "iOS" in mobile_app["operatingSystem"]
    assert "Android" in mobile_app["operatingSystem"]


def test_email_verification_message_is_shown_on_landing(anon_client, make_user):
    make_user(verificato=False, verification_token="token-di-prova")

    res = anon_client.get("/verify/token-di-prova", follow_redirects=True)
    html = res.get_data(as_text=True)

    assert res.status_code == 200
    assert "Email verificata con successo! Ora puoi accedere." in html
    assert APP_STORE in html
    assert GOOGLE_PLAY in html


def test_invalid_verification_link_is_explained_on_landing(anon_client):
    res = anon_client.get("/verify/link-che-non-esiste", follow_redirects=True)

    assert res.status_code == 200
    assert "Link di verifica non valido o già utilizzato." in res.get_data(as_text=True)


def test_old_web_pages_do_not_ask_to_log_in_on_landing(anon_client):
    res = anon_client.get("/people", follow_redirects=True)

    assert res.status_code == 200
    assert "Devi effettuare il login" not in res.get_data(as_text=True)


def test_landing_static_files_exist(anon_client):
    html = _landing_html(anon_client)
    paths = sorted(set(re.findall(r"/static/sito/[\w./-]+", html)))
    assert paths

    for path in paths:
        res = anon_client.get(path)
        assert res.status_code == 200, path
        res.close()
