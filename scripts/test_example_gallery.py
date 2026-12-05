"""Offline checks for agreement between the copyable text and TeX examples."""

from pathlib import Path
import re
from unittest import TestCase

from bib_input import BibReader


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "ieee-hit"
GALLERY = (ROOT / "references" / "ieee-hit-examples.md").read_text(encoding="utf-8")


def manual_entries(style):
    source = (EXAMPLES / f"{style}-manual.tex").read_text(encoding="utf-8")
    return re.findall(r"^\\bibitem\{([^}]+)\}\n([^\n]+)", source, re.M)


def plain_tex(line):
    # This is only for the deliberately small syntax used in the examples.
    line = re.sub(r"\\(?:emph|url)\{([^{}]+)\}", r"\1", line)
    for old, new in (("~", " "), ("``", "“"), ("''", "”"),
                     ("--", "–"), (r"\_", "_"), (r"\L", "Ł")):
        line = line.replace(old, new)
    return line


class ExampleGallery(TestCase):
    def test_text_matches_manual_bibliographies(self):
        for style in ("ieee", "hit"):
            with self.subTest(style=style):
                tex = manual_entries(style)
                markdown = re.findall(rf"^\*\*{style.upper()}(?:（[^）]*）)?\*\*　(.+)", GALLERY, re.M)
                self.assertGreaterEqual(len(tex), 13)
                self.assertEqual(len(tex), len(markdown))
                self.assertEqual(len(tex), len({key for key, _ in tex}))
                for (key, entry), text in zip(tex, markdown):
                    self.assertEqual(plain_tex(entry), text.replace("*", ""), key)

    def test_common_bib_is_shared_input_not_manual_output(self):
        data = (EXAMPLES / "common.bib").read_text(encoding="utf-8")
        keys = {item["key"] for item in BibReader(data).read()}
        self.assertIn("xu2025maxmin", keys)
        for style in ("ieee", "hit"):
            with self.subTest(style=style):
                tex = (EXAMPLES / f"{style}-bib.tex").read_text(encoding="utf-8")
                cited = set(",".join(re.findall(r"(?<!\|)\\(?:no)?cite\{([^}]+)\}", tex)).split(","))
                self.assertEqual(keys, cited)
                self.assertTrue(keys <= {key for key, _ in manual_entries(style)})

    def test_examples_do_not_turn_article_ids_into_pages(self):
        ieee = dict(manual_entries("ieee"))
        hit = dict(manual_entries("hit"))
        for key, article_id in (("pan2024quantum", "010301"), ("mao2018rsma", "133")):
            with self.subTest(key=key):
                self.assertIn(f"Art. no.~{article_id},", ieee[key])
                self.assertNotIn("pp.", ieee[key])
                self.assertTrue(hit[key].endswith(f": {article_id}."))
        self.assertNotIn("arXiv", ieee["achiam2017constrained"])
        self.assertNotIn("[PP/OL]", hit["xu2025lyapunov"])
