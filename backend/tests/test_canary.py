"""The live canary's judgement, tested offline. See scripts/canary.py and ADR-0028.

The canary itself only runs against the live sources, so what is tested here
is everything it decides once the responses are in: that the committed cases
compared with themselves are clean, and that each kind of change a source can
make is reported with the source's name.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

from tests import goldens

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import canary  # noqa: E402


def _expected() -> dict[str, dict]:
    return {case: json.loads(goldens.expected_path(case).read_text(encoding="utf-8"))
            for case in goldens.CASES}


@pytest.fixture
def recorded():
    return {case: block["news"] for case, block in _expected().items()}


@pytest.fixture
def fresh(recorded):
    return copy.deepcopy(recorded)


def _named(findings) -> set[tuple[str, str]]:
    return {(f.check, f.source) for f in findings}


class TestNewsDrift:
    def test_the_recording_does_not_drift_from_itself(self, recorded, fresh):
        assert canary.news_drift(recorded, fresh) == []

    def test_an_ordinary_night_is_not_drift(self, recorded, fresh):
        fresh["aapl"]["FINVIZ"] = fresh["aapl"]["FINVIZ"][:40]
        fresh["aapl"]["GOOGLE_NEWS"] = fresh["aapl"]["GOOGLE_NEWS"] * 2
        fresh["aapl"]["WIRES"] = fresh["aapl"]["NASDAQ"][:1]
        assert canary.news_drift(recorded, fresh) == []

    def test_a_source_that_went_quiet_is_named(self, recorded, fresh):
        del fresh["aapl"]["FINVIZ"]
        (finding,) = canary.news_drift(recorded, fresh)
        assert (finding.check, finding.source) == ("drift/aapl", "FINVIZ")
        assert "0 articles" in finding.what and "100" in finding.what

    def test_a_collapsed_count_is_named(self, recorded, fresh):
        fresh["aapl"]["GOOGLE_NEWS"] = fresh["aapl"]["GOOGLE_NEWS"][:2]
        assert _named(canary.news_drift(recorded, fresh)) == {("drift/aapl", "GOOGLE_NEWS")}

    def test_an_exploded_count_is_named(self, recorded, fresh):
        fresh["shel"]["YAHOO_RSS"] = fresh["shel"]["YAHOO_RSS"] * 10
        assert _named(canary.news_drift(recorded, fresh)) == {("drift/shel", "YAHOO_RSS")}

    def test_a_thin_source_may_miss_one_case_but_not_all(self, recorded, fresh):
        assert canary.count_range(len(recorded["aapl"]["BING_NEWS"]))[0] == 0
        fresh["aapl"]["BING_NEWS"] = []
        assert canary.news_drift(recorded, fresh) == []
        fresh["shel"]["BING_NEWS"] = []
        assert _named(canary.news_drift(recorded, fresh)) == {("drift", "BING_NEWS")}

    @pytest.mark.parametrize("field", canary.CORE_FIELDS)
    def test_one_article_missing_a_core_field_is_named(self, recorded, fresh, field):
        fresh["aapl"]["NASDAQ"][3][field] = None
        (finding,) = canary.news_drift(recorded, fresh)
        assert finding.source == "NASDAQ" and f"`{field}`" in finding.what

    def test_a_field_the_source_used_to_fill_is_named_when_it_empties(self, recorded, fresh):
        for article in fresh["aapl"]["NASDAQ"]:
            article["description"] = None
        (finding,) = canary.news_drift(recorded, fresh)
        assert finding.source == "NASDAQ" and "`description`" in finding.what

    def test_a_field_the_source_never_filled_is_not_drift(self, recorded, fresh):
        assert not any(a["description"] for a in recorded["aapl"]["FINVIZ"])
        for article in fresh["aapl"]["FINVIZ"]:
            article["image"] = None
        assert canary.news_drift(recorded, fresh) == []


class TestPriceDrift:
    @pytest.mark.parametrize("case", sorted(goldens.CASES))
    def test_the_recording_does_not_drift_from_itself(self, case):
        prices = _expected()[case]["prices"]
        assert canary.price_drift(case, prices, copy.deepcopy(prices)) == []

    def test_a_source_that_stopped_quoting_is_named(self):
        was = _expected()["aapl"]["prices"]
        now = {**copy.deepcopy(was), "cnbc": None}
        assert _named(canary.price_drift("aapl", was, now)) == {("prices/aapl", "cnbc")}

    def test_a_source_that_never_quoted_the_case_is_not_drift(self):
        was = _expected()["shel"]["prices"]
        assert was["nasdaq"] is None
        assert canary.price_drift("shel", was, copy.deepcopy(was)) == []

    def test_a_disagreement_names_the_sources_and_their_prices(self):
        was = _expected()["shel"]["prices"]
        now = copy.deepcopy(was)
        now["cnbc"]["price"] = was["cnbc"]["price"] * 100
        (finding,) = canary.price_drift("shel", was, now)
        assert finding.source == "cnbc vs yahoo" and "disagree" in finding.what

    def test_prices_that_moved_together_are_not_drift(self):
        was = _expected()["aapl"]["prices"]
        now = copy.deepcopy(was)
        for quote in now.values():
            quote["price"] *= 1.2
        assert canary.price_drift("aapl", was, now) == []

    def test_a_changed_currency_is_named(self):
        was = _expected()["shel"]["prices"]
        now = copy.deepcopy(was)
        now["yahoo"]["currency"] = "GBp"
        assert ("prices/shel", "yahoo") in _named(canary.price_drift("shel", was, now))

    def test_lost_history_is_named(self):
        was = _expected()["aapl"]["prices"]
        now = copy.deepcopy(was)
        now["yahoo"]["points"] = 0
        assert _named(canary.price_drift("aapl", was, now)) == {("prices/aapl", "yahoo")}


class TestHostDrift:
    @staticmethod
    def _entry(status):
        return None if status is None else {"url": "", "status": status, "text": "", "content_type": ""}

    def _entries(self, **statuses):
        return {json.dumps([f"https://{host.replace('_', '.')}/{n}", []]): self._entry(status)
                for host, codes in statuses.items() for n, status in enumerate(codes)}

    def test_the_recording_does_not_drift_from_itself(self):
        entries = goldens.load("aapl")[1].entries
        assert canary.host_drift("aapl", entries, entries) == []

    def test_a_host_that_now_refuses_is_named_with_its_status(self):
        was = self._entries(finviz_com=[200], news_google_com=[200, 200])
        now = self._entries(finviz_com=[403], news_google_com=[200, 200])
        (finding,) = canary.host_drift("aapl", was, now)
        assert (finding.check, finding.source) == ("hosts/aapl", "finviz.com")
        assert "HTTP 403" in finding.what

    def test_a_host_that_does_not_answer_at_all_is_named(self):
        was = self._entries(api_nasdaq_com=[200])
        now = self._entries(api_nasdaq_com=[None])
        (finding,) = canary.host_drift("aapl", was, now)
        assert "no response" in finding.what

    def test_one_bad_request_among_good_ones_is_not_drift(self):
        was = self._entries(news_google_com=[200, 200])
        now = self._entries(news_google_com=[200, 500])
        assert canary.host_drift("aapl", was, now) == []

    def test_a_host_that_was_already_failing_when_recorded_is_not_drift(self):
        was = self._entries(seekingalpha_com=[403])
        assert canary.host_drift("aapl", was, was) == []


    def test_a_refusal_the_client_gave_up_on_is_named_with_its_status(self):
        """The client returns nothing after a 403, so the cassette holds None
        and the status has to come from its per-host stats."""
        was = self._entries(finviz_com=[200], api_nasdaq_com=[200])
        now = self._entries(finviz_com=[None], api_nasdaq_com=[None])
        nasdaq, finviz = canary.host_drift("aapl", was, now,
                                           {"finviz.com": 403, "api.nasdaq.com": None})
        assert "HTTP 403" in finviz.what and finviz.refused
        assert "no response" in nasdaq.what and not nasdaq.refused

    def test_an_empty_answer_is_not_explained_by_an_earlier_good_status(self):
        was = self._entries(finviz_com=[200])
        now = self._entries(finviz_com=[None])
        (finding,) = canary.host_drift("aapl", was, now, {"finviz.com": 200})
        assert "no response" in finding.what and not finding.refused


class TestSetAside:
    HOST = "www.example.com"

    def test_only_a_refusal_from_a_named_host_is_set_aside(self):
        expected = canary.Finding("hosts/aapl", self.HOST, "HTTP 403", refused=True)
        judged = [canary.Finding("hosts/aapl", "finviz.com", "HTTP 403", refused=True),
                  canary.Finding("hosts/shel", self.HOST, "no response"),
                  canary.Finding("live tests", self.HOST, "nothing plausible")]
        assert canary.set_aside([expected, *judged], {self.HOST}) == (judged, [expected])

    def test_nothing_is_set_aside_unless_a_host_is_named(self):
        finding = canary.Finding("hosts/aapl", self.HOST, "HTTP 403", refused=True)
        assert canary.set_aside([finding], set()) == ([finding], [])


class TestMain:
    """One recorded night in which `HOST` refuses, through the whole script."""

    HOST = "www.themarketreporter.co.uk"

    @pytest.fixture
    def night(self, monkeypatch, tmp_path):
        from services.http_client import scraper

        def record_fresh(case, folder):
            entries = {key: None if self.HOST in key else entry
                       for key, entry in goldens.load(case)[1].entries.items()}
            return _expected()[case], entries

        monkeypatch.chdir(tmp_path)
        for name in canary.NO_KEYS:
            monkeypatch.setenv(name, "")
        monkeypatch.setattr(canary, "record_fresh", record_fresh)
        monkeypatch.setattr(canary, "run_live_tests", lambda folder: (
            [canary.Finding("live tests", self.HOST, "HTTP 403", refused=True)], []))

        def run(status, *args):
            report = tmp_path / "report.md"
            monkeypatch.setattr(scraper, "stats", lambda: [
                {"host": self.HOST, "last_status": status}])
            monkeypatch.setattr(sys, "argv", ["canary.py", "--report", str(report), *args])
            return canary.main(), report.read_text()

        return run

    def test_a_refusal_fails_the_run_by_default(self, night):
        code, report = night(403)
        assert code == 1
        assert f"- **{self.HOST}**: HTTP 403 on all 1 requests" in report

    def test_an_expected_refusal_is_reported_and_passes(self, night):
        code, report = night(403, "--may-refuse", self.HOST)
        assert code == 0
        assert f"- **{self.HOST}**: HTTP 403 (live tests, hosts/aapl, hosts/shel)" in report
        assert "- live tests: 0 failed, 1 refused as expected" in report

    def test_an_expected_refuser_that_is_down_still_fails(self, night):
        code, report = night(None, "--may-refuse", self.HOST)
        assert code == 1
        assert f"- **{self.HOST}**: no response on all 1 requests" in report


class TestLiveTestFindings:
    JUNIT = """<testsuites><testsuite>
      <testcase classname="tests.test_live_sources.TestNewsSources" name="test_finviz">
        <failure message="AssertionError: finviz returned nothing&#10;assert []">trace</failure>
      </testcase>
      <testcase classname="tests.test_live_sources.TestNewsSources" name="test_sec_edgar">
        <skipped message="STOCKY_SEC_CONTACT not set"/>
      </testcase>
      <testcase classname="tests.test_live_sources.TestPriceSources" name="test_cnbc_history">
        <error message="KeyError: 'close'">trace</error>
      </testcase>
      <testcase classname="tests.test_live_sources.TestNewsSources" name="test_rns"/>
    </testsuite></testsuites>"""

    def test_failures_and_errors_are_named_and_skips_are_listed(self, tmp_path):
        report = tmp_path / "live.xml"
        report.write_text(self.JUNIT)
        findings, skipped = canary.live_test_findings(report)
        assert [(f.source, f.what) for f in findings] == [
            ("finviz", "AssertionError: finviz returned nothing"),
            ("cnbc_history", "KeyError: 'close'"),
        ]
        assert skipped == ["test_sec_edgar"]

    def test_a_test_that_names_its_hosts_gives_one_finding_each(self, tmp_path):
        report = tmp_path / "live.xml"
        report.write_text("""<testsuites><testsuite>
          <testcase name="test_sitemaps">
            <properties>
              <property name="www.marketwatch.com" value="nothing plausible"/>
              <property name="www.themarketreporter.co.uk" value="HTTP 403"/>
            </properties>
            <failure message="AssertionError: {...}">trace</failure>
          </testcase>
        </testsuite></testsuites>""")
        findings, _ = canary.live_test_findings(report)
        assert [(f.source, f.what, f.refused) for f in findings] == [
            ("www.marketwatch.com", "nothing plausible", False),
            ("www.themarketreporter.co.uk", "HTTP 403", True),
        ]


class TestRecordFresh:
    def test_it_refuses_to_write_into_the_committed_cases(self):
        with pytest.raises(ValueError, match="committed golden cases"):
            canary.record_fresh("aapl", goldens.GOLDEN, get=lambda *a, **kw: None)

    def test_every_source_down_is_recorded_elsewhere_and_every_source_is_named(self, tmp_path):
        expected = _expected()["shel"]
        committed = (goldens.GOLDEN / "shel" / "cassette.json.gz").read_bytes()

        result, entries = canary.record_fresh("shel", tmp_path, get=lambda *a, **kw: None)

        assert (tmp_path / "shel" / "cassette.json.gz").exists()
        assert (goldens.GOLDEN / "shel" / "cassette.json.gz").read_bytes() == committed
        assert entries and all(entry is None for entry in entries.values())
        news = canary.news_drift({"shel": expected["news"]}, {"shel": result["news"]})
        assert {f.source for f in news} == set(expected["news"])
        prices = canary.price_drift("shel", expected["prices"], result["prices"])
        assert {f.source for f in prices} == {"cnbc", "yahoo"}
        hosts = canary.host_drift("shel", goldens.load("shel")[1].entries, entries)
        assert "news.google.com" in {f.source for f in hosts}


class TestRender:
    def test_a_failure_report_says_which_source_and_what_changed(self):
        report = canary.render(
            [canary.Finding("drift/aapl", "FINVIZ", "0 articles; the recording has 100"),
             canary.Finding("hosts/aapl", "finviz.com", "HTTP 403 on all 1 requests")],
            ["aapl news: nothing"], "2026-12-06")
        assert report.splitlines()[0] == "# Live canary: 2 sources changed or broke (2026-12-06)"
        assert "- **FINVIZ**: 0 articles; the recording has 100" in report
        assert "- **finviz.com**: HTTP 403 on all 1 requests" in report

    def test_a_refusal_is_listed_in_a_green_report(self):
        refused = [canary.Finding("live tests", "www.example.com", "HTTP 403", refused=True),
                   canary.Finding("hosts/aapl", "www.example.com", "HTTP 403 on all 1 requests",
                                  refused=True)]
        report = canary.render([], [], "2026-12-06", refused)
        assert report.splitlines()[0] == (
            "# Live canary: every source it could reach answers as recorded (2026-12-06)")
        assert "- **www.example.com**: HTTP 403 (live tests, hosts/aapl)" in report

    def test_a_green_report_says_so(self):
        report = canary.render([], ["aapl prices: yahoo 345.87"], "2026-12-06")
        assert report.splitlines()[0].startswith("# Live canary: every source answers as recorded")
