# Transducer Technical Decisions Log

Record of architectural, tooling, and data decisions for the Rust transducer crate (`transducer/`).
Each entry records what was decided, who made the choice, why, and what trade-offs were accepted.

---

## D1. Pure library crate (`--lib`, edition 2024) with no I/O in core
- **Date:** 2026-12-13
- **Source:** `transducer/AGENTS.md` + environment setup
- **Decision:** Initialize `transducer/` as a Rust library crate (`cargo init --lib`, Rust edition 2024) that performs no file or stdin/stdout I/O. Rule data is loaded from strings (e.g. `include_str!`), and CLI / WASM wrappers will sit on top later.
- **Why:** Keeps the core portable (unit tests, integration tests, CLI, and potential WASM target all call the same API without I/O coupling).

## D2. Rules and golden test format: JSON (`serde` + `serde_json`)
- **Date:** 2026-12-13
- **Source:** Denis's choice
- **Decision:** Store exported rules (`rules/rules.json`) and golden tests (`tests/golden.json`) in JSON; deserialize in Rust with `serde = { version = "1", features = ["derive"] }` and `serde_json = "1"`.
- **Alternatives considered:** TOML (`serde` + `toml`).
- **Why:** Python's standard library writes JSON natively with zero dependencies, `golden.json` is already JSON, and JSON integrates directly with JS/WASM later.
- **Note:** `[Denis — feel free to add any personal reason if you had another one.]`

## D3. IPA tokenization: `regex` crate (1:1 with Python)
- **Date:** 2026-12-13
- **Source:** Denis's choice
- **Decision:** Use the `regex = "1"` crate to replicate `PAT_EN` and `PAT_HU` from `zarovnanie_hlasky.py`.
- **Alternatives considered:** Hand-written greedy longest-match scanner using `&str::starts_with`.
- **Why:** Consistency with the Python oracle is the top priority during the checker port.
- **Trade-off:** `regex` increases binary size if compiled to WASM later, but because tokenization is isolated behind a single module/function, the implementation can be swapped later without changing callers.

## D4. Error handling: custom `enum` with manual `Display` and `std::error::Error`
- **Date:** 2026-12-13
- **Source:** Denis's choice
- **Decision:** Define a custom error `enum` and implement `std::fmt::Display` and `std::error::Error` manually instead of using `thiserror` (or `anyhow`).
- **Alternatives considered:** `thiserror` crate.
- **Why:** Avoids an extra dependency and serves as hands-on practice with Rust traits and error-handling idioms.

## D5. Unicode normalization: NFC via `unicode-normalization` from the start
- **Date:** 2026-12-13
- **Source:** Denis's choice
- **Decision:** Include `unicode-normalization = "0.1"` immediately and normalize inputs to NFC in `clean()`, matching `unicodedata.normalize("NFC", ...)` in `zarovnanie_hlasky.py`.
- **Alternatives considered:** Deferring normalization until CLI/WASM integration.
- **Why:** Saves rework later and prevents silent mismatch bugs when users paste NFD text into the future "Vyskúšaj slovo" UI. (Audit confirmed 0 non-NFC strings in the current 1,731-entry corpus.)

## D6. Phase 1 first: export rules and golden data before writing Rust logic
- **Date:** 2026-12-13
- **Source:** Denis's choice
- **Decision:** Set up the entire environment, rule export (`rules/rules.json`), and golden test suite (`tests/golden.json`) upfront via `scripts/export_from_oracle.py`, so all subsequent work focuses purely on writing and testing Rust code.
- **Verification:** The export script asserts 1,731 / 1,731 exact matches against `data+skripty/analysis_final7.xlsx` on both entry labels (`skript`, with `ine -> AP=GR`) and per-segment labels (`rozhodujuce`).

## D7. Preserving oracle `GR_MULTI` verbatim (`wh`, `qu` commented out in v2.7)
- **Date:** 2026-12-13
- **Source:** Verified against oracle (`data+skripty/skripty/nove/nove2/klasifikacia_ap_gr.py`, line 136)
- **Decision:** Export the live `GR_MULTI` list directly from Python, where `("wh", ...)` and `("qu", ...)` sit after `#` and are therefore inactive (so `w+h` and `q+u` fall through to `GR_LETTERS`).
- **Why:** Core principle 1 ("The classifier is the specification") and 3 ("Do not change a rule silently").
- **Open question for Denis:** `[TODO: Decide later whether to keep this forever as part of the v2.7 spec, or revisit in a future version.]`

## D8. `golden.json` stores `en_ipa` post-`strip_linking_r` + 7 variant configs
- **Date:** 2026-12-13
- **Source:** `transducer/AGENTS.md` + export script design
- **Decision:** Store `en_ipa` after `strip_linking_r()` (note: `analysis_final7.xlsx` stores `ipa_ref` before stripping), and include expected `slovo` labels for 7 alternative runtime configs (`uzsia`, `r_ap`, `r_gr`, `ng_bican`, `schwa_bican`, `dlzka_prisna`, `c_ts`) alongside `FINAL`.
- **Why:** Allows testing every runtime switch in the Rust checker against all 1,731 corpus entries.

## D9. Learning-first collaboration workflow
- **Date:** 2026-12-13
- **Source:** Denis's choice
- **Decision:** When Denis hits a Rust obstacle or asks about a concept while coding, do not hand over the finished code solution. Instead, give targeted hints, explain the underlying Rust concept, and point to official documentation (The Rust Book, `std` docs, crate docs).

## D10. Two-repository layout (public transducer + private thesis data)
- **Date:** 2026-12-13
- **Source:** Denis's choice
- **Decision:** Keep the thesis corpus, workbooks, dictionary PDFs, and explorer in a **private** repository, and publish the Rust transducer (`transducer/`) as its own **public** repository so anyone can try it out. Add `tests/golden.json` (and `/target`) to `transducer/.gitignore` so copyrighted dictionary entries are never committed to the public repo; full-corpus golden tests will run locally when `tests/golden.json` (or `GOLDEN_PATH`) is present.
- **Why:** Allows sharing the Rust transducer publicly (thesis link, portfolio, live demo) without leaking copyrighted Bakos / Cambridge / OED dictionary data.

