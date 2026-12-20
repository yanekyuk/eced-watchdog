"""Unit tests for dynamic JSF form discovery and pagination safety guards in fetcher.py."""

from __future__ import annotations

import unittest
from datetime import date, timedelta
from unittest import mock

from bs4 import BeautifulSoup

from eced_watchdog.fetcher import (
    _DEFAULT_END_INPUT,
    _DEFAULT_PROVINCE_BASE,
    _DEFAULT_SEARCH_BUTTON,
    _DEFAULT_START_INPUT,
    _discover_search_form,
    _filter_page_rows,
    _parse_table_rows,
    fetch_announcements,
)


def _row_html(ri: int, ann_date_tr: str, btn_suffix: str = "j_idt71", name: str = "Test Proj") -> str:
    return (
        f'<tr data-ri="{ri}">'
        f"<td>İZMİR</td>"
        f"<td>ALİAĞA</td>"
        f"<td>{name} {ri}</td>"
        f"<td>Firma A</td>"
        f"<td>Enerji</td>"
        f"<td>GES</td>"
        f"<td>ÇED Süreci Başlayan</td>"
        f"<td>{ann_date_tr}</td>"
        f"<td>Ek-2</td>"
        f'<td><button id="form:duyurTable:{ri}:{btn_suffix}" type="button">Detay</button></td>'
        f"</tr>"
    )


def _table_update_xml(rows_html: str, total_records: int, view_state: str = "vs2") -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<partial-response><changes>"
        '<update id="form:duyurTable"><![CDATA['
        f"<div>toplam {total_records} kayıt</div>"
        f'<tbody id="form:duyurTable_data">{rows_html}</tbody>'
        "]]></update>"
        f'<update id="j_id1:javax.faces.ViewState:0"><![CDATA[{view_state}]]></update>'
        "</changes></partial-response>"
    )


def _detail_update_xml(name: str, view_state: str = "vs3") -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<partial-response><changes>"
        '<update id="form:duyuru-detay-dialog"><![CDATA['
        f"<div>Detay: {name}</div>"
        "]]></update>"
        f'<update id="j_id1:javax.faces.ViewState:0"><![CDATA[{view_state}]]></update>'
        "</changes></partial-response>"
    )


