"""Checks Open Adapted Paper Format (OAPF) files.

    python check_oapf.py paper.oapf [more.oapf ...]

Says what is wrong with each file, and what could be better. Needs nothing but
Python 3.8 or later and oapf.schema.json, which is beside it. The exit code is 0
when every file is correct and 1 when any is not.

Licensed under CC BY 4.0: Open Adapted Paper Format (OAPF) by ClearLine Paper Studio.
"""
import base64, json, pathlib, re, sys

SCHEMA = json.loads(pathlib.Path(__file__).with_name("oapf.schema.json").read_text(encoding="utf-8"))
DATE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)$")


# ---------- reading ----------
def no_repeats(pairs):
    names = [k for k, _ in pairs]
    for k in names:
        if names.count(k) > 1:
            raise ValueError(f'the member "{k}" is there twice in one object')
    return dict(pairs)


def not_a_number(word):
    raise ValueError(f"{word} is not a number JSON allows")


def load(path):
    data = pathlib.Path(path).read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        raise ValueError("the file starts with a byte order mark")
    return json.loads(data.decode("utf-8"), object_pairs_hook=no_repeats, parse_constant=not_a_number)


# ---------- the parts of JSON Schema that oapf.schema.json uses ----------
def is_type(v, name):
    number = isinstance(v, (int, float)) and not isinstance(v, bool)
    return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str), "number": number, "integer": number and v == int(v)}[name]


def fits(v, s):
    return not list(faults(v, s, ""))


def faults(v, s, at):
    if "$ref" in s:
        target = SCHEMA
        for part in s["$ref"].split("/")[1:]:
            target = target[part]
        yield from faults(v, target, at)
    if "type" in s and not is_type(v, s["type"]):
        yield at, f'should be of type {s["type"]}'
        return
    if "const" in s and v != s["const"]:
        yield at, f'should be {json.dumps(s["const"])}'
    if "enum" in s and v not in s["enum"]:
        yield at, "should be one of " + ", ".join(map(str, s["enum"]))
    if isinstance(v, str):
        if "pattern" in s and not re.search(s["pattern"], v):
            yield at, f'"{v[:40]}" is not in the right form'
        if s.get("format") == "date-time" and not DATE.match(v):
            yield at, f'"{v[:40]}" is not a date and time such as 2026-01-31T09:30:00Z'
    if is_type(v, "number"):
        if "minimum" in s and v < s["minimum"] or "exclusiveMinimum" in s and v <= s["exclusiveMinimum"] or "maximum" in s and v > s["maximum"]:
            yield at, f"{v} is out of range"
    if isinstance(v, list):
        if len(v) < s.get("minItems", 0) or len(v) > s.get("maxItems", len(v)):
            yield at, "has the wrong number of values"
        first = s.get("prefixItems", [])
        for n, x in enumerate(v):
            if n < len(first):
                yield from faults(x, first[n], f"{at}[{n}]")
            elif "items" in s:
                yield from faults(x, s["items"], f"{at}[{n}]")
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                yield at, f'needs "{k}"'
        for k, x in v.items():
            here = f"{at}.{k}" if at else k
            if "propertyNames" in s:
                yield from faults(k, s["propertyNames"], here)
            if k in s.get("properties", {}):
                yield from faults(x, s["properties"][k], here)
            elif isinstance(s.get("additionalProperties"), dict):
                yield from faults(x, s["additionalProperties"], here)
    for part in s.get("allOf", []):
        yield from faults(v, part, at)
    if "anyOf" in s and not any(fits(v, x) for x in s["anyOf"]):
        needs = [" and ".join(x["required"]) for x in s["anyOf"] if "required" in x]
        yield at, "needs " + " or ".join(needs) if needs else "is not in any form allowed here"
    if "oneOf" in s and sum(fits(v, x) for x in s["oneOf"]) != 1:
        yield at, "is not in a form allowed here"
    if "if" in s:
        yield from faults(v, s["then"] if fits(v, s["if"]) else s.get("else", {}), at)


