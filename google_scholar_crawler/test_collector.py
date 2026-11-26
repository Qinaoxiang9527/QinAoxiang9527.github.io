import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


PROFILE = "CDYED3wAAAAJ"


def page(count="2", paper_count="2", more=False, paper_id="example"):
    disabled = "" if more else "disabled"
    return f'''<div id="gsc_prf_in">Example Author</div>
      <table id="gsc_rsb_st"><tr><td>Citations</td>
        <td class="gsc_rsb_std">{count}</td></tr></table>
      <table><tr class="gsc_a_tr"><td>
        <a class="gsc_a_at" href="/citations?citation_for_view={PROFILE}:{paper_id}">
          Example: A Paper</a></td><td><a class="gsc_a_ac">{paper_count}</a></td>
      </tr></table><button id="gsc_bpf_more" {disabled}>Show more</button>'''


class CollectorTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).with_name("collector.py")
        self.assertTrue(path.exists(), "Validated citation collector is not implemented")
        spec = importlib.util.spec_from_file_location("collector", path)
        self.collector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.collector)

    def test_reads_total_paper_and_pagination(self):
        total, papers, more = self.collector.parse_page(page(more=True), PROFILE)
        self.assertEqual(total, 2)
        self.assertEqual(papers[f"{PROFILE}:example"], {
            "title": "Example: A Paper", "num_citations": 2})
        self.assertTrue(more)

    def test_blank_scholar_citation_cell_means_real_zero(self):
        total, papers, more = self.collector.parse_page(page("0", ""), PROFILE)
        self.assertEqual(total, 0)
        self.assertEqual(papers[f"{PROFILE}:example"]["num_citations"], 0)
        self.assertFalse(more)

    def test_rejects_blocked_malformed_or_wrong_profile_page(self):
        for html in ("<h1>CAPTCHA</h1>", page("unknown"), page(paper_count="-1"),
                     page().replace(PROFILE, "OTHER"),
                     page().replace('class="gsc_a_ac"', 'class="missing"'),
                     page().replace('id="gsc_bpf_more"', 'id="missing"')):
            with self.subTest(html=html), self.assertRaises(ValueError):
                self.collector.parse_page(html, PROFILE)

    def test_follows_pagination_without_replacing_counts(self):
        pages = iter([page(more=True, paper_id="one"), page(paper_id="two")])
        snapshot = self.collector.collect(PROFILE, fetch=lambda url: next(pages))
        self.assertEqual(snapshot["citedby"], 2)
        self.assertEqual(len(snapshot["publications"]), 2)
        self.assertTrue(snapshot["updated"].endswith("+00:00"))

    def test_rejects_duplicate_pages_and_inconsistent_total(self):
        for second in (page(), page(count="3", paper_id="two")):
            pages = iter([page(more=True), second])
            with self.subTest(second=second), self.assertRaises(ValueError):
                self.collector.collect(PROFILE, fetch=lambda url: next(pages))

    def test_failed_refresh_leaves_previous_file_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "gs_data.json"
            self.collector.refresh(PROFILE, output, fetch=lambda url: page())
            original = output.read_bytes()
            with self.assertRaises(ValueError):
                self.collector.refresh(PROFILE, output, fetch=lambda url: "blocked")
            self.assertEqual(output.read_bytes(), original)
            self.assertEqual(json.loads(original)["scholar_id"], PROFILE)


if __name__ == "__main__":
    unittest.main()
