# License data

The source for the plugin and Python sections of [`THIRD_PARTY_LICENSES.md`](../THIRD_PARTY_LICENSES.md). The `pistomp-manual` plugin table uses the same files.

| File | What it holds | How it changes |
| --- | --- | --- |
| `lv2-plugins.json` | Every plugin in `lv2plugins.tar.gz`: name, version, bundle, and the license it declares | Scanned; never edit |
| `lv2-sources.json` | Author, license, evidence and source for each bundle; the bundles that our packages replace | By hand |
| `python.json` | Python packages in the device's virtual environments | Scanned; never edit |
| `texts/` | Full license texts, from the [SPDX list](https://github.com/spdx/license-list-data) | Add one when a new license appears |
| `notices/` | Copyright notices of permissively licensed plugins, copied from their repositories | By hand |

A plugin that we package takes its license from `debpkgs/<package>/debian/copyright`. List its bundle under `packaged` and give the package a row in the core components table.

## Updating

```bash
# after lv2plugins.tar.gz changes: extract it, then
uv run --script scripts/licenses.py scan-lv2 path/to/.lv2
# after a package's Python dependencies change, from an up-to-date pedal
ssh pistomp@pistomp.local python3 - scan-python < scripts/licenses.py > licenses/python.json
# always
python3 scripts/licenses.py render
```

`render` fails if a shipped bundle has no entry, an entry has no shipped bundle, a license has no text, or a package has no row. The PR check also fails if the document is out of date.

`basis` is the evidence for the license: `header`, `license-file`, `metadata` or `none`. With `none`, set the license to `NOASSERTION`.
