# English Loanwords in Hungarian: Phonological Adaptation (BA thesis + transducer)

## Project summary

Bachelor's thesis on the phonological adaptation of English loanwords in Hungarian, plus the tooling around it: a corpus, a classification pipeline (Python), an HTML data explorer, and a **rule-based transducer in Rust** that will later become a "Vyskúšaj slovo" tab in the explorer.

- Author: Denis (Slovak student, native Hungarian speaker, works in IT). Supervisor: Aleš Bičan.
- Framework: adaptation principles from Bičan et al. 2020, *Fonologie českých anglicismů* (AP = phonological approximation, GR = graphic/spelling pronunciation).
- Corpus: Bakos 2002, *Idegen szavak és kifejezések szótára* (IKSz). Second dataset for later: Új szavak IV (ÚSz IV, 111 entries, for H4).
- Thesis text is written in a **separate chat/project**. This repo and file are for data, code, and the transducer.

**Status (2026-12-01):** Corpus closed as `slovnik_IKSz_final_v4.xlsx` (1731 entries in analysis). Principles recomputed (`analysis_final7.xlsx`), vowel table v6, consonant table v4, decision record `rozhodnutia_final.xlsx` (27 decisions, all accepted 2026-11-30). Waiting for the supervisor's reply on the methodological items (group C) before files are called final. Explorer exists but is built on older data and must be regenerated. Transducer: not started.

## Repository layout (proposed)

```text
anglicizmy/
├── CLAUDE.md
├── data/                      ← corpus and result workbooks (xlsx), versioned by filename
├── pipeline/                  ← Python: classification, alignment, tables, explorer data
├── explorer/                  ← standalone HTML explorer (data embedded)
└── transducer/                ← Rust crate (see "Transducer")
    ├── Cargo.toml
    ├── rules/                 ← AP/GR tables as data (JSON or TOML), generated from the Python source
    ├── src/
    └── tests/                 ← golden tests from the Python pipeline
```

Existing Python files (currently loose in the outputs folder and `pipeline/`):

| File | Purpose |
| ---- | ------- |
| `klasifikacia_ap_gr.py` (v2.7) | Reference classifier: AP table, GR rules, `classify()` |
| `zarovnanie_hlasky.py` | Segmentation and vowel alignment (`segments`, `process`) |
| `pipeline/var.py` | Classifier configurations and the H1 robustness variants |
| `pipeline/build_an7.py` | Builds `analysis_final7.xlsx` |
| `pipeline/build_sam6.py` | Builds `samohlasky_v6.xlsx` |
| `pipeline/cons2.py`, `build_cons4.py` | Consonant alignment and `spoluhlasky_v4.xlsx` |
| `oed_na_cambridge.py` | OED (Upton) → Cambridge notation converter, documented rule table |
| `mw_na_ipa.py` | Merriam-Webster respelling → IPA |
| `hungarian_to_ipa.py` | Hungarian spelling → IPA (check its docstring before relying on it) |

Do not reorganise these without being asked. The numbers in the thesis depend on them.

## Working with me

- I'm comfortable with Python, React, TypeScript, and Node/Express. I'm aiming toward backend and systems work. **Rust level:** completed *The Rust Programming Language* book and all Rustlings exercises; building this crate to learn idiomatic Rust in practice.
- **Learning-first rule:** When I get stuck on Rust code or miss something, do **not** give me the finished solution straight away. Guide me with hints, explain the concept, or point me to the relevant docs (The Rust Book, `std` docs, crate docs) so I solve it myself.
- Record all technical decisions (with who decided and why) in `transducer/DECISIONS.md`.
- Explain the why behind important technical decisions, not only what changed. For Rust, explain ownership, error-handling, and crate choices when they matter to the design.
- Prefer simple, understandable solutions over heavy infrastructure.
- Do not invent linguistic rules, data, or sources. Mark uncertainty clearly.
- I would like to write most of the code myself and choose the technologies myself. Help with environment setup is welcome. Do not overwrite, clean up, or write logic unless I ask.
- Conversation is in Slovak. Code, comments, and this file are in English. Column names in the data are Slovak and stay that way.
- Files meant for the supervisor address him directly ("Vaša kniha", "uvádzate"), never "Bičan" in the third person.
- When highlighting rows in a workbook, highlight whole entries (all rows of the entry), not single cells.
- Keep summary sheets simple, like `analysis_final5/6/7`.

