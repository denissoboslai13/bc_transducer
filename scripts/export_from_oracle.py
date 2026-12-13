#!/usr/bin/env python3
"""
Export AP/GR rules and golden test cases from the Python oracle (v2.7) and frozen corpus.

Reads:
  - data+skripty/skripty/nove/nove2/klasifikacia_ap_gr.py (oracle v2.7)
  - data+skripty/skripty/nove/nove2/zarovnanie_hlasky.py
  - data+skripty/analysis_final7.xlsx (sheet 'analysis', 1731 entries)

Writes:
  - transducer/rules/rules.json
  - transducer/tests/golden.json

Uses only Python standard library (no pandas/openpyxl required).
"""

import copy
import json
import pathlib
import sys
import types
import xml.etree.ElementTree as ET
import zipfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
ORACLE_DIR = ROOT / "data+skripty" / "skripty" / "nove" / "nove2"
ANALYSIS_XLSX = ROOT / "data+skripty" / "analysis_final7.xlsx"
RULES_OUT = ROOT / "transducer" / "rules" / "rules.json"
GOLDEN_OUT = ROOT / "transducer" / "tests" / "golden.json"


def stub_optional_deps() -> None:
    """Stub pandas/openpyxl so we can import the oracle logic with stdlib Python only."""
    sys.modules["pandas"] = types.ModuleType("pandas")
    ox = types.ModuleType("openpyxl")
    ox.Workbook = ox.load_workbook = None
    sys.modules["openpyxl"] = ox
    oxs = types.ModuleType("openpyxl.styles")
    oxs.Font = oxs.PatternFill = None
    sys.modules["openpyxl.styles"] = oxs
    oxu = types.ModuleType("openpyxl.utils")
    oxu.get_column_letter = None
    sys.modules["openpyxl.utils"] = oxu


