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


def test_landing_static_files_exist(anon_client):
    html = _landing_html(anon_client)
    paths = sorted(set(re.findall(r"/static/sito/[\w./-]+", html)))
    assert paths

    for path in paths:
        res = anon_client.get(path)
        assert res.status_code == 200, path
        res.close()
