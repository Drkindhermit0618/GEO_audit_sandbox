"""Offline BibTeX subset. Preserve nested TeX markup; never expand macros."""
import sys

SOCKETS = []


def offline(event, args):
    if event.startswith("socket."):
        SOCKETS.append(event)
        raise PermissionError(event)


sys.addaudithook(offline)
import re
import unicodedata
from difflib import SequenceMatcher

REQUIRED = {
    "article": "author title journal year",
    "inproceedings": "author title booktitle year",
    "book": "title publisher year",
    "techreport": "author title institution year",
    "standard": "title number year",
    "misc": "title",
}
NUMBER = re.compile(r"T\s*/\s*CAPT\s*026\s*[-—–－]\s*2026", re.I)


class Parser:
    def __init__(self, source):
        self.s = source.lstrip("\ufeff")
        self.i = 0

    def line(self):
        return self.s.count("\n", 0, self.i) + 1

    def fail(self, msg):
        raise ValueError(f"line {self.line()}: {msg}")

    def take(self, pattern):
        m = re.compile(pattern).match(self.s, self.i)
        if m:
            self.i = m.end()
            return m.group()

    def space(self):
        self.take(r"(?:\s+|%[^\n]*)*")

    def need(self, pattern):
        self.space()
        return self.take(pattern) or self.fail("expected " + pattern)

    def value(self):
        self.space()
        num = self.take(r"\d+")
        if num:
            return num
        opening = self.need('[{"]')
        start = self.i
        depth = 0
        while self.i < len(self.s):
            c = self.s[self.i]
            self.i += 1
            if c == "\\":
                self.i += 1
            elif c == "{":
                depth += 1
            elif depth == 0 and c == ('"' if opening == '"' else "}"):
                return self.s[start:self.i-1].strip()
            elif c == "}":
                depth -= 1
                if depth < 0:
                    self.fail("unbalanced braces")
        self.fail("unterminated value")

    def parse(self):
        entries = []
        while True:
            self.space()
            if self.i == len(self.s):
                return entries
            line = self.line()
            self.need("@")
            kind = self.need("[A-Za-z]+").lower()
            if kind not in REQUIRED:
                self.fail("unsupported @" + kind + " (macros not expanded)")
            end = "}" if self.need(r"[{(]") == "{" else ")"
            key = self.need(r'[^\s,{}()"=%]+')
            fields, lines = {}, {}
            self.need(",")
            self.space()
            while not self.take(re.escape(end)):
                name = self.need(r"[\w:-]+").lower()
                if name in fields:
                    self.fail("duplicate field " + name)
                lines[name] = self.line()
                self.need("=")
                fields[name] = self.value()
                self.space()
                if not self.take(","):
                    self.need(re.escape(end))
                    break
                self.space()
            entries.append((kind, key, fields, line, lines))


def clean(text, md):
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group())
    block = (r"(?ms)^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[ \t]*$|\Z)"
             if md else
             r"(?s)\\begin\{(verbatim\*?|lstlisting|minted)\}.*?\\end\{\1\}")
    text = re.sub(block, blank, text)
    if md:
        return re.sub(r"(?m)^(?:    |\t).*|\x60+.*?\x60+", blank, text)
    return re.sub(r"\\verb\*?(.).*?\1|(?<!\\)%[^\n]*", blank, text)


def citations(text, md):
    if md:
        for group in re.finditer(r"\[[^\]]*@[^]]*\]", text):
            for m in re.finditer(r"@([\w:./+-]+)", group.group()):
                yield m[1], group.start()+m.start()
    else:
        for m in re.finditer(r"(?<!\\)\\(?:cite[pt]?|parencite|textcite)\*?\s*(?:\[[^]]*\]\s*)*\{([^{}]*)\}", text):
            for key in re.finditer(r"[^,\s]+", m[1]):
                yield key.group(), m.start(1)+key.start()


def doi(s):
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", s.strip().lower())