## Core principles

1. **The classifier is the specification.** `klasifikacia_ap_gr.py` reproduced the manual-plus-script results (1504/1504 on `analysis_final6`). Any new implementation must reproduce it exactly on the whole corpus before it is trusted.
2. **Rules are data.** The AP table, GR letter rules, and variants are tables, not code paths. Keep them separate from logic.
3. **Every decision is recorded with its reason.** `rozhodnutia_final.xlsx`, the `sporne` sheet, and the `zmeny_*` sheets in the corpus. Do not change a rule or a corpus cell silently.
4. **Keep history.** Corpus versions are new files (`v2`, `v3`, `v4`), each with a changes sheet. Never overwrite an earlier version.
5. **Separate IPA-in-corpus fixes from alignment fixes.** They are different kinds of change and are reported separately.
6. **Primary principle comes from the result, not the intent** of the writer (e.g. Bakos imitating English with a sound outside AP and GR).
7. **Check before trusting a source.** British reference first; US or another dictionary variant only as a fallback when UK leaves a sound unexplained.
8. **Thesis numbers must be reproducible** from the workbooks plus the scripts.

## Corpus

File: `slovnik_IKSz_final_v4.xlsx`, sheet `full` (plus `zmeny_30-11`). Latest column added: `pseudo` (at the end, so existing formulas are not broken).

An entry is analysed when all of these hold: `duplikát` is not x, `ang_stav` contains OK, `kluc` contains "ang", `vysl_chck` is not x, `special?` is not x, and `mad_slovo` is non-empty. Result: 1731 rows (1730 distinct words; `top` appears twice).

Key columns: `mad_slovo`, `mad_vyslovnost` (Bakos pronunciation), `ang_slovo`, `typ_vyp`, `mad_kmen`, `ang_kmen`, `ipa_uk`, `ipa_us`, `ipa_mw`, `ipa_mad`, `rodina`, `kluc`, `pseudo`.

### IPA conventions

- English IPA is normalised to **Cambridge** notation. OED forms are converted with `oed_na_cambridge.py` (Upton → Gimson notation, Wells 1982 lexical sets): ʌɪ→aɪ, ɛː→eə, ɛ→e, əː→ɜː, a→æ, ᵻ→ɪ (but see the ᵻ rule below), ᵿ→ʊ. Final r is added when spelled with r. n(t)s → ns. The script has `--test`, `--prevod`, and `--validacia`.
- `ʳ` is the British final (linking) r. The classifier strips it with `strip_linking_r()` before comparison.
- `ipa_mad` is the transcription of the **stem** (`mad_kmen`) when there is one. A syllabic sonorant is written with a combining mark (n̩, l̩, r̩).
- **OED ᵻ = two variants** ([ɪ] or [ə]), the same as a fallback reference (decision 14). Consequence: kineszkóp, peneplén, teletype are AP.

### Stem conventions

- Cut: -ia, -ácia/-áció, -ció/-zió, -izmus, -ista, -ikus, -ív, -ális, -ancia/-encia.
- Do not cut: -átor, -ózis, -ál, -ízis/-ézis.
- Always cut Hungarian suffixes. `typ_vyp` is `mad_pripona` in that case.
- Hybrid: the domestic element is cut. `ang_slovo` and `ipa_uk` cover only the English part (e.g. cipzár = cip + zár, `ang_kmen` zip).
- Singular/plural: the English form must match the Hungarian word (keksz ← cakes; badland, doldrum stay singular).
- Excluded as calques from domestic words: totál plán, operatív memória.

