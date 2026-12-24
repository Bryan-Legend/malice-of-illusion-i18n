# Malice of Illusion: localized web editions

Hosted at https://bryan-legend.github.io/malice-of-illusion-i18n/
English Version: https://bryan-legend.github.io/malice-of-illusion-i18n/en/

No spoilers in this file. **Players: do not open `tr/`, `strings_ja.json`, `source/data/` or any `site/*/data/`.**

Original: https://malice.ibarayugi.com/
Languages: Japanese original `ja` (copied from `source/`), English `en`, Simplified Chinese `zh-Hans`, Korean `ko`, German `de`, French `fr`, Spanish `es`, Traditional Chinese `zh-Hant`, Vietnamese `vi`, Thai `th`, Brazilian Portuguese `pt-BR`, Indonesian `id`, Russian `ru`, Polish `pl`, Italian `it`, Dutch `nl`, Turkish `tr`, Czech `cs`, Ukrainian `uk`

- `source/`: copy of the Japanese site (`fetch.py` downloads any missing pages and assets)
- `strings_ja.json`: every unique Japanese string, numbered (made by `extract.py`)
- `tr/<lang>/part*.txt`: the script, `number|text`. Edit story wording here.
- `ui/<lang>.json`: menus, buttons, home page, floor-plan labels
- `floorplan.py [lang]`: redraws the two floor plans into `images/<lang>/`
- `build.py [lang]`: creates `site/<lang>/` and reports anything missing or untranslated
- `BASE` at the top of `build.py` is the site's public address, used for canonical and hreflang links. Change it if the site moves, then rebuild.
- `check.mjs <lang>`: opens every page in headless Edge and reports faults by page id

Run: `python -m http.server 8000 --directory site`, then open http://localhost:8000
Add a language: copy `ui/en.json` and `tr/en/`, translate them, then run the three scripts above for that code.

Translators: materials described as "new" or "old, worn", and the characters used to write names, must be kept exactly.