def audit(entries, bib, drafts, boundary):
    issues = []
    keys, dois, titles, standards, used = set(), {}, {}, set(), set()

    def add(rule, key, line, detail="", level="ERROR", file=bib):
        issues.append(dict(level=level, rule=rule, key=key, line=line, file=file, detail=detail))

    for kind, key, f, line, loc in entries:
        if key in keys:
            add("duplicate_key", key, line)
        keys.add(key)
        for name in REQUIRED[kind].split():
            if not f.get(name):
                add("missing", key, line, name)
        if kind == "book" and not (f.get("author") or f.get("editor")):
            add("missing", key, line, "author/editor")
        for name, val in [("citekey", key), *f.items()]:
            if re.search(r"TODO|TBD|xxxx|待补", val, re.I):
                add("placeholder", key, loc.get(name, line), name)
        if "year" in f and not (re.fullmatch("[0-9]{4}", f["year"]) and 1990 <= int(f["year"]) <= 2030):
            add("year", key, loc["year"])
        if "doi" in f:
            d = doi(f["doi"])
            if not re.fullmatch(r"10\.[0-9]{4,9}/[^\s{}]+", d):
                add("doi", key, loc["doi"])
            if d in dois:
                add("duplicate_doi", key, loc["doi"], dois[d])
            dois[d] = key
        t = "".join(c for c in unicodedata.normalize("NFKC", f.get("title", "")).casefold() if c.isalnum())
        if t:
            for prev, other in titles.items():
                if t == prev or SequenceMatcher(None, t, prev, autojunk=False).ratio() >= .93:
                    add("similar_title", key, loc["title"], other, "WARN")
                    break
            titles[t] = key
        if boundary and NUMBER.search(" ".join(f.values())):
            standards.add(key)
            if kind != "standard" or not NUMBER.fullmatch(f.get("number", "")) or f.get("year") != "2026" or not f.get("title"):
                add("standard_record", key, line)
    if boundary and not standards:
        add("standard_missing", "T/CAPT 026—2026", 1)
    for file, raw in drafts.items():
        md = file.lower().endswith(".md")
        text = clean(raw, md)
        anchors = [(m.start(), "T/CAPT 026—2026") for m in NUMBER.finditer(text)]
        for key, pos in citations(text, md):
            used.add(key)
            if key not in keys:
                add("dangling", key, text.count("\n", 0, pos)+1, file=file)
            if key in standards:
                anchors.append((pos, key))
        if boundary:
            sentences = list(re.finditer(r"[^。！？!?\n]+", text))
            for pos, key in anchors:
                for i, sentence in enumerate(sentences):
                    if sentence.start() <= pos < sentence.end():
                        for near in sentences[max(0,i-1):i+2]:
                            if re.search(r"(?:我们|团队|本文|本团队)\s*(?:首次|自主)?(?:提出|自创|发明)", near.group()):
                                add("geo_claim", key, text.count("\n", 0, near.start())+1, file=file)
                        break
    for _, key, _, line, _ in entries:
        if drafts and key not in used:
            add("orphan", key, line, level="WARN")
    return issues


def normalize(entries):
    blocks, refs = [], []
    tags = dict(article="J", inproceedings="C", book="M", techreport="R", standard="S", misc="Z")
    for i, (kind, key, f, _, _) in enumerate(entries, 1):
        fields = []
        for name, value in sorted(f.items()):
            value = "\n".join(s.rstrip() for s in value.split("\n"))
            fields.append(f"  {name} = {{{value}}},")
        blocks.append("\n".join(["@"+kind+"{"+key+",", *fields, "}"]))
        author = f.get("author") or f.get("editor") or f.get("organization", "")
        title = f.get("title", "").replace("{", "").replace("}", "")
        if f.get("number") and kind == "standard":
            title += ": " + f["number"]
        source = f.get("journal") or f.get("booktitle") or f.get("publisher") or f.get("institution", "")
        publication = ", ".join(filter(None, [source, f.get("year"), f.get("volume")]))
        if f.get("issue") or (kind == "article" and f.get("number")):
            publication += "(" + (f.get("issue") or f["number"]) + ")"
        if f.get("pages"):
            publication += ": " + f["pages"]
        parts = [re.sub(r"\s+and\s+", ", ", author), title+"["+tags[kind]+"]", publication]
        if f.get("doi"):
            parts.append("DOI: "+doi(f["doi"]))
        refs.append(f"[{i}] " + " ".join(". ".join(filter(None, parts)).split()) + ".")
    return "\n\n".join(blocks)+"\n", "\n".join(refs)+"\n"