### Pronunciation source (`vyslovnost_zdroj`)

`Bakos [e:]`, `Bakos – čiastočne` (Bakos gives only part of the pronunciation, detected by "..." or "…" in `kluc`), `pravopis – maďarský zápis`, `pravopis – anglický zápis`, `zatvorka`. This matters a lot for H1 (see below).

### Pseudo-anglicisms (`pseudo`)

Typology after Furiassi (2010: 38–39): autonomous compounds, autonomous derivatives, compound ellipses, clippings, semantic shifts, eponyms, toponyms, generic trademarks. The column currently uses my own labels (eliptický, samostatne utvorený, skrátenie, sémantický posun, eponymum). **Needs correction:** happy end and thaiboksz are clippings, matchbox is a generic trademark, cowper is more likely an ellipsis, and airedale/cocker may not be pseudo-anglicisms at all (verify in OED). Pseudo-anglicisms stay in the analysis. H1 is also reported without them.

## Classification rules (AP / GR)

Per segment the classifier labels the Hungarian sound `AP`, `GR`, `neutralna` (both), `ina` (neither). An entry is: `AP`, `GR`, `AP+GR` (both occur), `AP=GR` (all neutral). Primary "ine" is mapped to AP=GR (the book has no such primary category). The Hungarian side is aligned to the English prediction. GR spelling comes from `ang_kmen` if present, else `ang_slovo`.

Settings of the final configuration (`pipeline/var.py`, `FINAL`):

| Switch | Final value | Meaning |
| ------ | ----------- | ------- |
| `R_MODE` | `britske` | Final r neutral; r before a consonant is GR |
| `SCHWA_MODE` | `rhoticka` | Vowel by spelling before orthographic r (-er, -or) is GR |
| `DLZKA_MODE` | `pismo` | Length by spelling is GR, otherwise AP (`DLZKA_VOLNA`: same quality, different length is AP) |
| `NG_GR` | on | Inserted [ɡ]/[k] in -ing is GR; [ŋ] → [n] or [ŋ] |
| ɒ variant | `sirsia` | /ɒ/ → {ɒ, o} |
| c | Bičan | GR reads c as {ts, k} |

Manual rules (sheet `sporne` in `analysis_final7.xlsx` has the reasoning):

- Final /z/ → [s] = AP (voiceless [z̥]).
- /nj, dj, tj/ → [ɲ, ɟ, c] = AP.
- [ŋ] before k, ɡ (nk, ng): neutral. Hungarian [ŋ] is an allophone of /n/ there (Siptár–Törkenczy 2000, pp. 91–92, 207). Variant "nk as GR" is reported in the H1 table.
- Latin suffixes → secondary principle "analógia s latinizmami" (formal).
- Third-language transit noted by Bakos without a trace in the sound → secondary "možno" (hypothetical, counted separately).
- 16 entries differ from the script. Each has a reason in `rozdiel_od_skriptu`.

### Current results (1731 entries)

AP 746, GR 393, AP=GR 160, AP+GR 432. H1 = AP/(AP+GR) = **0.655** (one-sided binomial, p ≈ 4·10⁻²⁶). Variants: nk as GR 0.647, without pseudo 0.656.

**H1 depends on the pronunciation source:** Bakos [e:] 570 vs 50 (0.919); pravopis – maďarský zápis 0.398; pravopis – anglický zápis 0.131. Report this openly, never hide it in a table.

## Workbook files

