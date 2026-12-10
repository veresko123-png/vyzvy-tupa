import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from vyzvy import core, sources, triage
from vyzvy.__main__ import run

TODAY = date(2026, 12, 10)


def call(id="a", source="itms", title="Detské ihriská", deadline=date(2027, 1, 31)):
    return core.Call(id, source, title, "Úrad", "https://example.sk/" + id, deadline)


def detail(**kw):
    d = {"id": 7, "kod": "K-7", "nazovSk": "Cyklotrasy", "datumUkoncenia": 1802386800000,
         "ziadatel": [{"nazovSk": "Obec (obecný úrad), mesto (mestský úrad)"}],
         "miestoRealizacie": [{"kodZdroj": "SK023"}], "maxMiera": "92.00",
         "poskytovatel": {"nazov": "MIRRI"}}
    d.update(kw)
    return d


class Sources(unittest.TestCase):
    def test_itms_keeps_call_for_village_in_nitra_region(self):
        c = sources.itms_call(detail())
        self.assertEqual((c.id, c.support), ("K-7", "podpora najviac 92 %"))
        self.assertEqual(c.url, "https://portal.itms21.sk/vyhlasena-vyzva/?id=7")
        self.assertEqual(c.deadline, date(2027, 2, 12))

    def test_itms_drops_other_applicants_and_regions(self):
        self.assertIsNone(sources.itms_call(detail(ziadatel=[{"nazovSk": "Akciová spoločnosť"}])))
        self.assertIsNone(sources.itms_call(detail(miestoRealizacie=[{"kodZdroj": "SK010"}])))

    def test_itms_missing_data_does_not_exclude(self):
        c = sources.itms_call(detail(ziadatel=[], miestoRealizacie=[], maxMiera=None))
        self.assertEqual((c.support, c.note), ("", "oprávnenosť overte"))

    def test_itms_open_ended_call_uses_next_round(self):
        rounds = [{"datumUzavierky": ms} for ms in (1749160800000, 1802386800000, 1795993200000)]
        c = sources.itms_call(detail(datumUkoncenia=None, posudzovaneObdobie=rounds), TODAY)
        self.assertEqual((c.deadline, c.note), (date(2027, 2, 12), "uzávierka najbližšieho kola"))

    def test_mfsr(self):
        html = ("<article><h1>§ 2</h1><p>Výzva na predkladanie žiadostí 2/2027</p>"
                "<p>Lehota na predkladanie žiadostí <b>31. marec 2027</b></p></article>")
        c = sources.mfsr_call(html, "https://mf.sk/2")
        self.assertEqual((c.id, c.deadline), ("MFSR-2/2027", date(2027, 3, 31)))

    def test_mfsr_changed_page_is_an_error(self):
        with self.assertRaises(ValueError):
            sources.mfsr_call("<article>nič</article>", "u")

    def test_links_filter_by_href_text_and_year(self):
        html = ('<a href="/zobraz/obsah/1">Výzva pre obce - šport 2027</a>'
                '<a href="/zobraz/obsah/2">Výzva pre obce - šport 2025</a>'
                '<a href="/zobraz/obsah/3">Zoznam schválených žiadostí výzvy</a>'
                '<a href="/kontakt">Výzva</a>')
        got = sources.links(html, "https://www.unsk.sk/", r"/zobraz/obsah/\d+", r"výzv", TODAY.year)
        self.assertEqual(got, [("https://www.unsk.sk/zobraz/obsah/1", "Výzva pre obce - šport 2027")])


class Core(unittest.TestCase):
    def test_visible_drops_expired_and_cross_source_duplicates(self):
        calls = [call("a"), call("b", "nsk"), call("c", deadline=date(2026, 12, 9)), call("d")]
        self.assertEqual([c.id for c in core.visible(calls, TODAY)], ["a", "d"])

    def test_page_marks_only_recent_calls_new_and_escapes(self):
        calls = [call("a", title="<b>X</b>"), call("b", title="Staré")]
        seen = {"a": "2026-12-09", "b": "2026-11-01"}
        page = core.page(calls, seen, "2026-11-01", TODAY, [])
        self.assertEqual(page.count(">NOVÉ<"), 1)
        self.assertIn("&lt;b&gt;X&lt;/b&gt;", page)
        self.assertIn("noindex", page)
        self.assertIn('src="data:image/gif;base64,', page)

    def test_days_left_in_slovak(self):
        self.assertEqual([core.days_left(n) for n in (0, 1, 3, 12)],
                         ["končí dnes", "ešte 1 deň", "ešte 3 dni", "ešte 12 dní"])


class Triage(unittest.TestCase):
    def test_rates_only_unrated_and_ignores_invalid_items(self):
        asked = []

        def ask(prompt):
            asked.append(prompt)
            return ('Tu je: [{"i":0,"group":"ano","topic":"Šport","why":"Pre obce."},'
                    '{"i":1,"group":"možno","topic":"x","why":"?"}, {"i":9,"group":"ano"}]')

        ratings = {"a": {"group": "nie", "topic": "Iné", "why": ""}}
        triage.rate([call("a"), call("b", title="Ihrisko"), call("c")], ratings, ask)
        self.assertEqual(ratings["b"], {"group": "ano", "topic": "Šport", "why": "Pre obce."})
        self.assertEqual(sorted(ratings), ["a", "b"])
        self.assertNotIn('"a"', asked[0])

    def test_failed_answer_leaves_calls_unrated(self):
        ratings = {}
        triage.rate([call()], ratings, lambda prompt: "limit vyčerpaný")
        self.assertEqual(ratings, {})

    def test_page_groups_by_rating(self):
        ratings = {"a": {"group": "nie", "topic": "Iné", "why": "<i>"},
                   "b": {"group": "ano", "topic": "Šport", "why": "Hodí sa."}}
        page = core.page([call("a"), call("b", title="B"), call("c", title="C")],
                         {}, "2026-12-10", TODAY, [], ratings)
        order = [page.index(x) for x in ("Pre vás <span>", "Skôr nie <span>", "Zatiaľ neposúdené <span>")]
        self.assertEqual(order, sorted(order))
        self.assertIn('data-topic="Šport"', page)
        self.assertIn("&lt;i&gt;", page)


class Run(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.state = Path(self.dir.name, "state.json")
        self.site = Path(self.dir.name, "site")

    def go(self, src, today=TODAY):
        run(src, self.state, self.site, today)
        return (self.site / "index.html").read_text(encoding="utf-8")

    def test_first_run_marks_nothing_new_then_marks_additions(self):
        self.assertNotIn(">NOVÉ<", self.go({"itms": lambda: [call("a")]}))
        two = {"itms": lambda: [call("a"), call("b", title="Iná")]}
        self.assertEqual(self.go(two, date(2026, 12, 11)).count(">NOVÉ<"), 1)

    def test_failing_source_keeps_old_calls_and_warns_on_third_day(self):
        def boom():
            raise OSError("down")
        self.go({"itms": lambda: [call("a")]})
        for day in (11, 11, 12):
            page = self.go({"itms": boom}, date(2026, 12, day))
        self.assertNotIn("nefunguje", page)
        self.assertIn("Detské ihriská", page)
        self.assertIn("nefunguje", self.go({"itms": boom}, date(2026, 12, 13)))

    def test_empty_source_counts_as_failure(self):
        self.go({"itms": lambda: [call("a")]})
        self.assertIn("Detské ihriská", self.go({"itms": lambda: []}))

    def test_corrupt_state_stops_the_run(self):
        self.state.write_text("{", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            self.go({"itms": lambda: [call()]})


if __name__ == "__main__":
    unittest.main()
