"""Read the BibTeX subset used for inventory and flag unexpanded values."""

from collections import Counter
import re


HEADER = re.compile(r"%[^\n]*|@\s*([a-z][\w-]*)\s*([({])", re.I)
WORD = re.compile(r"[^\s{},()=#\"%]+")
FIELD = re.compile(r"([^\s{},()=#\"%]+)\s*=")
MONTHS = dict(zip("jan feb mar apr may jun jul aug sep oct nov dec".split(),
                 "January February March April May June July August September October November December".split()))


class BibReader:
    def __init__(self, text):
        self.text, self.at, self.macros = text, 0, MONTHS.copy()

    def error(self, reason):
        return ValueError(f"BibTeX line {self.text.count(chr(10), 0, self.at) + 1}: {reason}")

    def skip(self):
        while self.at < len(self.text):
            char = self.text[self.at]
            if char.isspace():
                self.at += 1
            elif char == "%":
                end = self.text.find("\n", self.at)
                self.at = end if end >= 0 else len(self.text)
            else:
                return

    def take(self, token):
        self.skip()
        if self.text.startswith(token, self.at):
            self.at += len(token)
            return True
        return False

    def group(self, opener):
        start = self.at
        self.at += 1
        depth = 0
        close = {"{": "}", '"': '"', "(": ")"}[opener]
        for pos in range(self.at, len(self.text)):
            char = self.text[pos]
            if depth == 0 and char == close and (opener != '"' or self.text[pos-1] != "\\"):
                self.at = pos + 1
                return self.text[start+1:pos]
            if char == "{" or (opener == "(" and char == "("):
                depth += 1
            elif char == "}" or (opener == "(" and char == ")"):
                depth -= 1
                if depth < 0:
                    raise self.error("unbalanced group")
        raise self.error("unterminated group")

    def value(self):
        pieces, unknown = [], set()
        self.literal_span = None
        while True:
            self.skip()
            start = self.at
            first = self.text[self.at:self.at+1]
            if first in ("{", '"'):
                pieces.append(self.group(first))
                if len(pieces) == 1:
                    self.literal_span = (start, self.at)
            else:
                match = WORD.match(self.text, self.at)
                if not match:
                    raise self.error("missing field value")
                token = match[0]
                self.at = match.end()
                if token.isdecimal():
                    pieces.append(token)
                    if len(pieces) == 1:
                        self.literal_span = (start, self.at)
                elif token.casefold() in self.macros:
                    pieces.append(self.macros[token.casefold()])
                else:
                    unknown.add(token)
                    pieces.append(token)
            if not self.take("#"):
                return "".join(pieces), sorted(unknown)
            self.literal_span = None

    def assignment(self):
        self.skip()
        match = FIELD.match(self.text, self.at)
        if not match:
            raise self.error("expected field = value")
        self.at = match.end()
        val, unknown = self.value()
        return match[1].casefold(), val, unknown

    def read(self, strict=False, spans=False):
        rows = []
        while (match := HEADER.search(self.text, self.at)):
            if strict and self.text[self.at:match.start()].strip():
                raise self.error("unexpected text outside BibTeX entries")
            self.at = match.end()
            if not match[1]:
                continue
            kind = match[1].casefold()
            end = "}" if match[2] == "{" else ")"
            if strict and kind in ("comment", "preamble", "string"):
                raise self.error("BibTeX directives not allowed in citation output")
            if kind == "comment":
                self.at -= 1
                self.group(match[2])
                continue
            if kind in ("preamble", "string"):
                if kind == "preamble":
                    self.value()
                else:
                    field, val, unresolved = self.assignment()
                    if not unresolved:
                        self.macros[field] = val
                    else:
                        self.macros.pop(field, None)
                self.take(",")
                if not self.take(end):
                    raise self.error(f"expected {end}")
                continue
            line = self.text.count("\n", 0, match.start()) + 1
            self.skip()
            key_m = WORD.match(self.text, self.at)
            if not key_m:
                raise self.error("missing citation key")
            key = key_m[0]
            self.at = key_m.end()
            fields, duplicates, unexpanded, value_spans = {}, [], {}, {}
            insert_at = None
            if not self.take(end):
                if not self.take(","):
                    raise self.error("expected ',' after citation key")
                insert_at = self.at
                while not self.take(end):
                    name, val, unresolved = self.assignment()
                    if name in fields:
                        duplicates.append(name)
                    else:
                        fields[name] = val.strip()
                        value_spans[name] = self.literal_span
                        if unresolved:
                            unexpanded[name] = unresolved
                    if not self.take(","):
                        if not self.take(end):
                            raise self.error(f"expected ',' or {end}")
                        break
            rows.append(dict(key=key, line=line, kind=kind, fields=fields,
                             duplicate_fields=duplicates, unresolved_fields=unexpanded))
            if spans:
                rows[-1].update(value_spans=value_spans,insert_at=insert_at)
        if strict and self.text[self.at:].strip():
            raise self.error("unexpected text after BibTeX entry")
        return rows


LATEX_COMMENT = re.compile(r"(?<!\\)%[^\n]*")
BIBITEM = re.compile(r"\\bibitem\s*(?:\[(?:\\.|[^\]\\])*\]\s*)?\{([^{}]+)\}", re.S)


def compare_bbl(text, entries):
    """Compare a single classic bibliography; never infer body citation order."""
    text = LATEX_COMMENT.sub("", text)
    if len(re.findall(r"\\begin\s*\{thebibliography\}", text)) != 1:
        return {"status": "UNKNOWN_BBL_FORMAT"}
    keys = [m.strip() for m in BIBITEM.findall(text)]
    if not keys or len(keys) != len(re.findall(r"\\bibitem\b", text)):
        return {"status": "UNKNOWN_BBL_FORMAT"}
    rendered = Counter(keys)
    source = {e["key"] for e in entries}
    seen = set(keys)
    return {
        "status": "CLASSIC_BBL",
        "bibliography_items": len(keys),
        "in_both": len(source & seen),
        "only_in_bbl": sorted(seen - source),
        "only_in_bib": sorted(source - seen),
        "duplicate_bbl": sorted(k for k, n in rendered.items() if n > 1),
        "ordinal": {k: i for i, k in enumerate(keys, 1) if rendered[k] == 1},
    }
