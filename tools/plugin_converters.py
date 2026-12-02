"""The rules for a plugin's file converters, shared by build_plugins.py and
validate.py. Mirrors PluginConverters.convertersOk in the app (#1663).

A converter is a provider with "tool": "convert" that the Files tool's
Convert… asks. It names the files it takes (`extensions` and/or `mimes`, as a
file preview does), the extension it makes (`to`), and up to six `options`
asked first, each a switch or a choice. An app that does not know converters
refuses the whole plugin as having a bad provider, so the plugin's repository
entry needs `"minAppVersion": MIN_APP_VERSION` or later.
"""

from __future__ import annotations

import re

TOOL = "convert"

# The first app version code that knows "convert": the next release after
# 0.6.8rc2 (version code 47).
MIN_APP_VERSION = 48

PROVIDER_ID = re.compile(r"[a-z0-9_-]{1,32}")
EXTENSION = re.compile(r"[a-z0-9][a-z0-9._+-]{0,15}")
MIME = re.compile(r"[a-z0-9][a-z0-9.+-]*/([a-z0-9][a-z0-9.+_-]*\*?|\*)")
OPTION_KEY = re.compile(r"[a-z_][a-z0-9_]{0,31}")
MAX_PROVIDERS = 8
MAX_EXTENSIONS = 64
MAX_MIMES = 16
MAX_OPTIONS = 6
MAX_CHOICES = 12


def is_converter(provider) -> bool:
    return isinstance(provider, dict) and str(provider.get("tool", "")).strip() == TOOL


def has_converters(manifest: dict) -> bool:
    providers = manifest.get("providers", [])
    return isinstance(providers, list) and any(is_converter(p) for p in providers)


def _extension(value) -> str:
    # The app trims, lower-cases and drops a leading dot before it checks.
    s = str(value).strip().lower()
    return s[1:] if s.startswith(".") else s


def _option_problem(option) -> str | None:
    if not isinstance(option, dict):
        return "is not an object"
    key = str(option.get("key", "")).strip()
    if not OPTION_KEY.fullmatch(key):
        return f"key {key!r} must be a-z 0-9 _, starting with a letter or _, up to 32"
    if not str(option.get("label", "")).strip():
        return "needs a label"
    kind = str(option.get("type", "")).strip()
    default = option.get("default", "")
    if not isinstance(default, str):
        return 'default must be text, such as "true" or one of the choices'
    default = default.strip()
    if kind == "switch":
        if default not in ("", "true", "false"):
            return 'a switch\'s default is "true" or "false"'
    elif kind == "choice":
        values = option.get("options", [])
        if not isinstance(values, list) or not 1 <= len(values) <= MAX_CHOICES:
            return f"a choice has 1 to {MAX_CHOICES} values"
        values = [str(v).strip() for v in values]
        if "" in values:
            return "a choice has an empty value"
        if default and default not in values:
            return f"default {default!r} is not one of its values"
    else:
        return f'type {kind!r}: a converter asks only "switch" and "choice"'
    return None


def converter_problems(manifest: dict) -> list[str]:
    """What the app refuses about [manifest]'s converters, in its own terms."""
    providers = manifest.get("providers", [])
    if not isinstance(providers, list) or not has_converters(manifest):
        return []
    out: list[str] = []
    if len(providers) > MAX_PROVIDERS:
        out.append(f"{len(providers)} providers; the app caps at {MAX_PROVIDERS}")
    seen = set()
    for p in providers:
        if not is_converter(p):
            continue
        pid = str(p.get("id", "")).strip() or TOOL
        where = f"converter {pid!r}"
        if not PROVIDER_ID.fullmatch(pid) or pid in seen:
            out.append(f"{where}: an id must be unique, a-z 0-9 _ -, up to 32")
        seen.add(pid)
        extensions = p.get("extensions", [])
        mimes = p.get("mimes", [])
        if not isinstance(extensions, list) or not isinstance(mimes, list):
            out.append(f"{where}: extensions and mimes are lists")
            continue
        if not extensions and not mimes:
            out.append(f"{where} lists no extensions or mimes")
        if len(extensions) > MAX_EXTENSIONS or not all(EXTENSION.fullmatch(_extension(e)) for e in extensions):
            out.append(f"{where}: extensions are up to {MAX_EXTENSIONS}, such as \"jpg\" or \"tar.gz\"")
        if len(mimes) > MAX_MIMES or not all(MIME.fullmatch(str(m).strip().lower()) for m in mimes):
            out.append(f"{where}: mimes are up to {MAX_MIMES} types such as \"text/csv\" or \"image/*\"")
        if not EXTENSION.fullmatch(_extension(p.get("to", ""))):
            out.append(f"{where}: \"to\" is the extension it makes, such as \"pdf\"")
        if "multiple" in p and not isinstance(p["multiple"], bool):
            out.append(f"{where}: multiple is true or false")
        options = p.get("options", [])
        if not isinstance(options, list) or len(options) > MAX_OPTIONS:
            out.append(f"{where}: options are a list of up to {MAX_OPTIONS}")
            continue
        keys = [str(o.get("key", "")).strip() for o in options if isinstance(o, dict)]
        if len(set(keys)) != len(keys):
            out.append(f"{where}: two options share a key")
        for o in options:
            why = _option_problem(o)
            if why:
                name = o.get("key") if isinstance(o, dict) else o
                out.append(f"{where}: option {name!r} {why}")
    return out
