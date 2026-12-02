# WM Keyboard Addon Repository Format

Version 1 · status: **implemented** — shipping in WM Keyboard

WM Keyboard can install extra **themes, layouts, dictionaries, snippet packs, sticker packs, icon packs, fonts, emoji fonts, key sounds and vocabulary packs** from the web. Anyone can publish these by putting a small **manifest** and the addon files in a public Git repository (GitHub, GitLab, a raw host — anything that serves files over `https`). Users add a repository by pasting its URL into the app.

A repository is nothing more than an **index over files the app already knows how to import** — the addon files are the same formats the app produces when you export a theme/layout/etc. from the app itself. There is no packaging, signing or build step.

> The full, forkable sample lives at
> **https://github.com/wasi-master/wmkeyboard-addon-repository** — clone it as a starting point.

---

## 1. Repository layout

```
wmkeyboard-repo.json      ← required: the manifest (repo root)
icon.png                  ← optional: repo icon
README.md                 ← optional but recommended
themes/       *.wmtheme.json
layouts/      *.wmlayout.json
dictionaries/ <langId>.txt
vocabulary/   *.wmvocab.json
snippets/     *.wmsnippets.json
stickers/     *.wmstickers
icons/        *.wmicons
fonts/        *.ttf, *.otf     ← text faces and emoji faces alike
sounds/       *.mp3
previews/     *.png            ← optional screenshots
```

Folder names are a convention, not a rule — the manifest's `path` fields are what actually locate files.

## 2. The manifest — `wmkeyboard-repo.json`

Must sit at the repository root and validate against
[`wmkeyboard-repo.schema.json`](wmkeyboard-repo.schema.json) (JSON Schema draft 2020-12).

```json
{
  "$schema": "https://raw.githubusercontent.com/wasi-master/wmkeyboard-addon-repository/main/docs/addons/wmkeyboard-repo.schema.json",
  "format": "wmkeyboard-repo",
  "version": 1,
  "repo": {
    "id": "com.example.coolpack",
    "name": "Cool Addon Pack",
    "description": "Dark themes and extra layouts.",
    "author": "Some Creator",
    "homepage": "https://github.com/user/wmkeyboard-addons",
    "icon": "icon.png",
    "updatedAt": "2026-07-22"
  },
  "addons": [ /* AddonEntry[] */ ]
}
```

| Field | Req | Notes |
|---|---|---|
| `$schema` | | Optional URL to `wmkeyboard-repo.schema.json` (e.g. `raw.githubusercontent.com` link) for IDE autocompletion & validation. |
| `format` | ✔ | Magic tag, exactly `"wmkeyboard-repo"`. The client rejects anything else. |
| `version` | ✔ | Manifest schema version. Currently `1`. |
| `repo.id` | ✔ | Stable id, reverse-DNS recommended. Namespaces installed addons. |
| `repo.name` | ✔ | Shown in the repo list. |
| `repo.{description,author,homepage,icon,updatedAt}` | | Optional metadata. `icon` is relative or absolute (see §4). |
| `addons` | ✔ | Array of addon entries (§3). May be empty. |

Unknown fields are ignored, so future versions can add fields without breaking old clients.

## 3. Addon entry

```json
{
  "id": "midnight",
  "type": "theme",
  "name": "Midnight",
  "version": "1.2.0",
  "author": "Some Creator",
  "description": "Deep blue dark theme.",
  "tags": ["dark", "blue"],
  "path": "themes/midnight.wmtheme.json",
  "sha256": "…64 hex chars…",
  "sizeBytes": 24680,
  "previews": ["previews/midnight.png"],
  "minAppVersion": 40,
  "langId": "fr",
  "langIds": ["en", "ru", "el"],
  "license": "OFL-1.1",
  "licenseFile": "fonts/OFL-LICENSE.txt",
  "requires": ["some-font", "some-sound"]
}
```