| File | Content |
| ---- | ------- |
| `slovnik_IKSz_final_v4.xlsx` | Corpus (sheet `full`, `zmeny_30-11`) |
| `analysis_final7.xlsx` | `statistika`, `analysis`, `komentare`, `sporne`, `zmeny_skriptu` |
| `samohlasky_v6.xlsx` | One row per English vowel; Hungarian vowel, `mad_navyse`, `vysvetli_US`, summaries |
| `spoluhlasky_v4.xlsx` | One row per Hungarian consonant / dropped English consonant; `javy`, `r`, `ng`, `zdvojenie` |
| `rozhodnutia_final.xlsx` | 27 decisions with reasons and where each is applied |
| `nove_hesla_principy.xlsx` | Determination of the 229 entries added late |
| `validacia_oed_cambridge.xlsx` | 57 words for checking the OED → Cambridge conversion |

Vowel table conventions: an extra Hungarian vowel next to an aligned one goes into the same cell (ɒɛ, iø, uːø); a non-adjacent extra vowel goes to `mad_navyse`; /ə/ → ∅ when the sonorant becomes the next syllable's onset; triphthongs stay as two vowels; diphthongs are not split. `vysvetli_US = áno` marks a Hungarian vowel that the US vowel explains but the UK one does not.

Consonant table conventions: semi-global alignment for stem entries; ts/dz/tʃ/dʒ pre-split when English has t/d + sibilant; n/t/d + j fuse to ɲ/c/ɟ; identical adjacent English consonants within a word merge (marked `zdvojená`); /j/ → vowel [i]; final r has four categories (`koncové r: britské spájacie r aj písmo`, `r pred spoluhláskou…`, `koncové r sa nevyslovuje…`, `r podľa písma…`).

## Transducer (Rust)

### Goal

A small, well-tested Rust implementation of the AP/GR rules, in two stages:

1. **Checker.** Port of `classify()`: given spelling, English IPA, and Hungarian IPA, return the per-segment labels and the entry label. This is the correctness anchor.
2. **Generator.** Given spelling and English IPA, produce the Hungarian forms predicted by AP and by GR (and where they agree). Later wired into the explorer as the "Vyskúšaj slovo" tab, probably compiled to WASM (**not decided, my choice**).

The transducer shows what the rules predict. It does not claim what speakers say. Output must make the rule behind each segment visible (which AP or GR rule fired), because the point is explanation.

### Source of truth and golden tests

- The Python classifier is the oracle. Port its logic, do not reinterpret it.
- Export from the pipeline a `golden.json` with, per corpus entry: spelling used (`ang_kmen` or `ang_slovo`), English IPA after `strip_linking_r`, Hungarian IPA, expected segment marks, and the script label (`skript`, before manual overrides). **This export does not exist yet and must be created first.**
- Acceptance test: all 1731 entries match the oracle, for the final configuration and for each variant in `var.py`.
- Add small hand-written unit tests for each rule family (diphthongs, schwa, r, ŋ, length, affricates, optional segments).

### Rules to carry over (from `klasifikacia_ap_gr.py`)

- `AP_TABLE`: English phoneme → **list of sets** of acceptable Hungarian sounds, one set per Hungarian segment. A set may contain the empty string (optional segment). Example: eɪ → [{eː, ɛ}, {j, ∅}]; ŋ → [{n, ŋ}, {ɡ, k, ∅}] in Bičan's setting, [{n, ŋ}] with NG_GR.
- `GR_MULTI` (digraphs, longest match first) and `GR_LETTERS` (single letters). Hungarian digraphs ly, ny, gy, ty are deliberately not applied to English spelling.
- Switches and variants listed above must be runtime options, not compile-time constants.
- `norm()`: g → ɡ, ɹ → r, strip syllabic marks; gemination is ignored in comparison.
- Alignment is done by `align(real, pred)` in the Python file. Port it faithfully and check the tie-breaking.
- Multi-character tokens matter: `ɒu` and `aːu` are single Hungarian tokens, affricates tʃ/dʒ are single English tokens (`PAT_EN`, `PAT_HU` in `zarovnanie_hlasky.py`).

### Rust-specific cautions

