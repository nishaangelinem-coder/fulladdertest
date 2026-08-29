"""Tests for the agentic journal writer.

Everything here runs offline: no API key, no network. The point is to pin the
parts that must not drift - evidence provenance, the deterministic validator,
the review gate and the end-to-end wiring.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from agentic_journal import evidence, manuscript
from agentic_journal.cli import load_idea
from agentic_journal.config import Config
from agentic_journal.evidence import Evidence, EvidenceRegistry, MEASURED, MODELED
from agentic_journal.literature import (Reference, ReferencePool, _dedupe_keys,
                                        build_query_url, parse_works)
from agentic_journal.orchestrator import Pipeline, score, _normalise_outline

REPO = Path(__file__).resolve().parents[1]


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.reg = evidence.harvest(REPO)

    def test_reference_tables_are_not_marked_measured(self):
        """The repository ships reference values, not tool output. Mislabelling
        them is the failure this whole system exists to prevent."""
        self.assertFalse(self.reg.has_measured_metrics())
        self.assertTrue(all(e.provenance != MEASURED for e in self.reg.metrics()))

    def test_per_node_metrics_extracted(self):
        ids = self.reg.ids()
        for node in ("18NM", "45NM", "90NM", "180NM"):
            self.assertIn(f"EV-{node}-DELAY-REF", ids)
            self.assertIn(f"EV-{node}-AREA-REF", ids)

    def test_derived_products(self):
        pdp = self.reg.by_id("EV-18NM-PDP")
        delay = self.reg.by_id("EV-18NM-DELAY-REF")
        power = self.reg.by_id("EV-18NM-DYNAMIC-POWER-REF")
        self.assertAlmostEqual(pdp.value, delay.value * power.value, places=4)
        self.assertEqual(pdp.provenance, evidence.DERIVED)

    def test_scaling_exponents_are_physical(self):
        """Delay should scale roughly linearly with node length and area/power
        roughly quadratically; if the harvester breaks, these move."""
        delay = self.reg.by_id("EV-SCALING-DELAY-EXPONENT")
        area = self.reg.by_id("EV-SCALING-AREA-EXPONENT")
        self.assertTrue(0.7 < delay.value < 1.3, delay.value)
        self.assertTrue(1.6 < area.value < 2.4, area.value)

    def test_loglog_fit(self):
        alpha, r2 = evidence._loglog_fit([(1.0, 2.0), (2.0, 8.0), (4.0, 32.0)])
        self.assertAlmostEqual(alpha, 2.0, places=6)
        self.assertAlmostEqual(r2, 1.0, places=6)

    def test_dossier_warns_when_nothing_is_measured(self):
        self.assertIn("no `measured` metrics", self.reg.dossier())


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.reg = EvidenceRegistry([
            Evidence(id="EV-18NM-DELAY-REF", kind="metric", label="delay",
                     provenance=MODELED, source="reports/x.md", value=12.5, unit="ps"),
            Evidence(id="EV-18NM-DELAY-MEAS", kind="metric", label="delay",
                     provenance=MEASURED, source="reports/x.rpt", value=12.5, unit="ps"),
        ])
        self.pool = ReferencePool([Reference(key="real2020work", title="A real work")])

    def _kinds(self, text):
        return {i.kind for i in manuscript.validate({"results": text}, self.reg, self.pool)}

    def test_unknown_evidence_id_is_blocking(self):
        issues = manuscript.validate({"r": "A delay of 5 ps {EV-NOPE}."}, self.reg, self.pool)
        blocking = [i for i in issues if i.kind == "unknown-evidence-id"]
        self.assertEqual(blocking[0].severity, "blocking")

    def test_unknown_citation_key_is_blocking(self):
        issues = manuscript.validate({"r": "Prior work [@fake2021made]."}, self.reg, self.pool)
        blocking = [i for i in issues if i.kind == "unknown-citation-key"]
        self.assertEqual(blocking[0].severity, "blocking")

    def test_measurement_language_over_projected_value_is_blocking(self):
        text = "We measured a critical-path delay of 12.5 ps {EV-18NM-DELAY-REF}."
        issues = manuscript.validate({"r": text}, self.reg, self.pool)
        violations = [i for i in issues if i.kind == "provenance-violation"]
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].severity, "blocking")

    def test_measurement_language_over_measured_value_is_fine(self):
        text = "We measured a critical-path delay of 12.5 ps {EV-18NM-DELAY-MEAS}."
        self.assertNotIn("provenance-violation", self._kinds(text))

    def test_quantity_without_evidence_id_is_flagged(self):
        self.assertIn("uncited-quantity", self._kinds("The cell draws 4.8 uW at this node."))

    def test_clean_text_passes(self):
        text = ("The projected delay is 12.5 ps {EV-18NM-DELAY-REF}, consistent with "
                "published characterisations [@real2020work].")
        kinds = self._kinds(text)
        self.assertNotIn("provenance-violation", kinds)
        self.assertNotIn("uncited-quantity", kinds)


class RenderingTests(unittest.TestCase):
    def test_latex_conversion(self):
        md = ("# T\n\n**Abstract.** Delay of 12.5 ps {EV-A} [@key2020a].\n\n"
              "**Keywords:** a; b\n\n## Results\n\n50% faster & smaller.\n")
        tex = manuscript.to_latex(md, title="T")
        self.assertIn(r"\begin{abstract}", tex)
        self.assertIn(r"\cite{key2020a}", tex)
        self.assertNotIn("{EV-A}", tex)          # markers never ship
        self.assertIn(r"50\% faster \& smaller", tex)
        self.assertIn(r"\section{Results}", tex)

    def test_traceability_lists_sections_and_unused(self):
        reg = EvidenceRegistry([
            Evidence(id="EV-A", kind="metric", label="a", provenance=MODELED,
                     source="s", value=1, unit="ps"),
            Evidence(id="EV-B", kind="metric", label="b", provenance=MODELED,
                     source="s", value=2, unit="ps"),
        ])
        out = manuscript.traceability({"results": "value {EV-A}"}, reg)
        self.assertIn("EV-A", out)
        self.assertIn("Unused evidence ids (1)", out)


class LiteratureTests(unittest.TestCase):
    def test_pool_dedupes_by_doi(self):
        pool = ReferencePool()
        self.assertTrue(pool.add(Reference(key="a2020x", title="X", doi="10.1/x")))
        self.assertFalse(pool.add(Reference(key="b2020y", title="Y", doi="10.1/x")))
        self.assertEqual(len(pool), 1)

    def test_colliding_keys_get_suffixes(self):
        pool = ReferencePool([
            Reference(key="smith2020adder", title="A", doi="10.1/a"),
            Reference(key="smith2020adder", title="B", doi="10.1/b"),
        ])
        _dedupe_keys(pool)
        self.assertEqual(sorted(pool.keys()), ["smith2020adder", "smith2020addera"])

    def test_empty_pool_catalogue_forbids_invention(self):
        self.assertIn("Do NOT invent citations", ReferencePool().catalogue())

    def test_bibtex_is_wellformed(self):
        ref = Reference(key="k2020t", title="T", authors=["A B"], year=2020,
                        venue="V", doi="https://doi.org/10.1/x")
        bib = ref.bibtex()
        self.assertTrue(bib.startswith("@article{k2020t,"))
        self.assertIn("doi      = {10.1/x}", bib)


class OpenAlexParsingTests(unittest.TestCase):
    """The parser runs against a recorded payload, so it is covered even where
    the network blocks api.openalex.org."""

    @classmethod
    def setUpClass(cls):
        fixture = Path(__file__).parent / "fixtures" / "openalex_works.json"
        cls.payload = json.loads(fixture.read_text())
        cls.refs = parse_works(cls.payload, query="fixture query")

    def test_records_without_a_title_are_dropped(self):
        self.assertEqual(len(self.payload["results"]), 4)
        self.assertEqual(len(self.refs), 3)

    def test_title_whitespace_is_normalised(self):
        self.assertEqual(self.refs[0].title,
                         "Standard-cell full adder characterisation across CMOS nodes")

    def test_abstract_is_reconstructed_in_word_order(self):
        self.assertEqual(self.refs[0].abstract,
                         "We characterise a full adder across four nodes.")

    def test_fields_are_extracted(self):
        ref = self.refs[0]
        self.assertEqual(ref.key, "ramanujan2019standard")
        self.assertEqual(ref.openalex_id, "W2000000001")
        self.assertEqual(ref.cited_by_count, 142)
        self.assertEqual(ref.authors, ["Ada Q. Ramanujan", "Bo Lindqvist"])  # empty dropped
        self.assertIn("IEEE Transactions", ref.venue)

    def test_missing_authors_venue_and_abstract_degrade_quietly(self):
        ref = self.refs[1]
        self.assertEqual(ref.key, "anon2004energy")
        self.assertEqual(ref.authors, [])
        self.assertEqual(ref.venue, "")
        self.assertEqual(ref.abstract, "")
        self.assertEqual(ref.doi, "")

    def test_missing_year_yields_nd_key(self):
        self.assertTrue(self.refs[2].key.startswith("ramanujannd"), self.refs[2].key)
        self.assertIsNone(self.refs[2].year)

    def test_proceedings_become_inproceedings_in_bibtex(self):
        self.assertTrue(self.refs[1].bibtex().startswith("@inproceedings{"))

    def test_query_url_carries_select_and_politeness(self):
        url = build_query_url("adders", per_page=99, mailto="a@b.c", from_year=2015)
        self.assertIn("per-page=50", url)          # clamped to the API maximum
        self.assertIn("abstract_inverted_index", url)
        self.assertIn("mailto=a%40b.c", url)
        self.assertIn("from_publication_date%3A2015-01-01", url)


class ReviewGateTests(unittest.TestCase):
    @staticmethod
    def _review(value, severity=None):
        return {
            "scores": {k: value for k in (
                "novelty", "technical_rigor", "experimental_validation",
                "reproducibility", "clarity_and_structure",
                "literature_positioning", "significance")},
            "comments": ([{"id": "c1", "severity": severity}] if severity else []),
        }

    def test_mean_and_major_collection(self):
        mean, majors = score([self._review(9), self._review(7, "major")])
        self.assertAlmostEqual(mean, 8.0)
        self.assertEqual(len(majors), 1)

    def test_minor_comments_do_not_block(self):
        _, majors = score([self._review(9, "minor")])
        self.assertEqual(majors, [])

    def test_outline_ids_are_slugged_and_unique(self):
        outline = {"sections": [{"id": "Results & Discussion!"}, {"id": "results-discussion"},
                                {"heading": "Conclusion"}]}
        _normalise_outline(outline)
        ids = [s["id"] for s in outline["sections"]]
        self.assertEqual(ids, ["results-discussion", "results-discussion-2", "conclusion"])


class EndToEndOfflineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_offline_pipeline_produces_a_submission_package(self):
        idea = load_idea(REPO / "agentic_journal" / "ideas" / "full_adder_multinode.yaml")
        cfg = Config.from_env(repo_root=REPO, runs_dir=self.tmp)
        cfg.offline = True
        cfg.verbose = False
        cfg.max_revision_rounds = 1
        summary = Pipeline(cfg, idea, log=lambda *_: None).run()

        out = Path(summary["output_dir"])
        for name in ("manuscript.md", "manuscript.tex", "references.bib",
                     "traceability.md", "cover_letter.md", "run_summary.json",
                     "make_figures.py", "validation_report.txt"):
            self.assertTrue((out / name).exists(), name)

        self.assertFalse(summary["measured_metrics"])
        self.assertIn("No measured metrics found", " ".join(summary["warnings"]))
        self.assertTrue(summary["outstanding"])

    def test_seed_reference_pool_is_used_when_retrieval_is_unavailable(self):
        """A blocked OpenAlex must degrade to a curated pool, never to invention."""
        fixture = Path(__file__).parent / "fixtures" / "openalex_works.json"
        seed = self.tmp / "seed.json"
        seed.write_text(json.dumps(
            ReferencePool(parse_works(json.loads(fixture.read_text()))).to_dict()))

        idea = load_idea(REPO / "agentic_journal" / "ideas" / "full_adder_multinode.yaml")
        cfg = Config.from_env(repo_root=REPO, runs_dir=self.tmp)
        cfg.offline, cfg.verbose, cfg.max_revision_rounds = True, False, 1
        cfg.seed_refs = seed

        summary = Pipeline(cfg, idea, log=lambda *_: None).run()
        self.assertEqual(summary["references"], 3)
        bib = (Path(summary["output_dir"]) / "references.bib").read_text()
        self.assertIn("@article{ramanujan2019standard,", bib)

    def test_run_is_resumable(self):
        idea = load_idea(REPO / "agentic_journal" / "ideas" / "full_adder_multinode.yaml")
        cfg = Config.from_env(repo_root=REPO, runs_dir=self.tmp)
        cfg.offline, cfg.verbose, cfg.max_revision_rounds = True, False, 1

        first = Pipeline(cfg, idea, log=lambda *_: None)
        first.run()
        calls_after_first = first.state.usage()["calls"]

        second = Pipeline(cfg, idea, log=lambda *_: None)
        second.run()
        # Resuming replays cached artifacts; only the empty review loop re-runs.
        self.assertLess(second.state.usage()["calls"] - calls_after_first, calls_after_first)


if __name__ == "__main__":
    unittest.main()