| Field | Req | Notes |
|---|---|---|
| `id` | ✔ | Unique within the repo. |
| `type` | ✔ | `theme` \| `layout` \| `dictionary` \| `snippets` \| `stickers` \| `icon_pack` \| `font` \| `emoji_font` \| `sound` \| `sound_pack` \| `plugin` \| `vocabulary`. |
| `name` | ✔ | Display name. |
| `version` | ✔ | **Semver** string. Bump it to offer an update. |
| `path` | ✔ | Payload location — relative to the manifest, or an absolute `https` URL (§4). |
| `author`, `description`, `tags` | | Display / search metadata. |
| `sha256` | | Lowercase hex SHA-256 of the payload; verified before install when present. **Optional** — an addon without one installs normally and is shown as unverified. |
| `sizeBytes` | | Payload size, for the UI and a pre-download guard. Optional; the client caps every download regardless. |
| `previews` | | Screenshot images (relative or absolute). |
| `minAppVersion` | | App `versionCode` floor; older apps hide/disable the addon. |
| `langId` | *dict* | **Required for `dictionary` and `vocabulary`**, optional hint for `layout`. Must be a registered language id (§5). |
| `langIds` | | Languages this addon covers, when one id isn't enough. See [Language coverage](#language-coverage). |
| `license` | | Licence identifier — SPDX where one fits (`MIT`, `OFL-1.1`, `CC0-1.0`, `CC-BY-4.0`), otherwise any short name. Shown on the addon's page. |
| `licenseText` | | Full licence text, inline. |
| `licenseFile` | | Licence text as a file, relative or absolute; fetched when the user opens it. |
| `localizations` | | The same `dictionary`, `emoji_keywords` or `vocabulary` addon in other languages, one payload each. See [Localized addons](#localized-addons). Ignored for every other type. |
| `variants` | | Other builds of the same addon for the user to choose between, such as an emoji font in 3D, flat and high-contrast styles. See [Addons with variants](#addons-with-variants). Ignored for the per-language types, whose choices are `localizations`. |
| `variantName` | | What the entry's own payload is called among its `variants`, such as `"3D"`. Defaults to "Standard". |
| `requires` | | Ids of other entries **in this same manifest** the addon was designed with — a theme naming its font and sound. Soft: the install screen offers to download them together, and skipping them still installs a working addon that falls back to the user's global choices. Unresolvable ids are ignored. |
| `fileTypes`, `fileNames` | *plugin* | Extensions (lower case, no dot) and whole file names the plugin shows or colours in the Files tool, which offers it for such a file when nothing installed draws it. `tools/build_index.py` derives both from the plugin's `previews` and `syntax`; don't write them by hand. |

### Licensing

None of the three licence fields is required, but state something. An addon
with no licence is one nobody can safely reuse, and for a font or an icon set
it is the first thing anyone asks. `tools/validate.py` warns when all three are
absent.

Use whichever fits:

- **`license` alone** — enough for a well-known licence. `"license": "MIT"`.
- **`license` + `licenseFile`** — the usual choice. The identifier shows on the
  addon's page; tapping it fetches and displays the full text. Point it at the
  licence file already sitting beside your payload:
  `"licenseFile": "fonts/OFL-LICENSE.txt"`.
- **`licenseText`** — the whole text inline, for a short custom licence with no
  identifier worth quoting. It travels in the manifest, so keep it short: every
  client downloads it whether or not anyone reads it.

The app shows the identifier in the addon's Details, and opens the text in a
dialog when there is one. Nothing is enforced — this is metadata for the person
deciding whether to install, not a licence check.

### Language coverage

`langIds` says which languages an addon is *for*. It matters most for fonts:
plenty of faces carry Latin and nothing else, and offering one in the Bengali
font picker offers a keyboard of empty boxes.

```json
{ "id": "caveat", "type": "font", "langIds": ["en"] }
{ "id": "inter",  "type": "font", "langIds": ["en", "ru", "el"] }
```

The app groups the pickers by script, so a font is offered wherever any of its
languages is written: `en` reaches the English picker (which also drives Cyrillic
and Greek), `bn` the Bengali one. **Omitting `langIds` makes no claim**, and the
font is offered everywhere — the right default for a face with broad coverage,
and what every font published before this field existed gets.

Dictionaries and vocabulary packs use the singular `langId` instead, and must: a word
list has exactly one language. `langIds` is ignored for them.

### Localized addons

One idea often needs a word list per language. A medical dictionary in English,
Spanish and Brazilian Portuguese is still one medical dictionary, so publish it
as one entry rather than three cards that repeat every field. The entry's own
`path` and `langId` are the base list. Each item in `localizations` adds another:

```json
{
  "id": "medical",
  "type": "dictionary",
  "name": "Medical & Clinical Dictionary",
  "version": "1.0.0",
  "path": "dictionaries/medical/en.txt",
  "langId": "en",
  "license": "CC0-1.0",
  "localizations": [
    { "locale": "es", "path": "dictionaries/medical/es.txt", "name": "Diccionario médico" },
    { "locale": "es-419", "path": "dictionaries/medical/es-419.txt", "sha256": "…", "sizeBytes": 14210 },
    { "locale": "pt-BR", "path": "dictionaries/medical/pt-BR.txt", "version": "1.1.0" }
  ]
}
```

| Field | Req | Notes |
|---|---|---|
| `locale` | ✔ | A registered language id (§5), optionally followed by a hyphen and a region: `es`, `es-419`, `pt-BR`. The language picks the folder the list installs into. The region only tells two lists for one language apart. |
| `path` | ✔ | This language's payload, resolved like the entry's own `path`. |
| `sha256`, `sizeBytes` | | As on the entry, for this payload. `tools/build_index.py` fills them in. |
| `name`, `description` | | Shown in place of the entry's own, for this language. |
| `version` | | Semver for this language alone, so one translation can be updated without the others. Defaults to the entry's `version`. |

Everything else (type, author, licence, tags, previews, `requires`) is the
entry's. A localization with no `path`, a malformed `locale`, the same `locale`
twice, or the base `langId` again is dropped, and the rest of the addon still
loads. `tools/validate.py` reports each of those as an error, and checks the
language part of `locale` against [`tools/lang_ids.txt`](../../tools/lang_ids.txt).

The app shows one card. On the addon's page, each language is a row with its own
install, update and uninstall, and each is tracked under its own install key,
`<repoId>/<id>@<locale>`. The download arrow on the card installs one list for
every keyboard language the user has turned on. Within a language it picks the
phone's region, then `-419` for a phone set to a Latin American country, then the
list with no region. A user who types none of the addon's languages gets the base
list. An older app ignores `localizations` and offers the base list alone.

Because the install key of the base list is `<repoId>/<id>`, keep an existing
entry's `id` when adding languages to it. Renaming it orphans every install.

### Addons with variants

Some addons come in several builds of the same thing: Fluent Emoji in its 3D,
flat and high-contrast sets, or an emoji font at two picture sizes. Publish them
as one entry. The entry's own `path` is the first build, named by `variantName`,
and each item in `variants` adds another:

```json
{
  "id": "fluent-emoji",
  "type": "emoji_font",
  "name": "Fluent Emoji",
  "version": "1.1.0",
  "path": "fonts/fluent-emoji.ttf",
  "variantName": "3D",
  "license": "MIT",
  "variants": [
    { "id": "flat", "name": "Flat", "path": "fonts/fluent-emoji-flat.ttf",
      "previews": ["previews/fluent-emoji-flat.jpg"] },
    { "id": "high-contrast", "name": "High contrast", "path": "fonts/fluent-emoji-high-contrast.ttf",
      "description": "Black and white, with strong outlines." }
  ]
}
```

| Field | Req | Notes |
|---|---|---|
| `id` | ✔ | Unique within the entry. Letters, digits, `.`, `_` and `-`. Never reuse one: it is part of the install key. |
| `path` | ✔ | This build's payload, resolved like the entry's own `path`. |
| `name` | | What the user picks it by. Defaults to `id`. |
| `sha256`, `sizeBytes` | | As on the entry, for this payload. |
| `version` | | Semver for this build alone. Defaults to the entry's `version`. |
| `description` | | One line on what sets this build apart, shown in its row. |
| `previews` | | Screenshots of this build. The addon's page shows every variant's screenshots together. |
| `minAppVersion` | | An app floor for this build alone, such as a file larger than older apps accept. |

Everything else (type, author, licence, tags, `requires`) is the entry's. A
variant with no `path`, a malformed `id`, or an `id` used twice is dropped, and
the rest of the addon still loads.

The app shows one card. On the addon's page, each build is a row with its own
install, update and uninstall, tracked under `<repoId>/<id>@<variant id>` and
installed under the entry's name with the variant's after it, as in
"Fluent Emoji (Flat)". The user can install one, several, or all of them with
**Install all**, and switch between installed ones wherever that type is
chosen. The download arrow on the card installs the entry's own build. An older
app ignores `variants` and offers the entry's own build alone, so keep that one
a complete addon.

## 4. Path & URL resolution (hybrid model)

`path`, `previews[]` and `repo.icon` are each **either**:

- a path **relative to the manifest URL's directory** — e.g. `themes/midnight.wmtheme.json`; or
- an absolute `https://` URL — point anywhere (a GitHub Release asset, a CDN, another repo).

The app derives the raw manifest URL from what the user pastes:

| User pastes | Manifest fetched from |
|---|---|
| `https://github.com/USER/REPO` | `https://raw.githubusercontent.com/USER/REPO/HEAD/wmkeyboard-repo.json` |
| `https://github.com/USER/REPO/tree/BRANCH` | …/`BRANCH`/wmkeyboard-repo.json |
| a direct `raw.githubusercontent.com/.../wmkeyboard-repo.json` | used as-is |
| any other `https` URL to a manifest | used as-is |

Relative paths resolve against that manifest URL's directory. **`https` only** — plain `http` and non-URL schemes are rejected.

## 5. Payload formats (these ARE the app's native import/export formats)

| `type` | File | Format |
|---|---|---|
| `theme` | `*.wmtheme.json` | One `ThemeSpec` object (the app's theme export). **The only payload with no `format`/`version` envelope** — it is the bare object, so a theme file is identified by its extension rather than a magic tag. Background images travel base64-embedded inside the JSON, so the file is self-contained. Colors are decimal ARGB longs (`0xAARRGGBB`). |
| `layout` | `*.wmlayout.json` | Envelope `{ "format":"wmkeyboard-layout", "version":1, "layout": { …LayoutSpec… } }` — the app's layout export. |
| `dictionary` | `<langId>.txt` | Plain UTF-8, one entry per line: `word<space>frequency` (frequency optional, default 1). `#` starts a comment. May be gzipped (`.txt.gz`) for transport. |
| `snippets` | `*.wmsnippets.json` | `{ "format":"wmkeyboard-snippets", "version":1, "snippets":[ { "id":1, "label":"…", "text":"…", "trigger":"…"?, "triggerPattern":"…"?, "triggerWords":3? }, … ] }`. Ids are reassigned on import. `trigger` is one exact word; `triggerPattern` is an anchored regular expression over the last `triggerWords` words before the cursor (default 3, max 8), whose captures reach `text` as `$1`…`$9` — see the app's Snippets documentation. A snippet carrying both keeps the word. Both pattern fields are written only when set, so a pack of plain snippets looks exactly as it always did. |
| `stickers` | `*.wmstickers` | ZIP archive containing a `pack.json` envelope (`"format":"wmkeyboard-stickers"`, `"version":1`, `pack` metadata with its `stickers[]`) and the image files under `stickers/`. See [Sticker packs](#sticker-packs). |
| `icon_pack` | `*.wmicons` | ZIP archive containing a `pack.json` envelope (`"format":"wmkeyboard-icons"`, `"version":1`, `pack` metadata) and one SVG per replaced icon under `icons/`, named for its slot. See [Icon packs](#icon-packs). |
| `font` | `*.ttf`, `*.otf` | Standard TrueType or OpenType font file used for keyboard key labels and text typography. Declare `langIds` when the face only covers some scripts. |
| `emoji_font` | `*.ttf`, `*.otf` | A font whose glyphs are emoji — Twemoji, OpenMoji and the like. Same file format as `font`, kept a separate type because it is chosen in a different place (Emoji settings, not the key-label pickers) and because a colour emoji font on the key labels is not a choice anyone makes on purpose. Colour builds (`COLR`/`CBDT`) draw in colour on Android 8+; a monochrome outline build takes the keyboard's text colour. **Installing one switches to it**, since there is exactly one slot it can go in. Up to 256 MB (64 MB for a `font`); apps before version code 46 take 64 MB, so give a larger build `"minAppVersion": 46`. |
| `sound` | `*.mp3` | A single short key-press sound. Keep it under ~300 ms and a few tens of KB: it is loaded into a `SoundPool` and replayed on every keystroke. |
| `plugin` | `*.wmplugin` | ZIP archive containing a `plugin.json` manifest (`"format":"wmkeyboard-plugin"`) and a Python script. **The only payload that is code rather than data** — see [Plugins](#plugins). |
| `vocabulary` | `*.wmvocab.json` (may be gzipped as `.wmvocab.json.gz`) | Envelope `{ "format":"wmkeyboard-vocab", "version":1, "pack": { "id", "name", "langId", … }, "words": [ { "word", "pos", "ipa", "senses", "synonyms", "antonyms", "triggers", … } ] }` — the app's own vocabulary-pack format, the same file it writes when you export a list you made in the app. **`langId` is required**, like a dictionary. At most 8 MB as downloaded and 8 MB once inflated, and the app reads the first 5,000 words; app version code 14 (0.5.3) is the first to install one. The full record shape is documented in the [wmkeyboard-data repository](https://github.com/wasi-master/wmkeyboard-data/tree/main/vocab). |

To make a theme/layout/snippet/sticker/icon/vocabulary payload, just **export it from the app** and drop the file into your repo — the exported files already match these formats.


### Plugins

```
cipher.wmplugin
├── plugin.json
└── main.py
```

```json
{
  "format": "wmkeyboard-plugin",
  "version": 1,
  "id": "com.example.cipher",
  "name": "Cipher Tool",
  "pluginVersion": "1.0.0",
  "author": "Example Author",
  "description": "Caesar and Vigenere ciphers.",
  "apiVersion": 4,
  "language": "python",
  "entry": "main.py",
  "permissions": []
}
```

A plugin is a Python script that draws a small tool panel, adds buttons to the
selection bar, or both. It runs on WM Keyboard's own Python, a subset of the
language (PyMini's), in a sandbox with no way to read what the user types, read
the text field beyond a selection the user tapped an action on, read the
clipboard, or use the network. See `docs/plugins/` in the app repository for
the developer guide and the full security model.

`apiVersion` is 4 and `language`, when present, must be `"python"`. Lua plugins
(no `language` and `apiVersion` 3 or lower, or `"language": "lua"`) are refused
by app version 43 and later, which no longer runs Lua, so give a Python plugin
`minAppVersion: 43` in the repository entry.

A plugin with a file converter (a provider with `"tool": "convert"`, offered
under **Convert…** in the Files tool) is refused whole by apps before version
code 48, which do not know that tool, so its entry needs `"minAppVersion": 48`.
`tools/validate.py` checks for it, and `tools/plugin_converters.py` holds the
rules the app applies to converters.

Three things differ from every other type, all because the payload is code:

- **`sha256` is required.** The app refuses to install a plugin it cannot
  verify. `tools/build_index.py` fills it in; `tools/validate.py` fails without
  it.
- **The id must be a safe path segment** — lowercase, 3–64 characters of
  `a-z 0-9 . _ -`, starting alphanumeric — because it becomes the plugin's
  directory on the device.
- **Unknown `permissions` values refuse the install.** That is also how an older
  app version safely declines a plugin built against a newer API: it does not
  install something whose capabilities it cannot describe to the user.

The script must be plain UTF-8 source with a `.py` entry. Build archives with
`tools/build_plugins.py`, which zips `plugins-src/<name>/` deterministically so
rebuilds do not churn the index, and check them with `tools/test_plugins.py`,
which runs each plugin's `test.py` on `wm-python-cli`.

### Sticker packs

```
mypack.wmstickers
├── pack.json
└── stickers/<stickerId>.<ext>
```

```json
{
  "format": "wmkeyboard-stickers",
  "version": 1,
  "appVersion": 41,
  "appVersionName": "1.4.0",
  "pack": {
    "id": "undraw-illustrations",
    "name": "unDraw Everyday Moments",
    "author": "…",
    "description": "…",
    "stickers": [
      { "id": "airplane", "fileName": "airplane.png", "mime": "image/png", "name": "Airplane" }
    ]
  }
}
```

Unlike icon packs, sticker entry names **are** listed explicitly — `id` keys the sticker,
`name` is what the user searches, and `fileName` locates the image inside the archive.

`stickers[]` belongs **inside `pack`**: that is what the app writes on export and what it
reads back. Three near-misses are accepted anyway, because they are what hand-written packs
actually do — `stickers[]` beside `pack` rather than inside it, `file` instead of `fileName`,
and a path (`stickers/airplane.png`) instead of a bare name. None of those values is ever
used as a path: every image is written under a name the app derives from a freshly minted
id, so a `..` in one finds no image and is reported rather than escaping anywhere.

A pack whose list is empty, or whose every entry names an image the archive doesn't hold, is
**refused** with the reason for each. An empty pack would otherwise install, appear in the
list and contain nothing, which reads as the app having lost the images.

`mime` is informational — images are re-encoded into the app's own sticker storage on import,
so any common raster format works. Limits: at most 500 entries and 64 MB per archive,
200 stickers per pack and 50 packs installed.

`appVersion` / `appVersionName` record the app build that wrote the file. They are informational
— import ignores them — and both are optional in a hand-built pack.

### Icon packs

```
mypack.wmicons
├── pack.json
└── icons/<slotId>.svg
```

```json
{
  "format": "wmkeyboard-icons",
  "version": 1,
  "appVersion": 41,
  "appVersionName": "1.4.0",
  "pack": {
    "id": "rounded",
    "name": "Rounded",
    "author": "…",
    "description": "…",
    "version": "1.0.0",
    "slots": ["tool.clipboard", "key.enter_send", "…"]
  }
}
```

`appVersion` / `appVersionName` record the app build that exported the pack. They are
informational — import ignores them — and can be left out of a hand-built pack.

**Slot ids are the file names.** An icon for `tool.clipboard` is
`icons/tool.clipboard.svg`. The four slot groups are:

| Group | Ids | Count |
|---|---|---|
| Tools | `tool.<toolbar tool>` — `tool.clipboard`, `tool.gif`, `tool.sticker`, `tool.voice`, … | 58 |
| Keys | `key.shift`, `key.shift_on`, `key.shift_lock`, `key.backspace`, `key.globe`, `key.emoji`, and `key.enter` plus `key.enter_{search,send,go,next,previous,done}` | 13 |
| Toolbar chrome | `chrome.toolbox`, `chrome.panel_back`, `chrome.suggestions_expand`, `chrome.emoji_shortcut`, `chrome.search_close`, `chrome.incognito` | 6 |
| Emoji tabs | `emoji_tab.search`, `emoji_tab.recent`, `emoji_tab.most_used`, and one per category (`smileys`, `people`, `animals`, `nature`, `food`, `travel`, `activities`, `objects`, `symbols`, `flags`) | 13 |

A pack does **not** have to be complete: any slot it leaves out keeps the app's
built-in icon. The `slots` list is advisory — the app walks the archive's
entries and keeps every one whose name matches a slot it knows, so a pack
assembled by hand still works if the manifest is out of date. Files naming a
slot the installed version has no idea about are dropped and reported, never
stored.

**Colour.** An SVG that declares no colours — `fill="none"`, `currentColor`, or
nothing at all — is drawn in the theme's colour and picks up the per-tool accent
colours, exactly like a built-in icon. An SVG that sets real colours keeps them
and stops following the theme. Prefer the first unless the pack is deliberately
a colour set.

**Supported SVG.** `<path>`, `<rect>`, `<circle>`, `<ellipse>`, `<line>`,
`<polyline>`, `<polygon>`, `<g transform>` (translate/scale/rotate/matrix),
presentation attributes and inline `style`, and `#rgb`/`#rrggbb`/`#rrggbbaa`/
`rgb()`/named colours. Text, embedded images, `<use>`, gradients, filters, masks
and CSS `<style>` blocks are skipped — an icon that leans on them renders as
whatever is left rather than failing to import. Each SVG must be under 256 KB,
and the archive under 8 MB with at most 400 entries.

A DOCTYPE declaration causes the file to be **rejected outright**: packs are
untrusted input, and an external entity there would be a file-disclosure hole.
Do not ship SVGs with one — most exporters can be told to omit it.

### The registered-language constraint

Dictionaries and layouts attach to a language by `langId` (e.g. `en`, `fr`, `bn`). The app can only accept a `langId` that is **already built into it**. A dictionary for a brand-new language the app has never heard of cannot be added as data alone today — that needs an app update that registers the language. So: pick a `langId` the current app supports.

## 6. Install links

A repository README, a blog post or a share sheet can link straight into the
app:

| Link | Opens |
|---|---|
| `wmkeyboard://addons` | the Addons screen |
| `wmkeyboard://repo?url=<repo or manifest URL>` | the Addons screen with the add-repository dialog pre-filled |
| `wmkeyboard://addon?repo=<repo or manifest URL>&id=<addonId>` | that addon's page |

The URL is percent-encoded and resolved by the same rules as pasted input
(§4) — **`https` only**.

A link can never install anything or add a repository on its own. It navigates
to a page showing the repository's host, the addon and its author, and the user
taps Install; that tap is also what adds the repository to their list. Treat the
links as a shortcut to the page, not as an install button.

Most READMEs, chat apps and Markdown renderers refuse to make a
`wmkeyboard://` link tappable. Write the same link as an `https` address on the
docs site's `/open/` page instead, which the app claims as an App Link: on a
phone with WM Keyboard it opens the app directly, and anywhere else the page
loads and offers a button.

| Link | Same as |
|---|---|
| `https://wmkeyboard.app/open/?repo=<repo URL>` | `wmkeyboard://repo?url=<repo URL>` |
| `https://wmkeyboard.app/open/?repo=<repo URL>&id=<addonId>` | `wmkeyboard://addon?repo=<repo URL>&id=<addonId>` |

### The "Add repository" badge

For the top of a README, next to the store badges people already know. Put
your repository's address, percent-encoded, after `?repo=`:

```html
<a href="https://wmkeyboard.app/open/?repo=https%3A%2F%2Fgithub.com%2Fyou%2Fyour-addons"><img src="https://wmkeyboard.app/badges/add-repository.png" alt="Add repository to WM Keyboard" height="72"></a>
```

The image is the size of the Google Play, F-Droid and Obtainium "Get it on"
badges, margin included, so all of them line up at one `height`. Tapping it
opens the add-repository dialog with your address filled in; nothing is fetched
until the user taps **Add**.

## 7. Versioning & updates

- Bump an addon's `version` (semver) to publish an update; the app compares it against the installed version and offers **Update**.
- Bump `repo.updatedAt` when you change the manifest.
- Never recycle an `id` for a different addon — ids are how installs are tracked.

## 8. Publishing checklist

1. Put `wmkeyboard-repo.json` at the repo root; list every addon.
2. Add the payload files; set each `path`.
3. Optionally fill `sha256` and `sizeBytes`. **Neither is required** — a manifest without them
   is valid and its addons install normally, just marked unverified. If you do want them, don't
   compute them by hand; run `python3 tools/build_index.py` (in the
   [sample repo](https://github.com/wasi-master/wmkeyboard-addon-repository/blob/main/tools/build_index.py))
   after every payload change and it keeps them current.
4. State a licence on every addon — `license`, and `licenseFile` when you have the text.
5. Validate: `python3 tools/validate.py` runs the JSON Schema plus the file-existence and
   checksum checks a schema can't express. It also reads each local vocabulary pack the way
   the app does and prints its card count.
6. Push to a public `https` host and share the repo URL.

See also: [CLIENT_DESIGN.md](CLIENT_DESIGN.md) for how the app fetches, resolves and installs these.