- **IPA is not one `char` per sound.** Length marks (ː), the syllabic mark (U+0329), tie bars, and the superscript ʳ are separate code points. Tokenise by pattern, never by `chars()` or by byte index. Decide normalisation (NFC vs NFD) once and test it against the corpus.
- Keep rule tables in data files loaded at start-up or embedded with `include_str!`, so they can be regenerated from Python without touching Rust code.
- Prefer a plain `Result` with a typed error for bad input (unknown symbol) over panics. Unknown symbols in real corpus data are the common failure.
- Keep the core as a library crate with no I/O. CLI and WASM wrappers sit on top.
- Technology choices (parsing crates, serde, WASM toolchain, CLI crate) are mine. Propose options with trade-offs and wait.

### Out of scope for the transducer (for now)

Stress, stem extraction, suffix handling, secondary principles, and anything that needs the corpus metadata. Those stay in the Python pipeline.

## Roadmap

### Phase 0: data closure

- [x] Corpus v4, principles final7, vowels v6, consonants v4, decisions recorded.
- [ ] Supervisor's reply on group C (H1 by source, "Bakos – čiastočne", nk neutral, `pseudo` column).
- [ ] Fix the `pseudo` column (see above) and re-check the data by hand for lost entries.

### Phase 1: golden data

- [x] Export `golden.json` and the rule tables as data files from the Python source (`scripts/export_from_oracle.py` → `rules/rules.json`, `tests/golden.json`, verified 1731/1731).
- [x] Decide the repository layout (two repos: private thesis data + public Rust transducer; `tests/golden.json` gitignored — see `DECISIONS.md` D10).

### Phase 2: Rust checker

- [x] Crate setup (`Cargo.toml` with `serde`, `serde_json`, `regex`, `unicode-normalization`, edition 2024; `DECISIONS.md` recorded).
- [x] `src/error.rs` (`TransducerError` enum, `Display`, `Error::source`, `From` impls, 2 passing unit tests).
- [ ] `src/rules.rs` (load `rules/rules.json` via `serde`, runtime `Config`). *(next up)*
- [ ] `src/tokenize.rs` (`clean`, `segments`, `norm`, `strip_linking_r`).
- [ ] `src/align.rs` (`align(real, pred)` with exact tie-breaking).
- [ ] `src/classify.rs` (`ap_predict`, `gr_predict`, `classify`).
- [ ] 1731/1731 on the final configuration. Then each variant.

### Phase 3: generator and CLI

- [ ] Generate candidate AP and GR forms with rule traces.
- [ ] Compare generated forms against the Bakos forms in the corpus (a new result for the thesis, possibly).

### Phase 4: explorer integration

- [ ] Regenerate the explorer on final data.
- [ ] "Vyskúšaj slovo" tab (WASM or an API, to be decided).

### Phase 5: ÚSz IV

- [ ] Build and classify the 111 entries for H4 with the same pipeline.

## Open questions

- Which of H2–H4 exactly? Numbering is referenced in code comments (H2: /aɪ/ → [aː]; H3: /ʌ/ has no unambiguous counterpart; H4: syllabic sonorants/schwa). The synopsis is the authority. Check before quoting.
- Slabičné spoluhlásky: how to treat cancel, bekn (Bičan 2020, *Syllabic nasals in Czech*, may help).
- Whether the supervisor accepts a separate "Bakos – čiastočne" category and reporting H1 by source.
- Furiassi (2010) original is needed to confirm the typology wording.
- Transducer scope: checker only, or checker plus generator in the thesis?
- Rust → WASM, or a small API, for the explorer tab.
- Missing or unverified literature items are marked [over] in `claude/literatura.md` in the Project.

## Key references

Bičan et al. 2020 (framework; AP table s. 39–42; GR s. 47; secondary principles s. 34, 51), Siptár & Törkenczy 2000, Kertész, Magyar 2017, Vishogradska 2017, Selecká 2021 (Slovak counterpart), Wells 1982, Cruttenden, Upton et al. 2001. Full list: `claude/literatura.md` in the Project.