def read_xlsx_sheet(path: pathlib.Path, sheet_name: str) -> list[dict[str, str]]:
    """Read an xlsx worksheet into a list of dicts keyed by header name."""
    ns = {
        "a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    }
    with zipfile.ZipFile(path) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rid_to_target = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        target = None
        for s in wb.findall(".//a:sheet", ns):
            if s.attrib["name"] == sheet_name:
                t = rid_to_target[
                    s.attrib[
                        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
                    ]
                ].lstrip("/")
                target = t if t.startswith("xl/") else "xl/" + t
                break
        if target is None:
            raise ValueError(f"Sheet {sheet_name!r} not found in {path}")

        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            sst = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sst.findall("a:si", ns):
                shared_strings.append(
                    "".join(t.text or "" for t in si.findall(".//a:t", ns))
                )

        ws = ET.fromstring(z.read(target))
        raw_rows: list[dict[str, str]] = []
        for row in ws.findall(".//a:sheetData/a:row", ns):
            vals: dict[str, str] = {}
            for c in row.findall("a:c", ns):
                ref = c.attrib["r"]
                col = "".join(ch for ch in ref if ch.isalpha())
                t = c.attrib.get("t")
                v = c.find("a:v", ns)
                if t == "s" and v is not None:
                    val = shared_strings[int(v.text)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.findall(".//a:t", ns))
                elif v is not None:
                    val = v.text or ""
                else:
                    val = ""
                vals[col] = val
            raw_rows.append(vals)

    header = raw_rows[0]
    col_map = {name: col for col, name in header.items()}
    return [
        {name: r.get(col, "") for name, col in col_map.items()}
        for r in raw_rows[1:]
    ]


def serialize_table(table: dict[str, list[set[str]]]) -> dict[str, list[list[str]]]:
    """Convert phoneme -> list[set[str]] into deterministic sorted lists for JSON."""
    return {
        k: [sorted(s) for s in seq]
        for k, seq in sorted(table.items())
    }


def apply_config(
    k,
    base_ap: dict,
    base_gr_letters: dict,
    *,
    r_mode: str,
    schwa_mode: str,
    dlzka_mode: str,
    ng_mode: str,
    c_mode: str,
    o_variant: str,
) -> None:
    """Configure the oracle module globals cleanly from pristine base tables."""
    k.AP_ZAKLAD.clear()
    k.AP_ZAKLAD.update(copy.deepcopy(base_ap))
    if schwa_mode == "mad":
        k.AP_ZAKLAD.update(copy.deepcopy(k.SCHWA_MAD))
    if ng_mode == "gr":
        k.AP_ZAKLAD.update(copy.deepcopy(k.NG_GR))
    if dlzka_mode in ("volna", "pismo"):
        k.AP_ZAKLAD.update(copy.deepcopy(k.DLZKA_VOLNA))

    k.GR_LETTERS.clear()
    k.GR_LETTERS.update(copy.deepcopy(base_gr_letters))
    if c_mode == "ts":
        k.GR_LETTERS["c"] = [{"ts"}]

    k.R_MODE = r_mode
    k.SCHWA_MODE = schwa_mode
    k.DLZKA_MODE = dlzka_mode
    k.use_variant(o_variant)


def main() -> None:
    stub_optional_deps()
    sys.path.insert(0, str(ORACLE_DIR))
    import klasifikacia_ap_gr as k
    import zarovnanie_hlasky as z

    # Snapshot pristine base tables before any config mutation
    base_ap = copy.deepcopy(k.AP_ZAKLAD)
    base_gr_letters = copy.deepcopy(k.GR_LETTERS)

    # 1. Export rules.json
    rules = {
        "source": "data+skripty/skripty/nove/nove2/klasifikacia_ap_gr.py (v2.7)",
        "tokenizer": {
            "en_multi": sorted(z.EN_MULTI, key=len, reverse=True),
            "hu_multi": sorted(z.HU_MULTI, key=len, reverse=True),
            "vowel_chars": sorted(z.VOWEL_CHARS),
            "stress": dict(z.STRESS),
            "mods": z.MODS,
        },
        "ap_base": serialize_table(base_ap),
        "ap_overrides": {
            "schwa_mad": serialize_table(k.SCHWA_MAD),
            "ng_gr": serialize_table(k.NG_GR),
            "dlzka_volna": serialize_table(k.DLZKA_VOLNA),
            "variants": {
                name: serialize_table(tbl)
                for name, tbl in sorted(k.VARIANTY.items())
            },
        },
        "strict_len": {
            ph: sorted(vals) for ph, vals in sorted(k.STRICT_LEN.items())
        },
        "gr_multi": [
            {"grapheme": g, "outputs": [sorted(s) for s in seq]}
            for g, seq in k.GR_MULTI
        ],
        "gr_letters": serialize_table(base_gr_letters),
        "consonant_letters": sorted(k.CONSONANT_LETTERS),
        "gr_vowels": sorted(k.GR_VOWELS),
        "vowels_hu": sorted(k.VOWELS_HU),
        "voice_pairs": [[a, b] for a, b in k._PAIRS],
        "obstruents": sorted(k.OBSTRUENTS),
    }

    RULES_OUT.parent.mkdir(parents=True, exist_ok=True)
    RULES_OUT.write_text(
        json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {RULES_OUT.relative_to(ROOT)}")

    # 2. Export golden.json from analysis_final7.xlsx
    an_rows = read_xlsx_sheet(ANALYSIS_XLSX, "analysis")
    assert len(an_rows) == 1731, f"Expected 1731 rows, got {len(an_rows)}"

    final_cfg = dict(
        r_mode="britske",
        schwa_mode="rhoticka",
        dlzka_mode="pismo",
        ng_mode="gr",
        c_mode="bican",
        o_variant="sirsia",
    )
    variant_cfgs = {
        "uzsia": {**final_cfg, "o_variant": "uzsia"},
        "r_ap": {**final_cfg, "r_mode": "ap"},
        "r_gr": {**final_cfg, "r_mode": "gr"},
        "ng_bican": {**final_cfg, "ng_mode": "bican"},
        "schwa_bican": {**final_cfg, "schwa_mode": "bican"},
        "dlzka_prisna": {**final_cfg, "dlzka_mode": "prisna"},
        "c_ts": {**final_cfg, "c_mode": "ts"},
    }

    # Pre-extract inputs
    items = []
    for r in an_rows:
        sp = r["ang_kmen"].strip() or r["ang_slovo"].strip()
        en = k.strip_linking_r(r["ipa_ref"].strip())
        hu = r["ipa_mad"].strip()
        items.append((r, sp, en, hu))

    # Run FINAL configuration and verify 100% parity with analysis_final7.xlsx
    apply_config(k, base_ap, base_gr_letters, **final_cfg)
    golden_entries = []
    for r, sp, en, hu in items:
        res = k.classify(sp, en, hu)
        mapped = "AP=GR" if res["slovo"] == "ine" else res["slovo"]
        assert mapped == r["skript"], (
            f"Mismatch for {r['slovo']}: oracle={mapped} vs xlsx={r['skript']}"
        )
        rozh = " ".join(
            t for t in res["znacky"].split() if t.endswith((":AP", ":GR", ":ina"))
        )
        assert rozh == r["rozhodujuce"].strip(), (
            f"Segment mismatch for {r['slovo']}: {rozh!r} vs {r['rozhodujuce']!r}"
        )
        golden_entries.append(
            {
                "mad_slovo": r["slovo"],
                "spelling": sp,
                "en_ipa": en,
                "hu_ipa": hu,
                "expected": {
                    "slovo": res["slovo"],
                    "skript": mapped,
                    "znacky": res["znacky"],
                    "r_ako_ap": res["r_ako_ap"],
                    "neuplne": res["neuplne"] == "ano",
                    "ma_ina": res["ma_ina"] == "ano",
                },
                "variants": {},
            }
        )

    # Run each variant configuration
    for vname, vcfg in variant_cfgs.items():
        apply_config(k, base_ap, base_gr_letters, **vcfg)
        for entry, (_, sp, en, hu) in zip(golden_entries, items):
            res = k.classify(sp, en, hu)
            entry["variants"][vname] = res["slovo"]

    golden = {
        "source": "data+skripty/analysis_final7.xlsx (sheet 'analysis')",
        "count": len(golden_entries),
        "final_config": final_cfg,
        "variant_configs": variant_cfgs,
        "entries": golden_entries,
    }

    GOLDEN_OUT.parent.mkdir(parents=True, exist_ok=True)
    GOLDEN_OUT.write_text(
        json.dumps(golden, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {GOLDEN_OUT.relative_to(ROOT)} ({len(golden_entries)} entries, 100% verified)")


if __name__ == "__main__":
    main()
