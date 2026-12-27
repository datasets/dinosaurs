#!/usr/bin/env python3
"""Dinosaur species, birds left out, from the Paleobiology Database (standard library only).

python3 scripts/build.py            fetch two lists into archive/, build data/
python3 scripts/build.py --offline  rebuild from archive/
"""
import csv, collections, gzip, io, re, sys, time, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; ARC = ROOT / "archive"
API = "https://paleobiodb.org/data1.2/"
SRC = {"taxa": API + "taxa/list.csv?base_name=Dinosauria&taxon_status=accepted&show=attr,app,parent,ref&vocab=pbdb&datainfo",
       "occurrences": API + "occs/list.csv?base_name=Dinosauria%5EAves&idreso=species&show=loc&vocab=pbdb&datainfo"}

def fetch(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "DataHub (+https://datahub.io)"}), timeout=180) as r: return r.read()
        except OSError:
            if i == 3: raise
            time.sleep(30)

if "--offline" not in sys.argv:
    got = {}
    for i, (k, u) in enumerate(SRC.items()):
        if i: time.sleep(30)          # robots.txt asks for 30 seconds between requests
        got[k] = fetch(u); assert b"Creative Commons CC0" in got[k][:1500], (k, "licence line missing")
    for k, b in got.items(): (ARC / f"{k}.csv.gz").write_bytes(gzip.compress(b, 9, mtime=0))

def rows(k):
    t = gzip.decompress((ARC / f"{k}.csv.gz").read_bytes()).decode("utf-8"); return list(csv.DictReader(io.StringIO(t[re.search(r'^"Records:"\r?\n', t, re.M).end():])))
taxa = rows("taxa"); by = {r["orig_no"]: r for r in taxa}
def line(r):
    out, seen = [], set()
    while r and r["orig_no"] not in seen: seen.add(r["orig_no"]); out.append(r["taxon_name"]); r = by.get(r["parent_no"])
    return out
BIRDS = {"Avialae", "Aves", "Galliformes", "Ornithurae", "Euornithes", "Enantiornithes"}
GROUPS = [("Horned dinosaurs", {"Ceratopsia"}), ("Dome-headed dinosaurs", {"Pachycephalosauria"}), ("Plated dinosaurs", {"Stegosauria"}), ("Armoured dinosaurs", {"Ankylosauria"}),
          ("Duck-billed dinosaurs and relatives", {"Ornithopoda"}), ("Long-necked dinosaurs and relatives", {"Sauropodomorpha"}), ("Theropods", {"Theropoda"}), ("Other bird-hipped dinosaurs", {"Ornithischia"}), ("Other or uncertain", {"Dinosauria"})]
TRACE = re.compile(r"(olithus|olithes|ichnus|ichnites|ichnium|podus|ovum)$")
ODD = {"Saurexallopus", "Ornithomimipus", "Fuscinapedis", "Neotripodiscus", "Trisauropodiscus"}   # footprints the database does not mark as such
KEEP = {"Shri rapax": set(), "Minmi paravertebrata": {"Dinosauria", "Ornithischia", "Ankylosauria"}}   # bones wrongly marked as a trace fossil; genus missing from the accepted list
PERIODS = [("Triassic", 251.9, 201.4), ("Jurassic", 201.4, 143.1), ("Cretaceous", 143.1, 66.0)]
def period(old, young):
    if not old: return ""
    a, b = float(old), float(young); s = {p: max(0, min(a, x) - max(b, y)) for p, x, y in PERIODS}
    return " to ".join(p for p, x, y in PERIODS if s[p] > 0.05 * (a - b) and s[p] > 0) or "Cretaceous"

NAMES = dict(csv.reader(open(ROOT / "scripts" / "countries.csv", encoding="utf-8")))
where = collections.defaultdict(collections.Counter)
for o in rows("occurrences"):
    if o["accepted_rank"] == "species" and o["cc"]: where[o["accepted_name"]][o["cc"]] += 1   # a code not in countries.csv stops the build below

out, dropped = [], collections.Counter()
for r in taxa:
    if r["taxon_rank"] != "species" or "(" in r["taxon_name"]: continue   # brackets: a second entry under an old name
    ln = line(r) + sorted(KEEP.get(r["taxon_name"], ())); genus = r["taxon_name"].split()[0]
    if BIRDS & set(ln) or "Dinosauria" not in ln or r["is_extant"] == "extant":
        dropped["birds, and old names outside the tree"] += 1; continue
    if r["taxon_name"] not in KEEP and set(r["flags"]) & set("FI") or TRACE.search(genus) or genus in ODD: dropped["footprints and eggs"] += 1; continue
    m = re.match(r"^(.*?)[ ,]*(\d{4})$", r["taxon_attr"].strip(" ()"))
    who, year = (m[1], m[2]) if m else (r["taxon_attr"], "")
    out.append({"species": r["taxon_name"], "genus": genus, "named_by": who, "year_named": year, "original_name_changed": "yes" if r["taxon_attr"].startswith("(") else "no",
        "group": next(g for g, s in GROUPS if s & set(ln)), "period": period(r["firstapp_max_ma"], r["lastapp_min_ma"]),
        "oldest_million_years_ago": r["firstapp_max_ma"], "youngest_million_years_ago": r["lastapp_min_ma"], "stage": r["early_interval"] + (" to " + r["late_interval"] if r["late_interval"] else ""),
        "countries": "; ".join(sorted(NAMES[c] for c in where[r["taxon_name"]])), "fossil_records": r["n_occs"], "source_url": "https://paleobiodb.org/classic/basicTaxonInfo?taxon_no=" + r["taxon_no"]})
out.sort(key=lambda r: r["species"]); names = [r["species"] for r in out]
assert len(set(names)) == len(names) > 1200 and "Tyrannosaurus rex" in names and "Archaeopteryx lithographica" not in names, len(names)
def save(name, rs):
    with open(ROOT / "data" / name, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, list(rs[0]), lineterminator="\n"); w.writeheader(); w.writerows(rs)
save("species.csv", out)
dec = collections.Counter(int(r["year_named"]) // 10 * 10 for r in out if r["year_named"])
last = max(int(r["year_named"]) for r in out if r["year_named"])
save("named-by-decade.csv", [{"decade": d, "species_named": dec[d], "complete": "yes" if last > d + 9 else "no"} for d in range(min(dec), max(dec) + 1, 10)])
c = collections.Counter(x for r in out for x in r["countries"].split("; ") if x); only = collections.Counter(r["countries"] for r in out if r["countries"] and ";" not in r["countries"])
save("countries.csv", [{"country": k, "species": n, "species_found_only_here": only[k]} for k, n in sorted(c.items(), key=lambda t: (-t[1], t[0]))])
print(len(out), "species;", dict(dropped))
