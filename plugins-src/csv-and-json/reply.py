# Hands a text result back to the keyboard within its size limit.
#
# The keyboard reads a converter's answer as one string,
# json.dumps({"value": reply}), and the interpreter's strings stop at
# 100,000 characters. In that string every character outside ASCII takes six
# (ক), so text in Bengali or Russian fills it six times as fast as
# English. When the text does not fit that way, its UTF-8 bytes as base64
# often do (four characters for three bytes), so this tries both.
#
# Everything is measured in pieces, never as one big string, so a result
# that is too big ends in a clear message and not a limit error.

import base64
import json

# Room for the rest of the answer: {"value": {"text": ..., "name": ...}}.
LIMIT = 98_000

# json.dumps works on this many characters at a time when measuring.
_CHUNK = 2_000


def escaped_length(piece, stop=LIMIT):
    """How many characters [piece] takes inside a JSON string. Stops counting past [stop]."""
    n = 0
    for start in range(0, len(piece), _CHUNK):
        n += len(json.dumps(piece[start:start + _CHUNK])) - 2
        if n > stop:
            break
    return n


def text_reply(parts, name=None, too_big="The result is too big for this converter"):
    """[parts], joined, as the converter's answer: {"text"} when it fits,
    else {"data"} with its UTF-8 bytes. Raises ValueError with [too_big]
    when neither fits."""
    escaped = 0
    for piece in parts:
        escaped += escaped_length(piece, LIMIT - escaped)
        if escaped > LIMIT:
            break
    if escaped <= LIMIT:
        reply = {"text": "".join(parts)}
    else:
        size = 0
        for piece in parts:
            size += len(piece.encode("utf-8"))
        if (size + 2) // 3 * 4 > LIMIT:
            raise ValueError(too_big)
        data = b"".join(piece.encode("utf-8") for piece in parts)
        reply = {"data": base64.b64encode(data).decode("ascii")}
    if name:
        reply["name"] = name
    return reply