class _FakeResponse:
    def __init__(self, text: str, status_code: int = 200) -> None:
        self.text = text
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class TestFetcherFormAndGuards(unittest.TestCase):
    def test_discover_search_form_shifted_ids(self) -> None:
        html = """
        <html><body>
          <form id="form">
            <input type="hidden" name="javax.faces.ViewState" value="vs0" />
            <fieldset id="form:duyuru-arama-fieldset">
              <input type="text" name="form:duyuru-arama-fieldset:j_idt21" value="abc" />
              <label for="form:duyuru-arama-fieldset:j_idt25">Başlangıç Tarihi</label>
              <span class="ui-calendar">
                <input id="form:duyuru-arama-fieldset:j_idt25_input" name="form:duyuru-arama-fieldset:j_idt25_input" class="hasDatepicker" value="" />
              </span>
              <label for="form:duyuru-arama-fieldset:j_idt26">Bitiş Tarihi</label>
              <span class="ui-calendar">
                <input id="form:duyuru-arama-fieldset:j_idt26_input" name="form:duyuru-arama-fieldset:j_idt26_input" class="hasDatepicker" value="" />
              </span>
              <label for="form:duyuru-arama-fieldset:j_idt28_input">İl</label>
              <input id="form:duyuru-arama-fieldset:j_idt28_input" name="form:duyuru-arama-fieldset:j_idt28_input" value="" />
              <input type="hidden" id="form:duyuru-arama-fieldset:j_idt28_hinput" name="form:duyuru-arama-fieldset:j_idt28_hinput" value="" />
              <label for="form:duyuru-arama-fieldset:duyuru-ilce_input">İlçe</label>
              <input id="form:duyuru-arama-fieldset:duyuru-ilce_hinput" name="form:duyuru-arama-fieldset:duyuru-ilce_hinput" value="" />
              <select name="form:duyurTable_rppDD">
                <option value="10" selected="selected">10</option>
                <option value="25">25</option>
              </select>
              <button id="form:duyuru-arama-fieldset:j_idt48" type="reset">Temizle</button>
              <button id="form:duyuru-arama-fieldset:j_idt49" type="submit">Ara</button>
            </fieldset>
          </form>
        </body></html>
        """
        info = _discover_search_form(BeautifulSoup(html, "lxml"))
        self.assertEqual(info["start_input"], "form:duyuru-arama-fieldset:j_idt25_input")
        self.assertEqual(info["end_input"], "form:duyuru-arama-fieldset:j_idt26_input")
        self.assertEqual(info["province_base"], "form:duyuru-arama-fieldset:j_idt28")
        self.assertEqual(info["search_button"], "form:duyuru-arama-fieldset:j_idt49")
        self.assertEqual(info["base_fields"]["form:duyuru-arama-fieldset:j_idt21"], "abc")
        self.assertEqual(info["base_fields"]["form:duyurTable_rppDD"], "10")
        self.assertNotIn("javax.faces.ViewState", info["base_fields"])

    def test_discover_search_form_fallback_when_absent(self) -> None:
        info = _discover_search_form(BeautifulSoup("<html><body></body></html>", "lxml"))
        self.assertEqual(info["start_input"], _DEFAULT_START_INPUT)
        self.assertEqual(info["end_input"], _DEFAULT_END_INPUT)
        self.assertEqual(info["province_base"], _DEFAULT_PROVINCE_BASE)
        self.assertEqual(info["search_button"], _DEFAULT_SEARCH_BUTTON)
        self.assertIn("form", info["base_fields"])

    def test_parse_table_rows_shifted_button_id(self) -> None:
        html = f'<tbody id="form:duyurTable_data">{_row_html(0, "20.12.2026", btn_suffix="j_idt71")}</tbody>'
        rows = _parse_table_rows(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["button_id"], "form:duyurTable:0:j_idt71")
        self.assertEqual(rows[0]["announcement_date_tr"], "20.12.2026")

    def test_filter_page_rows_cases(self) -> None:
        start = date(2026, 12, 13)

        in_w, stale = _filter_page_rows(
            [{"announcement_date_tr": "20.12.2026"}, {"announcement_date_tr": "13.12.2026"}],
            start,
        )
        self.assertEqual(len(in_w), 2)
        self.assertFalse(stale)

        in_w, stale = _filter_page_rows(
            [{"announcement_date_tr": "15.12.2026"}, {"announcement_date_tr": "12.12.2026"}],
            start,
        )
        self.assertEqual(len(in_w), 1)
        self.assertFalse(stale)

        in_w, stale = _filter_page_rows(
            [{"announcement_date_tr": "10.12.2026"}, {"announcement_date_tr": "01.12.2026"}],
            start,
        )
        self.assertEqual(len(in_w), 0)
        self.assertTrue(stale)

        in_w, stale = _filter_page_rows(
            [{"announcement_date_tr": "N/A"}, {"announcement_date_tr": ""}],
            start,
        )
        self.assertEqual(len(in_w), 2)
        self.assertFalse(stale)

    def test_fetch_announcements_stops_on_two_stale_pages(self) -> None:
        today = date.today()
        in_win_1 = today.strftime("%d.%m.%Y")
        in_win_2 = (today - timedelta(days=3)).strftime("%d.%m.%Y")
        older_1 = (today - timedelta(days=10)).strftime("%d.%m.%Y")
        older_2 = (today - timedelta(days=20)).strftime("%d.%m.%Y")

        landing_html = """
        <html><body>
          <form id="form">
            <input type="hidden" name="javax.faces.ViewState" value="vs1" />
            <fieldset id="form:duyuru-arama-fieldset">
              <label for="form:duyuru-arama-fieldset:j_idt25_input">Başlangıç</label>
              <input id="form:duyuru-arama-fieldset:j_idt25_input" name="form:duyuru-arama-fieldset:j_idt25_input" class="hasDatepicker" value="" />
              <label for="form:duyuru-arama-fieldset:j_idt26_input">Bitiş</label>
              <input id="form:duyuru-arama-fieldset:j_idt26_input" name="form:duyuru-arama-fieldset:j_idt26_input" class="hasDatepicker" value="" />
              <button id="form:duyuru-arama-fieldset:j_idt49" type="submit">Ara</button>
            </fieldset>
          </form>
        </body></html>
        """

        pages = {
            "2": _table_update_xml(
                _row_html(2, in_win_2, name="MixedIn") + _row_html(3, older_1, name="MixedOld"),
                133965,
            ),
            "4": _table_update_xml(
                _row_html(4, older_1, name="StaleA") + _row_html(5, older_2, name="StaleB"),
                133965,
            ),
            "6": _table_update_xml(
                _row_html(6, older_2, name="StaleC") + _row_html(7, older_2, name="StaleD"),
                133965,
            ),
            "8": _table_update_xml(
                _row_html(8, older_2, name="ShouldNotFetch") + _row_html(9, older_2, name="ShouldNotFetch"),
                133965,
            ),
        }

        detail_calls: list[str] = []
        pagination_offsets: list[str] = []
        search_payloads: list[dict[str, str]] = []

        class _FakeClient:
            def __init__(self, *args, **kwargs) -> None:
                pass

            def get(self, url: str) -> _FakeResponse:
                return _FakeResponse(landing_html)

            def post(self, url: str, headers=None, data=None) -> _FakeResponse:
                src = data.get("javax.faces.source", "")
                if src == "form:duyuru-arama-fieldset:j_idt49":
                    search_payloads.append(dict(data))
                    return _FakeResponse(
                        _table_update_xml(
                            _row_html(0, in_win_1, name="P1A") + _row_html(1, in_win_2, name="P1B"),
                            133965,
                        )
                    )
                if src == "form:duyurTable":
                    off = data["form:duyurTable_first"]
                    pagination_offsets.append(off)
                    return _FakeResponse(pages[off])
                if src.startswith("form:duyurTable:"):
                    detail_calls.append(src)
                    return _FakeResponse(_detail_update_xml(src))
                raise AssertionError(f"Unexpected POST source: {src}")

            def close(self) -> None:
                pass

        with (
            mock.patch("eced_watchdog.fetcher.httpx.Client", _FakeClient),
            mock.patch("eced_watchdog.fetcher.time.sleep", return_value=None),
        ):
            results = fetch_announcements(days=7, delay_sec=0.0)

        self.assertEqual(len(search_payloads), 1)
        self.assertIn("form:duyuru-arama-fieldset:j_idt25_input", search_payloads[0])
        self.assertIn("form:duyuru-arama-fieldset:j_idt26_input", search_payloads[0])
        self.assertEqual(pagination_offsets, ["2", "4", "6"])
        self.assertEqual(len(detail_calls), 3)
        self.assertEqual(len(results), 3)
        self.assertEqual(
            [r["project_name"] for r in results],
            ["P1A 0", "P1B 1", "MixedIn 2"],
        )


if __name__ == "__main__":
    unittest.main()
