# CSV and JSON: four converters for small data files in the Files tool.
#
#   JSON           a CSV or TSV table as a list of records
#   CSV            a JSON list of records (or JSON Lines) as a table
#   Pretty JSON    JSON indented, one value per line
#   Minified JSON  JSON on one line, with no spaces
#
# The keyboard hands a converter a file of 32 KB or less as text; anything
# bigger arrives without its contents, and is refused with a message.
# Results go back through reply.text_reply, which keeps them inside the
# answer's size limit.

import json

from wm import plugin

import table
from reply import text_reply

TOO_BIG_IN = "This converter reads files of 32 KB or less"
TOO_BIG_OUT = "The result would be too big; this converter makes files of about 70 KB at most"

INDENTS = {"2 spaces": 2, "4 spaces": 4, "Tab": "\t"}


def text_of(request):
    """The file's text, or a clear refusal: too big, or not text."""
    if "text" in request:
        return request["text"]
    if "data" in request:
        raise ValueError(request["name"] + " is not a text file")
    raise ValueError(TOO_BIG_IN)


def load_json(request):
    """The file's JSON. JSON Lines (.jsonl, .ndjson) is read as a list, one value per line."""
    text = text_of(request)
    if request.get("extension") in ("jsonl", "ndjson"):
        values = []
        for number, line in enumerate(text.replace("\r\n", "\n").split("\n")):
            if line.strip():
                try:
                    values.append(json.loads(line))
                except ValueError:
                    raise ValueError("Line " + str(number + 1) + " is not valid JSON")
        return values
    try:
        return json.loads(text)
    except ValueError:
        raise ValueError(request["name"] + " is not valid JSON")


def dumped(value, **how):
    """json.dumps, with a size problem told as one."""
    try:
        return json.dumps(value, ensure_ascii=False, **how)
    except (MemoryError, OverflowError, RecursionError):
        raise ValueError(TOO_BIG_OUT)


@plugin.provider("convert", "csv_json")
def csv_to_json(request):
    options = request.get("options", {})
    text = text_of(request)
    rows = table.read_csv(text, table.guess_delimiter(text, request.get("extension", "")))
    if not rows:
        raise ValueError("The file has no rows")
    types = options.get("types", False)
    if options.get("header", True):
        if len(rows) < 2:
            raise ValueError("The file has a header row and nothing under it")
        items = table.records(rows, types)
    else:
        items = [[table.typed(c) for c in row] if types else row for row in rows]

    # One record at a time, so a result that grows too big is caught before
    # it is built.
    indented = options.get("layout") != "One record per line"
    parts = ["[\n"]
    for i, item in enumerate(items):
        if indented:
            piece = "  " + dumped(item, indent=2).replace("\n", "\n  ")
        else:
            piece = "  " + dumped(item)
        parts.append(piece)
        parts.append(",\n" if i < len(items) - 1 else "\n")
    parts.append("]\n")
    # The indents are much of an indented result, so say how to save them.
    too_big = TOO_BIG_OUT + ". Try the layout One record per line" if indented else TOO_BIG_OUT
    return text_reply(parts, too_big=too_big)


@plugin.provider("convert", "json_csv")
def json_to_csv(request):
    options = request.get("options", {})
    items = table.pick_records(load_json(request))
    if not items:
        raise ValueError("The file has no records")
    header, rows = table.rows_of(items, options.get("nested", True))
    delimiter = ";" if options.get("delimiter") == "Semicolon" else ","
    # A byte-order mark is how Excel knows a CSV file is UTF-8.
    parts = ["﻿"] if options.get("excel", False) else []
    if header is not None:
        parts.append(table.csv_line(header, delimiter))
    for row in rows:
        parts.append(table.csv_line(row, delimiter))
    return text_reply(parts, too_big=TOO_BIG_OUT)


@plugin.provider("convert", "pretty")
def pretty(request):
    options = request.get("options", {})
    data = load_json(request)
    text = dumped(data, indent=INDENTS.get(options.get("indent"), 2), sort_keys=options.get("sort", False))
    return text_reply([text, "\n"], name=request["stem"] + "-pretty", too_big=TOO_BIG_OUT)


@plugin.provider("convert", "minify")
def minify(request):
    data = load_json(request)
    text = dumped(data, separators=(",", ":"))
    return text_reply([text], name=request["stem"] + ".min", too_big=TOO_BIG_OUT)
