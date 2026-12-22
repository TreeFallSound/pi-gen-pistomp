#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["rdflib"]
# ///
"""Generate the plugin and Python sections of THIRD_PARTY_LICENSES.md.

  licenses.py render [--check]    write the sections, or fail if they are stale
  licenses.py scan-lv2 DIR        rebuild licenses/lv2-plugins.json from an
                                  extracted lv2plugins.tar.gz (needs rdflib)
  licenses.py scan-python [DIR]   print licenses/python.json for a pedal's venvs

licenses/README.md says which file to edit for what.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path(".")
UNKNOWN = "NOASSERTION"
BASES = {
    "header": "source headers",
    "license-file": "license file",
    "metadata": "plugin metadata only",
    "none": "no statement found",
}
# Packages whose contents are this project's own work.
OWN_PACKAGES = {
    "lcd-splash", "pi-stomp", "pistomp-audio", "pistomp-bluetooth", "pistomp-memory",
    "pistomp-recovery", "pistomp-usb-automount", "pistomp-wifi",
}


def load(root, name):
    return json.loads((root / "licenses" / name).read_text())


def license_ids(expression):
    return [i for i in re.split(r"\s+(?:AND|OR)\s+", expression) if i != UNKNOWN]


def text_name(license_id):
    return re.sub(r"-(only|or-later)$", "", license_id) + ".txt"


def problems(root):
    """Every way the hand-edited data can disagree with the scan or the repo."""
    out = []
    plugins = load(root, "lv2-plugins.json")
    data = load(root, "lv2-sources.json")
    shipped = {p["bundle"] for p in plugins}
    claimed = defaultdict(int)
    for bundle in data["packaged"]:
        claimed[bundle] += 1
    for source in data["sources"]:
        where = source["source"] or source["bundles"][0]
        if source["basis"] not in BASES:
            out.append(f"{where}: unknown basis {source['basis']!r}")
        if (source["license"] == UNKNOWN) != (source["basis"] == "none"):
            out.append(f"{where}: {UNKNOWN} and basis 'none' go together")
        for bundle in source["bundles"]:
            claimed[bundle] += 1
        expressions = [source["license"]] + [c["license"] for c in source.get("content", [])]
        for license_id in {i for e in expressions for i in license_ids(e)}:
            if not (root / "licenses/texts" / text_name(license_id)).is_file():
                out.append(f"{where}: no licenses/texts/{text_name(license_id)}")
        notice = source.get("notice")
        if notice and not (root / "licenses/notices" / notice).is_file():
            out.append(f"{where}: no licenses/notices/{notice}")
    out += [f"{b}: shipped but not in lv2-sources.json" for b in sorted(shipped - set(claimed))]
    out += [f"{b}: in lv2-sources.json but not shipped" for b in sorted(set(claimed) - shipped)]
    out += [f"{b}: listed {n} times" for b, n in sorted(claimed.items()) if n > 1]

    packages = {d.name for d in (root / "debpkgs").iterdir() if d.is_dir()}
    out += [f"{b}: package {p} does not exist" for b, p in data["packaged"].items() if p not in packages]
    document = (root / "THIRD_PARTY_LICENSES.md").read_text()
    core = document.split("## Python Dependencies")[0]
    out += [
        f"{p}: no row in the core components table"
        for p in sorted(packages - OWN_PACKAGES)
        if not re.search(rf"^\|.*(?<![\w-]){re.escape(p)}(?![\w-])", core, re.M)
    ]
    return out


def escape(text):
    return re.sub(r"([|*_<\[\]])", r"\\\1", text)


def render_lv2(root):
    plugins = load(root, "lv2-plugins.json")
    data = load(root, "lv2-sources.json")
    by_bundle = defaultdict(list)
    for plugin in plugins:
        by_bundle[plugin["bundle"]].append(plugin)

    listed = [p for p in plugins if p["bundle"] not in data["packaged"]]
    unknown = [s for s in data["sources"] if s["license"] == UNKNOWN]
    lines = [
        f"{len(listed)} plugins in {len({p['bundle'] for p in listed})} bundles.",
        "",
        "**Replaced by our packages.** The tarball also contains these bundles, which the image skips. "
        "Their packages are in the core components table: "
        + ", ".join(f"`{b}` (`{p}`)" for b, p in sorted(data["packaged"].items())) + ".",
        "",
        "**No license found.** "
        + ", ".join(sorted({escape(p["name"]) for s in unknown for b in s["bundles"] for p in by_bundle[b]}))
        + ".",
        "",
    ]
    groups = defaultdict(list)
    for source in data["sources"]:
        groups[(source["author"], source["source"] or "")].append(source)
    for (author, url), sources in sorted(groups.items(), key=lambda g: (g[0][0].lower(), g[0][1].lower())):
        name = re.sub(r"^https?://(github\.com/)?", "", url) or "source unknown"
        lines += [f"### {escape(author)}: {f'[{name}]({url})' if url else name}", ""]
        notes = []
        for source in sources:
            names = ", ".join(
                f"{escape(p['name'])} {p['version']}".strip()
                for b in source["bundles"]
                for p in sorted(by_bundle[b], key=lambda p: p["name"].lower())
            )
            lines.append(f"- **{source['license']}** ({BASES[source['basis']]}): {names}.")
            details = []
            if source.get("recipe"):
                pin = f"`{source['commit'][:12]}`" if "commit" in source else f"release {source['release']}"
                details.append(f"MOD recipe `{source['recipe']}` builds {pin}.")
            if source.get("notice"):
                details.append(f"[Notice](./licenses/notices/{source['notice']}).")
            details += [
                f"{c['what']}: {c['license']}, {c['author']}." for c in source.get("content", [])
            ]
            if source.get("note"):
                notes.append(source["note"])
            if details:
                lines.append(f"  {' '.join(details)}")
        lines += [""] + [line for note in dict.fromkeys(notes) for line in (note, "")]

    lines += [
        "### Plugin interface artwork", "",
        "The `modgui` artwork in these bundles is from MOD (MOD Devices GmbH) and has its own license.", "",
    ]
    art = defaultdict(set)
    for plugin in plugins:
        if plugin.get("artwork") and plugin["bundle"] not in data["packaged"]:
            art[plugin["artwork"]].add(plugin["bundle"])
    for label, bundles in sorted(art.items()):
        lines.append(f"- **{label}**: {', '.join(f'`{b}`' for b in sorted(bundles))}.")
    return "\n".join(lines).rstrip()


def render_python(root):
    lines = ["| Package | Version | License | Used by |", "|---|---|---|---|"]
    for package in load(root, "python.json"):
        lines.append(
            f"| {package['name']} | {', '.join(package['versions'])} "
            f"| {package['license'].replace('|', '/')} | {', '.join(package['venvs'])} |"
        )
    return "\n".join(lines)


SECTIONS = {"lv2": render_lv2, "python": render_python}


def render(root):
    document = (root / "THIRD_PARTY_LICENSES.md").read_text()
    for name, section in SECTIONS.items():
        begin, end = f"<!-- BEGIN GENERATED: {name} -->", f"<!-- END GENERATED: {name} -->"
        head, rest = document.split(begin)
        document = f"{head}{begin}\n\n{section(root)}\n\n{end}{rest.split(end)[1]}"
    return document


def scan_lv2(directory):
    import rdflib

    lv2, doap = "http://lv2plug.in/ns/lv2core#", "http://usefulinc.com/ns/doap#"
    foaf, rdfs = "http://xmlns.com/foaf/0.1/", "http://www.w3.org/2000/01/rdf-schema#"
    modgui = "http://moddevices.com/ns/modgui#"
    ref = rdflib.URIRef

    def parse(graph, path):
        text = path.read_text(errors="replace")
        try:
            graph.parse(data=text, format="turtle", publicID=path.as_uri())
        except Exception:
            # lilv accepts this undeclared prefix; rdflib does not.
            units = "@prefix units: <http://lv2plug.in/ns/extensions/units#> .\n"
            graph.parse(data=units + text, format="turtle", publicID=path.as_uri())

    out = []
    for bundle in sorted(p for p in directory.iterdir() if (p / "manifest.ttl").is_file()):
        graph = rdflib.Graph()
        parse(graph, bundle / "manifest.ttl")
        found = sorted(set(graph.subjects(rdflib.RDF.type, ref(lv2 + "Plugin"))), key=str)
        files = {
            bundle / str(o).rsplit("/", 1)[-1]
            for p in found for o in graph.objects(p, ref(rdfs + "seeAlso"))
        }
        for path in sorted(files):
            if path.is_file():
                try:
                    parse(graph, path)
                except Exception as error:
                    print(f"{path}: {error}"[:200], file=sys.stderr)
        artwork = None
        for path in bundle.rglob("*.txt"):
            text = path.read_text(errors="replace")
            if "by-nc-nd 4.0" in text:
                artwork = "CC-BY-NC-ND-4.0"
            elif "You must not copy, modify" in text and "modgui" in text:
                artwork = "All rights reserved"
        if any("BY-NC-ND 4.0" in str(o) for o in graph.objects(None, ref(modgui + "license"))):
            artwork = "CC-BY-NC-ND-4.0"
        for plugin in found:
            one = lambda subject, predicate: next(graph.objects(subject, ref(predicate)), None)
            project = one(plugin, lv2 + "project")
            person = one(plugin, doap + "maintainer") or (project and one(project, doap + "maintainer"))
            declared = one(plugin, doap + "license") or (project and one(project, doap + "license"))
            version = [one(plugin, lv2 + v) for v in ("minorVersion", "microVersion")]
            entry = {
                "bundle": bundle.name,
                "uri": str(plugin),
                "name": str(one(plugin, doap + "name") or bundle.name),
                "version": ".".join(str(v or 0) for v in version) if any(v is not None for v in version) else "",
                "declared_license": re.sub(r"^file://.*/", "", str(declared)) if declared else None,
                "maintainer": str(one(person, foaf + "name") or "") or None if person else None,
            }
            if artwork:
                entry["artwork"] = artwork
            out.append(entry)
    return sorted(out, key=lambda p: (p["bundle"].lower(), p["name"].lower(), p["uri"]))


def scan_python(directory):
    import importlib.metadata

    ours = {"pi-stomp", "pistomp-recovery"}
    # Not in the package metadata; read from its repository.
    unstated = {"adafruit-blinka-raspberry-pi5-neopixel": "GPL-2.0"}
    found = {}
    for site in sorted(directory.glob("*/lib/python*/site-packages")):
        venv = site.relative_to(directory).parts[0]
        for dist in importlib.metadata.distributions(path=[str(site)]):
            meta = {k.lower(): v for k, v in dist.metadata.items() if k.lower() != "classifier"}
            name = meta["name"]
            if name in ours:
                continue
            classifiers = [
                v.split("::")[-1].strip()
                for k, v in dist.metadata.items()
                if k.lower() == "classifier" and v.startswith("License ::") and v.count("::") > 1
            ]
            stated = (meta.get("license") or "").strip().splitlines()
            label = meta.get("license-expression") or "; ".join(classifiers) or (stated[0][:60] if stated else "")
            entry = found.setdefault(name.lower(), {"name": name, "versions": set(), "license": "", "venvs": set()})
            entry["versions"].add(dist.version)
            entry["venvs"].add(venv)
            entry["license"] = entry["license"] or label
    return [
        {**e, "versions": sorted(e["versions"]), "license": e["license"] or unstated.get(key, "Not stated"), "venvs": sorted(e["venvs"])}
        for key, e in sorted(found.items())
    ]


def main(argv):
    command = argv[0] if argv else ""
    if command == "render":
        errors = problems(ROOT)
        document = ROOT / "THIRD_PARTY_LICENSES.md"
        if not errors:
            text = render(ROOT)
            if "--check" not in argv:
                document.write_text(text)
            elif text != document.read_text():
                errors = ["THIRD_PARTY_LICENSES.md is stale: run python3 scripts/licenses.py render"]
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1 if errors else 0
    if command == "scan-lv2" and len(argv) == 2:
        plugins = scan_lv2(Path(argv[1]).resolve())
        (ROOT / "licenses/lv2-plugins.json").write_text(json.dumps(plugins, indent=1, ensure_ascii=False) + "\n")
        print(f"{len(plugins)} plugins")
        return 0
    if command == "scan-python":
        venvs = Path(argv[1] if len(argv) > 1 else "/opt/pistomp/venvs")
        print(json.dumps(scan_python(venvs), indent=1))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