# ---------- what a schema cannot say ----------
def look_deeper(doc, at=""):
    """Yields (where, what, is_error). Only for files the schema accepts."""
    where = lambda *parts: ".".join(filter(None, [at, *parts]))
    if doc.get("kind") == "collection":
        seen = set()
        for n, d in enumerate(doc["documents"]):
            here = where(f"documents[{n}]")
            if d.get("kind") == "collection":
                yield here, "a collection may not hold a collection", True
                continue
            if d.get("id") and d["id"] in seen:
                yield here, f'the id "{d["id"]}" is used by an earlier document', True
            seen.add(d.get("id"))
            yield from look_deeper(d, here)
        return
    if not doc["pages"]:
        yield where("pages"), "there are no pages", True
    if not doc.get("title"):
        yield where("title"), "a title helps people find the file", False
    if not doc.get("id"):
        yield where("id"), "an id lets programs tell a new version from another paper", False
    for name, r in doc.get("resources", {}).items():
        try:
            data = base64.b64decode(r["data"], validate=True)
            if r["type"] == "image/svg+xml" and re.search(rb"<script|\son\w+\s*=|javascript:|<foreignObject|href\s*=\s*[\"'](?!#|data:)", data, re.I):
                yield where("resources", name), "the SVG holds a script or a link to somewhere else", True
        except ValueError:
            yield where("resources", name), "the data is not base64", True

    for sheet_id, sheet in doc["sheets"].items():
        here, pens, ids = where("sheets", sheet_id), sheet.get("pens", {}), {}
        if not sheet.get("description"):
            yield here, "a description lets people who do not see the paper know what it is", False

        def pens_in(v, path):
            if isinstance(v, dict):
                for k, x in v.items():
                    if k == "extensions":
                        continue
                    if k == "pen" or (k in ("left", "right") and path.endswith(".ends")):
                        if isinstance(x, str) and x not in pens:
                            yield f"{path}.{k}", f'there is no pen "{x}"', True
                    yield from pens_in(x, f"{path}.{k}")
            elif isinstance(v, list):
                for n, x in enumerate(v):
                    yield from pens_in(x, f"{path}[{n}]")

        items = sheet.get("items", [])
        yield from pens_in(items, f"{here}.items")
        for n, i in enumerate(items):
            spot = f"{here}.items[{n}]"
            if "id" in i:
                if i["id"] in ids:
                    yield spot, f'the id "{i["id"]}" is used by an earlier item', True
                ids[i["id"]] = i
            if i["type"] not in SCHEMA_ITEMS and not i.get("fallback"):
                yield spot, f'items of type "{i["type"]}" are not in OAPF 1.0 and there is no fallback', False
            if i["type"] == "image" and i["resource"] not in doc.get("resources", {}):
                yield spot, f'there is no resource "{i["resource"]}"', True
            b = i.get("box")
            if b and (b["x"] < -0.01 or b["y"] < -0.01 or b["x"] + b["width"] > sheet["size"]["width"] + 0.01 or b["y"] + b["height"] > sheet["size"]["height"] + 0.01):
                yield spot, "part of it is off the sheet", False
        for n, i in enumerate(items):
            if "of" in i and i["of"] not in ids:
                yield f"{here}.items[{n}]", f'there is no item "{i["of"]}"', True

    for n, page in enumerate(doc["pages"]):
        here, sheet = where(f"pages[{n}]"), doc["sheets"].get(page["sheet"])
        if not sheet:
            yield here, f'there is no sheet "{page["sheet"]}"', True
            continue
        items = {i["id"]: i for i in sheet.get("items", []) if "id" in i}
        if page.get("content") and not page.get("description"):
            yield here, "a description lets people who do not see the page know what is on it", False
        for k, c in enumerate(page.get("content", [])):
            spot, kind = f"{here}.content[{k}]", c["type"]
            if isinstance(c.get("pen"), str) and c["pen"] not in sheet.get("pens", {}):
                yield spot, f'there is no pen "{c["pen"]}"', True
            if kind == "ink" and len(c["points"]) % len(c.get("channels", "xy")):
                yield spot, "the points do not come out even with the channels", True
            if kind not in ("text", "fill"):
                continue
            i = items.get(c["in"])
            if not i:
                yield spot, f'there is no item "{c["in"]}"', True
            elif kind == "fill":
                if i["type"] != "grid":
                    yield spot, f'"{c["in"]}" is not a grid', True
                elif len(c["cells"]) % 2:
                    yield spot, "cells need a column and a row each", True
                elif any(v >= i["columns"] for v in c["cells"][::2]) or any(v >= i["rows"] for v in c["cells"][1::2]):
                    yield spot, "it colors a square that is not on the grid", True
            elif not i.get("margin" if c.get("place") == "margin" else "writing"):
                yield spot, f'"{c["in"]}" has no place for these words', True
            elif i["type"] == "ruling":
                if not 1 <= c.get("row", 0) <= i["rows"]["count"]:
                    yield spot, "the row is not one of the rows", True
                if c.get("part", 1) > i.get("margin", {}).get("parts", 1):
                    yield spot, "the margin does not have that many parts", True


SCHEMA_ITEMS = {rule["if"]["properties"]["type"]["const"] for rule in SCHEMA["$defs"]["item"]["allOf"]}


def check(path):
    """Returns two lists of messages: what is wrong, and what could be better."""
    try:
        doc = load(path)
    except (ValueError, RecursionError) as e:
        return [f"This is not a JSON file a reader can trust: {e}"], []
    if not isinstance(doc, dict) or not isinstance(doc.get("oapf"), str):
        return ['This is not an OAPF file: it has no "oapf" member'], []
    if not re.match(r"^1\.\d+$", doc["oapf"]):
        return [f'This checker knows version 1 of the format, and the file says "{doc["oapf"][:20]}"'], []
    wrong = list(dict.fromkeys(f"{at or 'the document'}: {what}" for at, what in faults(doc, SCHEMA, "")))
    if wrong:
        return wrong, []
    deeper = list(look_deeper(doc))
    advice = [f"{at}: {what}" for at, what, error in deeper if not error]
    if next(iter(doc)) != "oapf":
        advice.append('the document: "oapf" is best as the first member')
    if doc.get("requires"):
        advice.append(f'requires: only programs that know {", ".join(doc["requires"])} can open this file')
    return [f"{at}: {what}" for at, what, error in deeper if error], advice


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    failed = False
    for path in sys.argv[1:]:
        wrong, advice = check(path)
        failed |= bool(wrong)
        print(f"{path}: {'NOT CORRECT' if wrong else 'correct'}")
        for m in wrong:
            print(f"  Wrong: {m}")
        for m in advice:
            print(f"  Could be better: {m}")
    sys.exit(failed)
