<a id="top"></a>

# pyRIM — Readability Index for Music / Índice de Legibilidad Musical

**Select language / Selecciona el idioma:** [🇺🇸 English](#english) · [🇪🇸 Español](#espanol)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENCE_MIT)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB.svg)](https://www.python.org/)
[![Development status](https://img.shields.io/badge/status-open%20beta-orange.svg)](https://github.com/patricio1979/pyrim)

---

<a id="english"></a>

## 🇺🇸 English

**pyRIM** is an open-source Python implementation of the **Readability Index for Music (RIM)**, or *Índice de Legibilidad Musical (ÍLeMus)*: a cognitive and mathematical approach to estimating the complexity of **written music in Common Western Music Notation (CWMN)**.

It analyses digitally encoded musical scores, computes five indicators, and produces **corpus-relative complexity rankings** using principal component analysis (PCA). An optional regression-tree analysis explores a corpus-relative difficulty grouping. The intended maximum number of difficulty levels is configurable (default is three).

> **Scope:** RIM estimates properties of *musical notation*, integrating the overall difficulty and complexity of a fragment of music notation. Its outputs should be interpreted in relation to the selected corpus, instrument, reading level, and encoding quality.

**Repository:** <https://github.com/patricio1979/pyrim><br>
**Release documented here:** **v0.09 Open Beta** (`pyRIM v0.09 beta_open`; Python package version `0.9.0b0`)<br>
**Research context:** Universidad Nacional Autónoma de México (UNAM), Music Cognition.

**Foundational publications:** [*Towards a Readability Index for Music* — Journal of Music, Technology & Education (English)](https://doi.org/10.1386/jmte_00066_1) · [*El ÍleMus (Índice de Legibilidad Musical)* — doctoral thesis, UNAM (Spanish)](https://repositorio.unam.mx/contenidos/3712922).

<a id="en-contents"></a>
### Contents

- [Release notes: v0.09 Open Beta](#en-release-notes-v009-open-beta)
- [Overview](#en-overview)
- [The five RIM indicators](#en-the-five-rim-indicators)
- [Features and input formats](#en-features-and-input-formats)
- [Requirements and installation](#en-requirements-and-installation)
- [Quick start](#en-quick-start)
- [Understanding the results](#en-understanding-the-results)
- [Method and processing pipeline](#en-method-and-processing-pipeline)
- [Notation classes](#en-notation-classes)
- [Preparing a reliable corpus](#en-preparing-a-reliable-corpus)
- [Known limitations and troubleshooting](#en-known-limitations-and-troubleshooting)
- [Project structure](#en-project-structure)
- [Development roadmap](#en-development-roadmap)
- [Research and citation](#en-research-and-citation)
- [Contributing and license](#en-contributing-and-license)

<a id="en-release-notes-v009-open-beta"></a>
### Release notes: v0.09 Open Beta

**December 2026.** This release consolidates scientific computation, MusicXML processing, corpus analysis, graphical interaction, physical engraving and software distribution. These notes distinguish validated behavior from pending verification; they do not replace a commit-by-commit changelog.

<a id="en-1-scientific-computation-and-methodological-choices"></a>
#### 1. Scientific computation and methodological choices

- **Five-indicator model retained:** MRU, Ink Amount, Fifths, Bits per MRU, and Free Energy remain the five variables used for corpus-relative analysis. The 19 underlying notation classes remain conceptually distinct from these indicators.
- **Progressive information normalization (1/N):** for each notation class, `entropies_normalized()` divides the accumulated progressive information content and entropy by **N**, the number of MRUs. Thus **1/N is the normalization factor**, not the complete formula for Bits per MRU, which combines the normalized quantities using notation-class weights. The Jensen–Shannon contribution is disabled in the reviewed implementation.
- **Free Energy computation revised:** at constant informational load and tactus, **faster tempo increases Free Energy**. The computation uses the reference MRU duration at quarter note = 60 BPM, the tactus-dependent reference reading time, and the ratio of reference to actual MRU duration. The formula is documented in [The five RIM indicators](#en-the-five-rim-indicators).
- **Ink Amount:** Verovio engraves the score and `resvg_py` rasterizes SVG pages in memory on a white background. Grayscale-weighted coverage is converted to square millimetres per MRU (mm²/MRU). This replaces binary pixel counting and the external executables. Historical values and derived analyses obtained using the former renderer are not directly comparable.
- **Tempo resolution:** the parser considers notated metronome indications and recognized character/tempo vocabulary before treating MusicXML `<sound tempo>` as a fallback. In the absence of usable tempo data, the GUI's default quarter-note BPM is used (60 by default). Tempo indications should carry forward until superseded.
- **Tempo vocabulary and rubato:** recognized text indications, stored tempo returns, and rubato handling were revised in the development discussions. Rubato is modeled as a temporal variation until a subsequent explicit tempo instruction; validation of complex metronomic equivalences and tempo changes remains necessary.

<a id="en-2-musicxml-parsing-timing-and-score-structure"></a>
#### 2. MusicXML parsing, timing and score structure

- **MusicXML formats:** `.xml`, `.musicxml`, and compressed `.mxl` are discovered recursively. The updated MXL reader uses `META-INF/container.xml` and its `rootfile` `full-path` rather than assuming a fixed XML filename inside the archive. A revised pixel-rendering reader also supports the archive route; end-to-end rendering on all platforms remains a validation task.
- **Note and rest durations:** treatment of `<duration>`, `<type>`, augmentation dots and tuplets was reviewed to prevent multiplying timing factors twice. Synthetic checks covered zero to three dots. Full-measure rests in unusual meters and changes of `<divisions>` still warrant regression tests.
- **Text-vocabulary reuse:** the cursor of each opened notation vocabulary is reset before processing another score, preventing empty definitions on subsequent corpus files.
- **Forward events and barlines:** a `<forward>` is a timeline displacement, **not automatically a repeat sign**. Barlines are structural boundaries shared across staves; proposed rewrites that treated them as independent per voice/note were **withdrawn**. A narrower fix for associating barlines with the actual measure, especially when a voice skips a measure, remains under review.
- **Validation-first approach:** changes to MusicXML interpretation should be supported by an explicit [MusicXML 4.0 reference](https://www.w3.org/2021/06/musicxml40/musicxml-reference/), a failing input example, and a regression test. The review identified outstanding cases rather than treating every proposed correction as completed.

<a id="en-3-corpus-processing-statistical-analysis-and-csv-output"></a>
#### 3. Corpus processing, statistical analysis and CSV output

- **Explicit file selection and error reporting:** corpus discovery includes nested folders and all three MusicXML extensions. A score that cannot be parsed or evaluated is excluded from the results and counted as **not processed** rather than stopping the batch. The CSV records processed and unprocessed file counts. Processing runs in a worker thread; an empty or entirely unsuccessful corpus produces a dedicated notification without PCA or CSV export.
- **PCA display order:** the agreed CSV ordering is **ascending PC1** (`reverse=False`). This is a deliberate display choice, **separate from the meaning of the `PCA ranking` column**. Do not silently reverse it during a code cleanup.
- **Configurable difficulty levels:** the GUI setting **Maximum Difficulty Levels** defaults to **3**. It replaces the documentation's old assumption that the user must work with exactly five levels.
- **Regression-tree target:** the intended v0.09 workflow uses the user-configured difficulty mapping rather than learning a raw continuous PC1 value. A tree prediction is intrinsically continuous and must not be silently cast to an integer. **The precise target, ordering of mapping/training, and CSV/plot outputs require verification in the integrated regression-tree code** before claiming this as a finished feature.
- **CSV metadata:** retained fields include corpus path, instrument, tactus, application version and generation date, alongside PCA loadings and explained variance. Processed and unprocessed file counts are included. Optional tree diagnostics should be interpreted from the generated outputs.
- **Interpretation of `Zscore`:** in the reviewed pipeline this field stores the oriented PC1 coordinate, **not an independently calculated conventional z-score**; the legacy column label should not be interpreted literally.

<a id="en-4-graphical-interface-redesign"></a>
#### 4. Graphical interface redesign

The bilingual Tkinter interface provides a 13-value `gui()` return contract. The integrated desktop workflow includes the following controls and feedback:

| Area | v0.09 Open Beta interface |
| --- | --- |
| Corpus and analysis | Folder selection, instrument/part (`piano`), default tempo (60 BPM), tactus (1–3), maximum difficulty levels (3 by default), rhythm/pitch-only mode and optional regression tree. |
| Page layout | Standardized or original MusicXML page dimensions, with fallback to the selected dimensions when original dimensions are unavailable or invalid. |
| Page format | US Letter (default), A4, Music, Legal, A3 or custom dimensions in millimetres. |
| Staff height and DPI | 7 mm and 150 DPI by default; supported resolutions: 100, 150, 200 and 300 DPI. |
| Progress | A responsive window with logo, elapsed time, stage, counts and percentage; analysis executes in a worker thread while Tk remains on the main thread. |
| Completion | Success notification after saving; dedicated bilingual notification for empty corpora or corpora with no valid results. |

The progress window does not provide cooperative cancellation. Actual macOS two-finger trackpad behavior has not been independently verified.

<a id="en-5-release-integration-and-test-status"></a>
#### 5. Release-integration and test status

| Item | Validation status |
| --- | --- |
| Automated tests | 231 tests passed, as confirmed in the reference environment. |
| Corpus processing | Nine reference scores; additional mixed-validity, all-invalid and empty corpus checks. |
| Ink Amount | Nine scores evaluated under five engraving/rasterization configurations (45 score/configuration combinations). |
| Package integrity | Wheel `0.9.0b0`, 21 Python modules, nine resources, no external executables; 30 source/resource files matched byte for byte. Temporary installation, imports and resource lookup passed. |
| Desktop application | macOS ARM64 PyInstaller build; native `resvg_py` extension and Verovio data included. Nine scores processed, none failed; all 45 indicator values and PCA/difficulty outputs matched the source execution at CSV export precision. |
| Pending verification | Full-corpus execution from the installed wheel, other machines and operating systems, Python 3.12/3.13, broader MusicXML cases and the deferred CIPI corpus. |

**Open Beta** denotes a version available for evaluation, not exhaustive validation of all scores, exporters or platforms.

<a id="en-overview"></a>
### Overview

Musical readability concerns how readily a musician can decode and organize information presented in a score. RIM combines notational, informational, visual, and temporal dimensions.

PyRIM is designed for **comparative research with collections of scores**. Examples include:

- Comparing the notation complexity of pieces in a pedagogical repertoire.
- Examining how a change in assumed tactus level influences the indicators.
- Studying relationships between notation-derived complexity and independently collected assessments of reading or performance difficulty.
- Producing reproducible, inspectable indicators before statistical analysis in another environment.

The underlying research model and its scientific validation are separate from the software's PCA and decision-tree routines. In particular, a decision tree trained on a ranking generated by pyRIM does **not**, by itself, establish external predictive validity against judgments by musicians.

<a id="en-the-five-rim-indicators"></a>
### The five RIM indicators

| Indicator | What it represents | Implementation notes |
| --- | --- | --- |
| **MRU — Metric Reading Unit** (*ULM — Unidad de Lectura Musical*) | The number of metric units into which the score is partitioned for a chosen reading/tactus level. | Derived from meter, duration, and the selected tactus level. |
| **Ink Amount** (*Cantidad de Tinta*) | Visual density of the engraved notation. | Rendered music is rasterized and grayscale-weighted ink area is expressed in mm² per MRU. |
| **Fifths** (*Quintas*) | The key-signature accidental load. | Mean **absolute** number of sharps/flats implied by the prevailing key signature, weighted across measures; not a count of local chromatic accidentals. |
| **Bits per MRU** (*Bits por ULM*) | Weighted information load of the encoded notation classes. | Uses progressive distributions, information content, entropy, and notation-class weights; the weights are associated with the intrinsic-complexity research. |
| **Free Energy** (*Energía Libre*) | Information load under the temporal conditions of reading. | Uses reference and actual MRU durations and a tactus-specific reading-time parameter; for fixed informational load and tactus, faster tempo increases Free Energy. |

**Ink Amount operationalization.** For a score with $N_{\mathrm{MRU}}$ reading units, $P$ rendered pages and $n_p$ pixels on page $p$:

$$
IA=\frac{1}{N_{\mathrm{MRU}}}\left(\frac{25.4}{DPI}\right)^2\sum_{p=1}^{P}\sum_{i=1}^{n_p}\left(1-\frac{G_{p,i}}{255}\right)
$$

Here $G_{p,i}=0.299R+0.587G+0.114B$ is the weighted grayscale intensity on a white background. The result is expressed in mm²/MRU. The physical area conversion reduces dependence on raster resolution but does not remove dependence on engraving settings. Record page layout, page dimensions, staff height and DPI separately when reporting results; the CSV schema is unchanged.

<a id="en-tactus-levels"></a>
#### Tactus levels

The graphical interface provides three settings:

| GUI level | Reading model | Reference time used for Free Energy |
| --- | --- | --- |
| **1 — Pulse / Beginners** | Pulse-level MRUs | 2,000 ms |
| **2 — Accents / Intermediate** | Accent-group MRUs | 1,360 ms |
| **3 — Whole measure / Advanced** | Measure-level MRUs | 780 ms |

These times are **parameters of the current implementation**, not measured completion times for a particular user. The corresponding computation in `src/pyrim/app.py` is:

```text
Free Energy = Bits per MRU × (reference MRU duration / reference reading time)
                          × (reference MRU duration / actual MRU duration)
```

The reference MRU duration is evaluated using a quarter-note reference tempo of 60 BPM (1,000 ms). Actual mean MRU duration reflects the estimated tempo of the score. Bits per MRU uses 1/N to average progressive information quantities, not as its entire definition.

The second and third settings can produce substantially different partitions of the same score. Always document the chosen setting when reporting results.

<a id="en-features-and-input-formats"></a>
### Features and input formats

- **Batch processing** of a selected corpus folder, including its subfolders.
- Input discovery for `.xml`, `.musicxml`, and `.mxl` files, including compressed MusicXML container handling.
- Extraction of **19 notation classes** from MusicXML.
- MRU segmentation and computation of the five RIM indicators.
- Part selection by instrument/part information, particularly useful with multi-part scores.
- Engraving with **Verovio** and rasterization with the **resvg_py** library to estimate Ink Amount.
- **Robust scaling and one-component PCA** to produce a relative ranking.
- An optional regression-tree analysis, with configurable maximum difficulty levels as the intended v0.09 target; verify target integration in the released tree code.
- CSV reports with **English or Spanish** headings, corpus metadata, PCA loadings, and explained variance.
- A desktop **Tkinter GUI**; no command-line argument interface is currently provided.

**Input compatibility:** Uncompressed `.xml` and `.musicxml` are straightforward inputs. The revised `.mxl` workflow reads `META-INF/container.xml`, resolves the packaged score through `rootfile` `full-path`, and includes a corresponding archive path in the pixel-rendering module. End-to-end compatibility still requires testing across different MXL exporters and operating systems; exporting uncompressed MusicXML is a reasonable diagnostic fallback if an archive fails.

MusicXML originating in **MuseScore** is the primary development reference. Outputs from other notation applications may require careful checking, especially for layout, hidden notation, instrument names, and direction elements.

<a id="en-requirements-and-installation"></a>
### Requirements and installation

<a id="en-1-prerequisites"></a>
#### 1. Prerequisites

- **Python 3.12 or later**. The reference environment is Python 3.14.6, macOS 14.5, Apple Silicon (ARM64). Dependency metadata admits Python 3.12 and 3.13; functional testing on those versions remains pending.
- **Tkinter / Tcl/Tk**, provided by the Python distribution or operating system, and a working desktop environment.
- **resvg_py**, a Python dependency with a native rasterization extension; no separate resvg executable is required.

`pyproject.toml` declares seven direct dependencies: NumPy, pandas, Matplotlib, scikit-learn, Pillow, Verovio and resvg_py. `requirements.txt` pins 19 runtime and transitive dependencies for the validated reference environment, not a universal cross-platform lock file.

<a id="en-2-clone-and-create-a-virtual-environment"></a>
#### 2. Clone and create a virtual environment

**macOS / Linux**

```bash
git clone https://github.com/patricio1979/pyrim.git
cd pyrim
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/patricio1979/pyrim.git
cd pyrim
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Use Python 3.12 or later when creating the environment. If PowerShell prevents activation, use the environment's `python.exe` directly.

To reproduce the reference dependency versions in a fresh compatible environment, use the following instead of the ordinary editable installation:

```bash
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m pip check
```

<a id="en-3-check-the-graphical-and-rendering-dependencies"></a>
#### 3. Check the graphical and rendering dependencies

```bash
python -m tkinter
python -m pip check
python -c "import verovio, resvg_py; print('Rendering imports OK')"
```

Verovio and resvg_py are installed as Python dependencies. Compatible native dependency builds are required for the target system. The reference versions are Verovio 6.2.1 and resvg_py 0.5.0. No separate renderer download or executable permission changes are needed.

<a id="en-quick-start"></a>
### Quick start

<a id="en-1-prepare-a-corpus-folder"></a>
#### 1. Prepare a corpus folder

Create a folder with at least two well-formed, uncompressed MusicXML scores (larger collections are more useful for PCA comparisons):

```text
my_corpus/
├── piece_01.musicxml
├── piece_02.musicxml
└── subfolder/
    └── piece_03.xml
```

Scores may be organized in subfolders; pyRIM discovers eligible files recursively. Check that the intended part and instrument information are encoded consistently.

<a id="en-2-launch-pyrim"></a>
#### 2. Launch pyRIM

From the cloned repository, with the virtual environment activated:

```bash
python run_pyrim.py
```

<a id="en-3-configure-the-gui"></a>
#### 3. Configure the GUI

GUI control labels are shown in English here. This documentation does not translate GUI control names.

1. Select the interface language using the two flag buttons.
2. Click **Load** and select the corpus folder. The generation button is disabled until a folder is loaded.
3. Enter **Instrument / MusicXML part** (default `piano`).
4. If no tempo marks are in the score, enter **Default Tempo (1/4, BPM)** (default `60`); this must be a positive integer.
5. Select **Tactus Level** 1, 2 or 3.
6. Set **Maximum Difficulty Levels** (default `3`, valid input `1–999`).
7. Optionally enable **Only evaluate Rhythm and Pitch classes**. This limits the classes contributing to the information calculation; it does **not** disable MRU, Ink Amount, Fifths or Free Energy.
8. Optionally enable **Generate Regression Tree**. Confirm that the release's regression-tree module implements the intended mapped-level target.
9. Configure page layout (standardized or original), page format, staff height and rasterization DPI. The reference defaults are standardized US Letter (215.9 × 279.4 mm), 7 mm and 150 DPI.
10. Click **Process**. The progress window reports elapsed time, processing stage and counts. Choose the CSV destination when requested; the success dialog shows the saved-results location.

An empty corpus or a corpus with no successfully processed scores produces a notification without CSV export.

The form can scroll independently of the fixed action buttons. Use a mouse wheel, supported trackpad gesture or the scrollbar. **Exit** or closing the window cancels the form without starting processing.

Processing time depends on corpus size, score length, notation complexity, and rasterization speed. The GUI requires a desktop environment; it is not designed for a headless server.

<a id="en-4-inspect-the-output"></a>
#### 4. Inspect the output

Open the CSV in a spreadsheet or import it into Python/R, taking account of the **metadata sections before the main data table**. Keep the original CSV for auditability and report the software version and corpus configuration alongside any derived statistics.

<a id="en-understanding-the-results"></a>
### Understanding the results

<a id="en-csv-report-structure"></a>
#### CSV report structure

Report field names below are kept in English rather than translated. The application may localize its own CSV headers according to the selected language.

The output contains labelled sections rather than a single header-and-data table:

1. **RIM Metadata:** corpus folder, instrument, tactus level, application version, generation date, and processed/unprocessed file counts.
2. **PCA Metadata:** PC1 loadings (in the order MRU, Ink Amount, Fifths, Bits per MRU, Free Energy) and explained variance.
3. **Main results table:** one record for each successfully processed score.

Main columns in the English report:

| Column | Interpretation |
| --- | --- |
| `File name` / `Title` | File identifier and score title, when provided by the MusicXML. |
| `MRU` | Number of metric reference units. |
| `Ink Amount` | Grayscale-weighted ink area in mm²/MRU. |
| `Fifths` | Measure-weighted absolute key-signature accidental load. |
| `Bits per MRU` | Weighted information indicator. |
| `Free Energy` | Tempo/tactus-dependent information indicator. |
| `PCA ranking` | **Corpus-relative ordering**; rank 1 is the highest oriented PC1 score. |
| `Zscore` | **Currently stores the PC1 projection**, not a separately standardized statistical z-score. The column name is retained from the implementation and should be interpreted cautiously. |
| `difficulty levels` | Mapped corpus-relative levels with user-defined maximum (default 3); do not equate this column with an independent human difficulty assessment. |


Optional regression-tree diagnostics are separate from the fixed ten-column results table. Rendering parameters are not additional CSV metadata fields. Record them separately for reproducibility.

**Important:** PCA is fitted **separately to the input corpus**. Therefore, the ranking, component loadings, explained variance, and PC1 coordinates can change if you add or remove scores.

<a id="en-pca-operationalization"></a>
#### PCA operationalization

For every successfully processed score, the five indicators are assembled into a numeric feature matrix. The current implementation:

1. Uses `RobustScaler` to scale the five variables (median / interquartile-range based).
2. Fits `PCA(n_components=1)` to the scaled matrix.
3. Orients the sign of PC1 so that the **sum of its loadings is non-negative**.
4. Constructs a corpus-relative ranking from the oriented PC1 coordinate. For the v0.09 CSV, the agreed **display order** is ascending PC1 (`reverse=False`); display order does not redefine the meaning of the ranking column.
5. Reports PC1 loadings and the percentage of variance explained.

The PCA component is a **data-derived composite**, not a fixed-weight readability formula. A loading may be negative even after the global sign has been oriented. Inspect the loadings before assuming that the first component measures every dimension in the same direction.

<a id="en-optional-regression-tree-and-maximum-difficulty-levels"></a>
#### Optional regression tree and maximum difficulty levels

The v0.09 GUI introduces **Maximum Difficulty Levels**, with a default of **3**, instead of a fixed five-level setting. The intended regression-tree design uses that mapped corpus-relative difficulty level as its target, with the five RIM indicators as predictors. Predictions may remain continuous; rounding them to integers inside the learning pipeline would discard information.

The development snapshots are **not all mutually consistent**: one reviewed regression-tree implementation builds its own ordinal grouping, while a reviewed main script invokes the tree before appending the user-defined difficulty level. Therefore, a complete v0.09 regression-target change must be confirmed in the **exact code staged for the commit** before describing the tree as trained on the new mapping. The validation setup in an inspected tree implementation uses LOOCV below 20 scores and repeated shuffled 80/20 splits from 20 scores onward, but the released implementation and produced diagnostics should be checked rather than inferred.

> **Interpretation warning:** A model fitted to labels derived from the same corpus-relative RIM/PCA computation measures agreement with that **internal** target, not independent confirmation of pedagogical or performance difficulty. External validity requires independent human or educational reference data.

<a id="en-method-and-processing-pipeline"></a>
### Method and processing pipeline

```text
Select folder / instrument / tactus / default BPM
                  │
                  ▼
Discover .xml / .musicxml / .mxl files recursively
                  │
                  ▼
Parse MusicXML and select the musical part (gatherElts)
                  │
                  ▼
Extract notation classes and event distributions (organize)
                  │
                  ▼
Construct each music reading unit (mru)
                  │
                  ├──► Key-signature indicator (histoFifths)
                  │
                  ├──► Information indicators (his_to_prob, entropies_normalized)
                  │
                  └──► Engrave and rasterize (Verovio → resvg_py → weighted physical ink area)
                  │
                  ▼
Calculate the five indicators for each score
                  │
                  ▼
Robust scaling + PC1 ranking (build_complexity_index)
                  │
                  ├──► Optional regression tree (build_regression_tree)
                  │
                  ▼
Map/record corpus-relative levels; save metadata/results (save_results_to_csv)
```

In the underlying event representation, a notation-class observation is associated with an event identifier, value, measure index, and MRU position. The parser preserves MusicXML event order rather than passing the document through a JSON conversion that might rearrange its sequence.

<a id="en-notation-classes"></a>
### Notation classes

The **19 classes** extracted by the current implementation are distinct from the **five final RIM indicators**. These class-level data support the construction of the information indicator:

| Class | Operational description |
| --- | --- |
| Rhythm duration | Notated duration, including note type, tuplets, and augmentation dots. |
| Pitch | Pitch derived from diatonic step, alteration, and octave. |
| Rhythm interval | Difference between successive duration values in the parsing sequence. |
| Pitch interval | Difference between successive pitch values in the parsing sequence. |
| Accidentals | Explicit accidental elements and recognized textual accidental indications. |
| Dynamics | Dynamic markings and recognized dynamic text. |
| Clefs | Clef declarations and their persistence until a change. |
| Rests | Presence and distribution of notated rests. |
| Dots | Presence of augmentation dots; their count is also used when computing rhythmic duration. |
| Ties | Presence of tie-related notation. |
| Slurs | Presence of slur-related notation. |
| Wedges | Crescendo/decrescendo hairpin-related notation. |
| Agogic / expression | Recognized expression and agogic text. |
| Articulations | Articulation symbols and encoded attributes. |
| Ornaments | Ornament symbols and encoded attributes. |
| Barlines | Barline and related structural markings. |
| Repetition signs | Encoded repeat signs and recognized repeat text. |
| Octave signs | Octave-shift spans. |
| Fermatas | Fermata symbols and encoded attributes. |

**Header-like information**—especially **time signature**, **key signature**, and **tempo/character**—requires special treatment. It conditions subsequent events or the construction of MRUs instead of simply appearing as another independent event class. Key signatures supply `Fifths`; tempo and character information influence temporal indicators.

The parser's rhythm and pitch intervals follow the order of events in the MusicXML representation. They do not claim to reconstruct every possible simultaneity or perceptual voice-leading relationship in polyphonic scores.

<a id="en-preparing-a-reliable-corpus"></a>
### Preparing a reliable corpus

Results depend on the quality of the encoded musical source. Before a comparative study:

1. **Choose comparable material.** Document repertoire, edition/export software, scoring, instrument, and inclusion rules.
2. **Verify notation completeness.** Avoid deleting rests merely for appearance; preserve meter, meaningful tempo changes, ties, and direction elements.
3. **Check hidden objects.** Some notation applications omit, relocate, or encode hidden elements differently in MusicXML.
4. **Check part names and voices.** In multi-part material, ensure that the intended instrument is selected consistently. PyRIM uses four internal voice slots per staff (1–4, 5–8, 9–12, etc.); this is a project convention, not a requirement of [MusicXML `<voice>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/voice/).
5. **Review textual instructions.** The program uses editable vocabularies in `src/pyrim/resources/thesauri/` to recognize several categories of textual notation.
6. **Inspect a small pilot corpus** before processing the complete collection, especially after changing notation software or export settings.
7. **Keep settings constant** for a reported comparison and retain the source MusicXML plus generated CSV.

<a id="en-editable-text-vocabularies"></a>
#### Editable text vocabularies

The repository contains text definitions such as:

```text
src/pyrim/resources/thesauri/
├── thesaurusAccidentals.txt
├── thesaurusDynamics.txt
├── thesaurusExpression.txt
├── thesaurusRepetition.txt
├── thesaurusCharacter.json
└── thesaurusTempo.json
```

When a score uses a phrase that is absent from the corresponding vocabulary, the associated textual information may not be classified as intended. Review and update these definitions **before** processing a corpus; retain a copy of any modified vocabulary for reproducibility.

For the text thesauri, abbreviations are normalized in parts of the parsing workflow (for example, `D.C.` may be matched as `dc`). Check the normalization behaviour when adding new terms.

<a id="en-accent-grouping-in-irregular-meters"></a>
#### Accent grouping in irregular meters

The historical implementation supports a hidden text override for accent groupings. A text item attached to the first note of the relevant measure can begin with `a` followed by rhythmic values, for example:

```text
a 4 4. 4
```

This encodes an accent grouping of quarter + dotted quarter + quarter for a 7/8 measure. The precise handling of accent patterns should be verified against the current `mru.py` for research-critical use; the default grouping may differ from the editor's beaming.

<a id="en-known-limitations-and-troubleshooting"></a>
### Known limitations and troubleshooting

| Issue | Practical guidance |
| --- | --- |
| **Compressed `.mxl` causes a parsing/rendering error** | The parser and pixel-reading modules contain an MXL container path. Confirm the deployed versions, archive rootfile and rendering dependencies; use uncompressed MusicXML as a diagnostic fallback. |
| **Rendering dependency fails to import** | Check `python -m pip check`, the imports of `verovio` and `resvg_py`, and native dependency compatibility with the operating system and CPU. |
| **Tkinter fails or no window appears** | Ensure the Python installation supports Tk and that you are using a desktop session. Try `python -m tkinter`. |
| **Part not found or unexpected instrument analysed** | Examine `<part-list>`, `<part-name>`, `<instrument-name>`, and part IDs in the source file. Confirm that parsing and rendering select the intended part. |
| **Wrong/missing BPM or meter** | Check the exported MusicXML metronome and time-signature elements; choose a documented default BPM. Hidden time signatures may be absent from exports. |
| **Textual markings ignored** | Update the appropriate thesaurus file and check whether the source encodes the text in an expected category. |
| **Results change when a score is added** | This is expected for corpus-fitted PCA. Compare on a common corpus or build a separately defined reference calibration. |
| **CSV does not open as an ordinary single table** | The file intentionally includes metadata sections ahead of the results header. Locate the main-table header during import. |
| **Very small or homogeneous corpus** | PCA can be statistically unstable, degenerate, or uninformative; use a sufficiently varied corpus and inspect the explained variance and loadings. |

**Additional v0.09 code-review findings (not all resolved in the reviewed source):**

- Historical review identified uninitialized graphical coordinates when notes lack `default-x` and `default-y`; verify this case with targeted tests.
- Some `<forward>` cases can fail at the beginning of a measure or re-use the wrong rhythmic-duration variable; `<forward>` without repeat notation must not be treated as a measure repeat.
- Barline extraction must use **actual measure identifiers**, not the positional index of a voice's filtered measure list when voices skip measures. The barline is a shared measure boundary; a global rewrite of its internal representation has **not** been approved.
- The extraction of `<measure-repeat>` and `<beat-repeat>` should be checked under MusicXML `<measure-style>`, not inferred from an unrelated `<forward>` element.
- Changes to `<divisions>` during a score, full-measure rests in irregular meters, and missing initial time signatures need targeted regression tests.
- Per-file failures are isolated and counted; a corpus with no successful scores does not proceed to PCA. Broader failure scenarios remain verification priorities.
- The precise regression-tree target and export details remain verification priorities; CSV display order is ascending PC1.

Relevant definitions: [MusicXML 4.0 `<duration>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/duration/), [`<forward>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/forward/), [`<barline>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/barline/), and [`<voice>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/voice/).

Additional historical limitations and verification priorities include:

- Positioning and voice association of MusicXML `<direction>` and `<dynamics>` elements.
- Inconsistent representation of removed rests (`<forward>`), measure repeats, pickup measures, and altered measure numbering.
- Multimeasure rests and certain metronomic equivalences.
- Octave shifts and the handling of notes or directions placed on rests.
- Dependence of the pixel metric on the engraving and rendering configuration.
- Note-to-note interval ordering for chords and polyphonic textures.

These cases are **known verification priorities**, not a claim that every issue affects every current version of MuseScore or every file. Likewise, support for additional score encodings does not imply that their renderer-specific details have been validated.

<a id="en-project-structure"></a>
### Project structure

```text
pyrim/
├── run_pyrim.py               # Entry point
├── pyproject.toml             # Package configuration
├── requirements.txt           # Pinned reference environment
├── installer.py               # PyInstaller build helper
├── src/pyrim/
│   ├── app.py                 # Application orchestration
│   ├── core/                  # MusicXML, notation, MRU
│   ├── indicators/            # Information and fifths
│   ├── analysis/              # PCA and regression tree
│   ├── io/                    # CSV and pixel rendering
│   ├── gui/                   # Desktop interface and progress controller
│   └── resources/             # Resource lookup and bundled data
│       ├── images/            # Images and icons
│       └── thesauri/          # Text vocabularies
├── tests/                     # Automated tests
│   └── musicXML/              # Nine reference scores
├── docs/                      # Supplementary material
├── LICENCE_MIT                # MIT license
└── README.md
```

The source launcher delegates to `pyrim.app.main()`. Resources travel with the package. `pyproject.toml` is the primary package configuration.

#### Building and testing

Install the optional distribution tools and build on the target operating system:

```bash
python -m pip install -e ".[distribution]"
python installer.py
```

The build helper locates Verovio resources through the installed module and bundles the native `resvg_py` dependency. It produces an onedir distribution under `dist/`; macOS produces `PyRIM.app`. Only the macOS ARM64 application has been validated in the current reference environment.

Run the unit tests from the repository root:

```bash
python -m unittest discover -s tests -v
python -m pip check
```

Build an internal wheel for package inspection:

```bash
python -m pip wheel . --no-deps --wheel-dir dist/
```

The current `py3-none-any` wheel contains 21 Python modules and nine resources, with no external executables. Native dependencies are installed separately for the target platform. A temporary non-editable installation passed imports and resource checks; full-corpus execution from that installation remains unverified. Before rebuilding, remove stale setuptools `build/lib/` artifacts if present, to avoid packaging obsolete files.

<a id="en-development-roadmap"></a>
### Development roadmap

The following are **planned improvements**, not features promised in the present release:

- [ ] Validate end-to-end `.mxl` extraction and engraving across archive variants and operating systems.
- [ ] Extend the existing 231-test suite and nine-score reference corpus; validate additional operating systems and architectures.
- [ ] Verify the difficulty-mapping target and continuous predictions in the integrated regression tree; offer an exportable visualization and model artifact.
- [ ] Improve direction-to-voice mapping, pickup measures, multimeasure rests, and unusual metronomic equivalences.
- [ ] Support sub-beat tactus levels and more flexible accent patterns.
- [ ] Establish documented procedures for **external validation** against independent difficulty criteria.
- [ ] Consider direct importers for ABC, Humdrum, GUIDO, MNX, and MIDI. For now, convert these formats to MusicXML using a separately validated tool.

<a id="en-selected-historical-milestones"></a>
#### Selected historical milestones

- **v0.09 beta_open (release documented here):** revised scientific normalization and tempo model; MusicXML/MXL parsing maintenance; per-file error isolation and reporting; redesigned GUI; configurable difficulty levels; modular package layout; Ink Amount correction; 231 automated tests, physical ink area, concurrent progress, wheel validation and macOS ARM64 application validation. See the detailed release notes above.
- **v0.08 beta_open:** recursive corpus discovery; `.mxl` archive handling in the main parser; five-indicator PCA ranking; optional regression-tree analysis; bilingual CSV metadata. Not all features have complete cross-platform testing.
- **v0.06 closed beta:** refactoring and improvements to generic functions.
- **v0.05 pre-beta:** accent-level tactus refinements, `<forward>` handling, MRU and barline fixes.
- **v0.04:** corrections to whole-measure tactus, time signatures, and final barlines; addition of a notation style file.
- **v0.03:** fixes to rhythm-duration accounting; changes to information-indicator normalization.
- **v0.02:** adjustments to MRU placement, histogram representation, and textual matching.
- **v0.01:** initial Python port and revision of the earlier JavaScript implementation.

For a precise, commit-by-commit history, consult the [repository commits](https://github.com/patricio1979/pyrim/commits/main/).

<a id="en-research-and-citation"></a>
### Research and citation

<a id="en-scientific-foundations"></a>
#### Scientific foundations

The RIM/ÍLeMus research was developed in the doctoral project of **Patricio Federico Calatayud** at UNAM, with a broader research collaboration involving Pablo Padilla Longoria, María del Mar Galera-Núñez, and Gabriela Pérez-Acosta.

1. **Doctoral thesis (in Spanish)**<br>
   Calatayud, P. F. (2024). *El ÍleMus (Índice de Legibilidad Musical): un nuevo modelo cognitivo matemático para la medición de la legibilidad en música escrita* [Doctoral dissertation, Universidad Nacional Autónoma de México]. [UNAM repository](https://repositorio.unam.mx/contenidos/3712922).

2. **RIM theoretical model (in English, JMTE)**<br>
   Calatayud, P. F., Padilla Longoria, P., Galera-Núñez, M. del M., & Pérez-Acosta, G. (2025). *Towards a Readability Index for Music: A cognitive-based theoretical approach to complexity in written music.* *Journal of Music, Technology & Education, 16*(3), 247–269. [https://doi.org/10.1386/jmte_00066_1](https://doi.org/10.1386/jmte_00066_1). *(Volume is dated 2023; article was published online in 2025.)*

3. **Intrinsic complexity of notation classes**<br>
   Calatayud, P. F., Padilla Longoria, P., Galera-Núñez, M. del M., & Pérez Acosta, G. (2025). Un indicador para evaluar la Complejidad Intrínseca en notación musical de la Práctica Común. *Epistemus, 13*(1), e081. [https://doi.org/10.24215/18530494e081](https://doi.org/10.24215/18530494e081).

4. **Application to difficulty orderings in flute pedagogy**<br>
   Calatayud, P. F., Padilla-Longoria, P., Galera-Núñez, M. del M., & Pérez-Acosta, G. (2026). Legibilidad musical y aprendizaje computacional: comparación de ordenamientos de dificultad en música escrita para los niveles de estudios en flauta transversa. *FIGURAS Revista Académica de Investigación, 7*(2), 8–33. [https://doi.org/10.22201/fesa.26832917e.2026.7.2.463](https://doi.org/10.22201/fesa.26832917e.2026.7.2.463).

<a id="en-citing-the-software"></a>
#### Citing the software

When using pyRIM in a publication, cite **the software repository and the exact version or commit used**, in addition to the relevant methodological papers. Record your corpus, instrument, tactus setting, default BPM, source engraving application, and any modified text vocabularies.

Suggested minimum software reference (adapt to the citation style required by your venue):

> Calatayud, P. F. (2026). *pyRIM: A Python implementation of the Readability Index for Music* [Computer software; `v0.09 beta_open`, or the exact commit used]. GitHub. https://github.com/patricio1979/pyrim

*The software reference above is a recommended citation format, not an existing DOI or archived software release.*

<a id="en-contributing-and-license"></a>
### Contributing and license

Issues, reproducible MusicXML examples, documentation corrections, and pull requests are welcome. For bug reports, include the pyRIM version/commit, operating system, Python version, a minimal MusicXML example when shareable, and the exact error message.

This software is distributed under the **MIT License**. See [`LICENCE_MIT`](LICENCE_MIT) for the legally operative terms. The scientific articles and dissertation linked above have their **own publication and reuse terms**, separate from the software license.


---

**Select language / Selecciona el idioma:** [🇺🇸 English](#english) · [🇪🇸 Español](#espanol) · [↑ Top / Inicio](#top)

---

<a id="espanol"></a>

## 🇪🇸 Español

**pyRIM** es una implementación de código abierto en Python del **Readability Index for Music (RIM)**, o *Índice de Legibilidad Musical (ÍLeMus)*: un enfoque cognitivo y matemático para estimar la complejidad de la **música escrita en notación musical occidental de práctica común** (*Common Western Music Notation*, CWMN).

Analiza partituras codificadas digitalmente, calcula cinco indicadores y produce **ordenamientos de complejidad relativos al corpus** mediante análisis de componentes principales (PCA). Un análisis opcional con árbol de regresión examina agrupaciones de dificultad relativas al corpus. El número máximo previsto de niveles de dificultad es configurable (tres por defecto).

> **Alcance:** RIM estima propiedades de la *notación musical*, integrando la dificultad y complejidad global de un fragmento de música escrita. Los resultados se interpretan en función del corpus, el instrumento, el nivel de lectura y la calidad de la codificación.

**Repositorio:** <https://github.com/patricio1979/pyrim><br>
**Versión documentada:** **v0.09 Open Beta** (`pyRIM v0.09 beta_open`; versión del paquete Python `0.9.0b0`).<br>
**Contexto de investigación:** Universidad Nacional Autónoma de México (UNAM), Cognición Musical.

**Publicaciones fundamentales:** [*Towards a Readability Index for Music* — Journal of Music, Technology & Education (inglés)](https://doi.org/10.1386/jmte_00066_1) · [*El ÍleMus (Índice de Legibilidad Musical)* — tesis doctoral, UNAM (español)](https://repositorio.unam.mx/contenidos/3712922).

**Nota editorial:** Las secciones **GUI** y **Reports** se mantienen en inglés, al igual que los nombres literales de los controles y los campos de salida, conforme a la documentación principal.

<a id="es-contenido"></a>
### Contenido

- [Novedades: v0.09 Open Beta](#es-novedades-v009-open-beta)
- [Descripción general](#es-descripción-general)
- [Los cinco indicadores de RIM](#es-los-cinco-indicadores-de-rim)
- [Funciones y formatos de entrada](#es-funciones-y-formatos-de-entrada)
- [Requisitos e instalación](#es-requisitos-e-instalación)
- [Guía de inicio](#es-guía-de-inicio)
- [Understanding the results](#es-understanding-the-results)
- [Método y flujo de procesamiento](#es-método-y-flujo-de-procesamiento)
- [Clases de notación](#es-clases-de-notación)
- [Preparación de un corpus fiable](#es-preparación-de-un-corpus-fiable)
- [Limitaciones conocidas y solución de problemas](#es-limitaciones-conocidas-y-solución-de-problemas)
- [Estructura del proyecto](#es-estructura-del-proyecto)
- [Plan de desarrollo](#es-plan-de-desarrollo)
- [Investigación y citas](#es-investigación-y-citas)
- [Contribuciones y licencia](#es-contribuciones-y-licencia)

<a id="es-novedades-v009-open-beta"></a>
### Novedades: v0.09 Open Beta

**Diciembre de 2026.** Esta versión consolida el cálculo científico, el procesamiento MusicXML, el análisis de corpus, la interfaz gráfica, el grabado físico y la distribución del software. Estas notas distinguen el comportamiento validado de la verificación pendiente; no sustituyen el historial de commits.

<a id="es-1-cálculo-científico-y-decisiones-metodológicas"></a>
#### 1. Cálculo científico y decisiones metodológicas

- **Modelo de cinco indicadores:** MRU, Ink Amount, Fifths, Bits per MRU y Free Energy constituyen las cinco variables del análisis relativo al corpus. Las 19 clases de notación son diferentes de estos indicadores.
- **Normalización de información progresiva (1/N):** para cada clase de notación, `entropies_normalized()` divide la suma del contenido de información progresivo y la entropía acumulada entre **N**, el número de MRU. Por tanto, **1/N es el factor de normalización**, no la fórmula completa de Bits per MRU, que combina las cantidades normalizadas mediante ponderaciones de las clases de notación. La contribución Jensen–Shannon está desactivada en la implementación examinada.
- **Revisión de Free Energy:** con carga informativa y tactus constantes, **un tempo más rápido aumenta Free Energy**. El cálculo utiliza la duración de referencia de la MRU a negra = 60 BPM, un tiempo de lectura de referencia dependiente del tactus y la razón entre la duración de referencia y la duración real de la MRU. La fórmula aparece en [Los cinco indicadores de RIM](#es-los-cinco-indicadores-de-rim).
- **Ink Amount:** Verovio graba la partitura y `resvg_py` rasteriza las páginas SVG en memoria sobre fondo blanco. La cobertura ponderada por escala de grises se convierte en milímetros cuadrados por ULM (mm²/ULM). Sustituye el conteo binario de píxeles y los ejecutables externos. Los valores históricos y los análisis derivados del renderizador anterior no son directamente comparables.
- **Determinación del tempo:** el analizador considera indicaciones metronómicas y vocabularios de carácter/tempo antes de utilizar MusicXML `<sound tempo>` como respaldo. Si no existe una indicación utilizable, emplea el valor predeterminado de la GUI (60 BPM inicialmente). Las indicaciones de tempo se mantienen hasta una nueva instrucción.
- **Vocabulario de tempo y rubato:** durante el desarrollo se revisaron las expresiones textuales reconocidas, los retornos a tempi anteriores y el tratamiento del rubato. El rubato se modela como variación temporal hasta una nueva indicación explícita de tempo; los cambios complejos y las equivalencias metronómicas siguen requiriendo validación.

<a id="es-2-procesamiento-musicxml-tiempo-y-estructura-de-la-partitura"></a>
#### 2. Procesamiento MusicXML, tiempo y estructura de la partitura

- **Formatos MusicXML:** se localizan recursivamente archivos `.xml`, `.musicxml` y `.mxl`. El lector MXL actualizado consulta `META-INF/container.xml` y el atributo `full-path` del `rootfile`, sin presuponer un nombre fijo para el XML interior. El módulo de renderizado de píxeles también cuenta con una ruta de lectura de archivos comprimidos; falta validar todos los casos de principio a fin y en distintos sistemas.
- **Duraciones de notas y silencios:** se revisó el tratamiento de `<duration>`, `<type>`, puntillos y grupos irregulares para evitar aplicar dos veces los factores temporales. Las pruebas sintéticas incluyeron de cero a tres puntillos. Quedan pruebas específicas para silencios de compás completo en métricas irregulares y cambios de `<divisions>`.
- **Reutilización de vocabularios textuales:** antes de analizar otra partitura se restablece la posición de lectura de los archivos de vocabulario abiertos, evitando lecturas vacías en archivos posteriores del corpus.
- **Eventos `<forward>` y barras de compás:** `<forward>` desplaza la posición temporal y **no es, por sí solo, un signo de repetición**. Las barras de compás son límites estructurales compartidos por los pentagramas. Se retiraron propuestas de rediseño no justificadas; continúa en revisión una corrección localizada para asociar las barras con su compás real cuando una voz omite compases.
- **Validación según MusicXML:** las correcciones de interpretación deben sustentarse en una definición explícita de [MusicXML 4.0](https://www.w3.org/2021/06/musicxml40/musicxml-reference/), un caso de entrada que reproduzca el error y una prueba de regresión. Los casos aún no resueltos no se presentan como correcciones terminadas.

<a id="es-3-procesamiento-del-corpus-análisis-estadístico-y-csv"></a>
#### 3. Procesamiento del corpus, análisis estadístico y CSV

- **Selección de archivos y reporte de errores:** la búsqueda recursiva incluye las tres extensiones MusicXML. Una partitura que no pueda analizarse se excluye de los resultados y se contabiliza como **no procesada** sin detener el lote. El CSV registra los archivos procesados y no procesados. El análisis se ejecuta en un hilo de trabajo; un corpus vacío o sin resultados válidos genera una notificación específica sin PCA ni exportación CSV.
- **Orden de presentación de PCA:** la decisión para el CSV es ordenar por PC1 **ascendente** (`reverse=False`). Se trata de una decisión de presentación independiente del significado de la columna `PCA ranking`; no debe invertirse durante una limpieza de código.
- **Niveles de dificultad configurables:** el control **Maximum Difficulty Levels** tiene valor predeterminado **3**, en lugar de asumir cinco niveles fijos.
- **Objetivo del árbol de regresión:** el flujo previsto utiliza el mapeo de dificultad definido por el usuario, no el PC1 continuo como objetivo. Las predicciones del árbol pueden ser continuas y no deben convertirse silenciosamente a enteros. **Es necesario comprobar el objetivo, el orden del mapeo/entrenamiento y las salidas CSV/gráficas en los módulos efectivamente integrados**.
- **Metadatos CSV:** se conservan la ruta del corpus, el instrumento, el tactus, la versión y la fecha, además de las cargas y la varianza explicada del PCA. Se incluyen los recuentos de archivos procesados y no procesados. Los diagnósticos opcionales del árbol se interpretan a partir de las salidas generadas.
- **Interpretación de `Zscore`:** en el flujo revisado almacena la coordenada de PC1 orientada, **no una puntuación z estandarizada por separado**. El nombre heredado no debe interpretarse literalmente.

<a id="es-4-graphical-interface-redesign"></a>
#### 4. Rediseño de la interfaz gráfica

La interfaz bilingüe Tkinter proporciona un contrato de retorno de 13 valores en `gui()`. El flujo integrado de escritorio incluye los siguientes controles y notificaciones:

| Área | Interfaz v0.09 Open Beta |
| --- | --- |
| Corpus y análisis | Carpeta, instrumento/parte (`piano`), tempo predeterminado (60 BPM), tactus (1–3), nivel máximo de dificultad (3 por defecto), modo de ritmo y alturas y árbol de regresión opcional. |
| Diseño de página | Dimensiones estandarizadas u originales de MusicXML, con respaldo en las dimensiones seleccionadas cuando las originales no están disponibles o son inválidas. |
| Formato | Carta estadounidense (predeterminado), A4, Music, Legal, A3 o dimensiones personalizadas en milímetros. |
| Altura de pentagrama y DPI | 7 mm y 150 DPI por defecto; resoluciones admitidas: 100, 150, 200 y 300 DPI. |
| Progreso | Ventana responsiva con logotipo, tiempo transcurrido, etapa, recuentos y porcentaje; el análisis se ejecuta en un hilo de trabajo y Tk permanece en el hilo principal. |
| Finalización | Notificación de éxito tras guardar; aviso bilingüe específico para corpus vacíos o sin resultados válidos. |

La ventana de progreso no ofrece cancelación cooperativa. El comportamiento real del desplazamiento con dos dedos en macOS no se ha verificado independientemente.

<a id="es-5-estado-de-integración-y-pruebas-de-la-versión"></a>
#### 5. Estado de integración y pruebas de la versión

| Elemento | Estado de validación |
| --- | --- |
| Pruebas automatizadas | 231 pruebas superadas, según la confirmación en el entorno de referencia. |
| Procesamiento de corpus | Nueve partituras de referencia; pruebas adicionales con corpus mixto, totalmente inválido y vacío. |
| Ink Amount | Nueve partituras evaluadas con cinco configuraciones de grabado/rasterización (45 combinaciones). |
| Integridad del paquete | Wheel `0.9.0b0`, 21 módulos Python, nueve recursos, sin ejecutables externos; 30 archivos coincidentes byte a byte con sus fuentes. Instalación temporal, importaciones y resolución de recursos satisfactorias. |
| Aplicación de escritorio | Construcción PyInstaller para macOS ARM64; extensión nativa `resvg_py` y datos de Verovio incluidos. Nueve partituras procesadas, ninguna fallida; los 45 valores de indicadores y los resultados PCA/dificultad coincidieron con la ejecución desde fuentes a la precisión del CSV. |
| Verificación pendiente | Ejecución integral desde el wheel instalado, otras máquinas y sistemas operativos, Python 3.12/3.13, más casos MusicXML y corpus CIPI aplazado. |

**Open Beta** designa una versión disponible para evaluación, no una validación exhaustiva de todas las partituras, exportadores o plataformas.

<a id="es-descripción-general"></a>
### Descripción general

La legibilidad musical se relaciona con la facilidad con la que un músico decodifica y organiza la información presente en una partitura. RIM integra dimensiones notacionales, informativas, visuales y temporales.

PyRIM se diseñó para la **investigación comparativa con colecciones de partituras**. Entre sus usos posibles se encuentran:

- Comparar la complejidad notacional de piezas de un repertorio pedagógico.
- Examinar la influencia del nivel de tactus supuesto sobre los indicadores.
- Estudiar las relaciones entre la complejidad obtenida de la notación y valoraciones independientes de dificultad de lectura o ejecución.
- Producir indicadores reproducibles y examinables antes de realizar análisis estadísticos en otras herramientas.

El modelo de investigación y su validación científica son distintos de las rutinas de PCA y árboles de decisión del software. Un árbol entrenado para reproducir un ordenamiento calculado por PyRIM **no demuestra por sí mismo** validez predictiva externa frente a valoraciones de músicos.

<a id="es-los-cinco-indicadores-de-rim"></a>
### Los cinco indicadores de RIM

| Indicador | Qué representa | Aspectos de implementación |
| --- | --- | --- |
| **MRU — Metric Reading Unit** (*ULM — Unidad de Lectura Musical*) | Número de unidades métricas en que se divide la partitura según el nivel de lectura/tactus. | Se deriva de la métrica, la duración y el nivel de tactus seleccionado. |
| **Ink Amount** | Densidad visual de la notación grabada. | Se rasteriza la partitura y se expresa el área de tinta ponderada en mm² por ULM. |
| **Fifths** | Carga de alteraciones de la armadura. | Promedio del **valor absoluto** de sostenidos/bemoles de las armaduras vigentes, ponderado por compases; no equivale al número de alteraciones cromáticas locales. |
| **Bits per MRU** | Carga de información ponderada de las clases notacionales codificadas. | Integra distribuciones progresivas, contenido de información, entropía y pesos de clases notacionales; emplea normalización 1/N. |
| **Free Energy** | Carga informativa bajo condiciones temporales de lectura. | Usa las duraciones de referencia y real de MRU y un parámetro temporal dependiente del tactus; con carga fija, un tempo más rápido aumenta Free Energy. |

**Operacionalización de Ink Amount.** Para una partitura con $N_{\mathrm{MRU}}$ unidades de lectura, $P$ páginas y $n_p$ píxeles en la página $p$:

$$
IA=\frac{1}{N_{\mathrm{MRU}}}\left(\frac{25.4}{DPI}\right)^2\sum_{p=1}^{P}\sum_{i=1}^{n_p}\left(1-\frac{G_{p,i}}{255}\right)
$$

$G_{p,i}=0.299R+0.587G+0.114B$ es la intensidad ponderada en escala de grises sobre fondo blanco. El resultado se expresa en mm²/ULM. La conversión a superficie física reduce la dependencia de la resolución, pero no elimina la dependencia de la configuración del grabado. Documenta el diseño y dimensiones de página, la altura del pentagrama y DPI por separado; la estructura del CSV no cambia.

<a id="es-niveles-de-tactus"></a>
#### Niveles de tactus

La GUI ofrece tres posibilidades:

| Nivel en GUI | Modelo de lectura | Tiempo de referencia para Free Energy |
| --- | --- | --- |
| **1 — Pulse / Beginners** | MRU a nivel de pulso | 2 000 ms |
| **2 — Accents / Intermediate** | MRU agrupadas por acentos | 1 360 ms |
| **3 — Whole measure / Advanced** | MRU de compás completo | 780 ms |

Estos tiempos son **parámetros de la implementación**, no tiempos de ejecución medidos en un intérprete concreto. El cálculo de `src/pyrim/app.py` es:

```text
Free Energy = Bits per MRU × (reference MRU duration / reference reading time)
                          × (reference MRU duration / actual MRU duration)
```

La duración de referencia de MRU se calcula a negra = 60 BPM (1 000 ms). La duración media real de MRU refleja el tempo estimado de la partitura. **Bits per MRU utiliza 1/N para promediar cantidades progresivas de información, no como su definición completa.**

Los niveles segundo y tercero pueden generar particiones muy diferentes de una misma partitura. El nivel elegido debe documentarse al publicar resultados.

<a id="es-funciones-y-formatos-de-entrada"></a>
### Funciones y formatos de entrada

- **Procesamiento por lotes** de una carpeta y sus subcarpetas.
- Descubrimiento de archivos `.xml`, `.musicxml` y `.mxl`, incluido el tratamiento del contenedor comprimido MusicXML.
- Extracción de **19 clases de notación** de MusicXML.
- Segmentación en MRU y cálculo de los cinco indicadores.
- Selección de instrumento/parte, útil en partituras con varias partes.
- Grabado mediante **Verovio** y rasterización mediante la biblioteca **resvg_py** para estimar Ink Amount.
- **Escalamiento robusto y PCA de un componente** para ordenar las partituras de manera relativa.
- Árbol de regresión opcional y un número máximo de niveles de dificultad configurable como objetivo previsto; la integración del objetivo debe confirmarse en el código publicado.
- Reports CSV con encabezados en inglés o español, metadatos del corpus, cargas del PCA y varianza explicada.
- **GUI de escritorio con Tkinter**; actualmente no existe interfaz de argumentos por línea de comandos.

**Compatibilidad:** `.xml` y `.musicxml` sin compresión son las entradas más directas. El flujo `.mxl` revisado consulta `META-INF/container.xml`, obtiene la partitura mediante `rootfile` y su `full-path`, e incluye una ruta de lectura de archivos comprimidos en el módulo de píxeles. Continúa pendiente validar su funcionamiento completo con distintos exportadores y sistemas operativos. Ante un fallo MXL, exportar MusicXML sin comprimir es una alternativa diagnóstica razonable.

MusicXML exportado por **MuseScore** es la referencia principal de desarrollo. Las partituras procedentes de otros programas de notación pueden requerir comprobaciones de disposición, elementos ocultos, nombres de instrumento y elementos de dirección.

<a id="es-requisitos-e-instalación"></a>
### Requisitos e instalación

<a id="es-1-requisitos-previos"></a>
#### 1. Requisitos previos

- **Python 3.12 o superior**. El entorno de referencia utiliza Python 3.14.6, macOS 14.5 y Apple Silicon (ARM64). Los metadatos de las dependencias admiten Python 3.12 y 3.13; quedan pendientes las pruebas funcionales con estas versiones.
- **Tkinter / Tcl/Tk**, disponible mediante la distribución de Python o el sistema operativo, y un entorno gráfico de escritorio funcional.
- **resvg_py**, dependencia Python con extensión nativa de rasterización; no requiere un ejecutable resvg independiente.

`pyproject.toml` declara siete dependencias directas: NumPy, pandas, Matplotlib, scikit-learn, Pillow, Verovio y resvg_py. `requirements.txt` fija 19 dependencias de ejecución y transitivas del entorno de referencia validado; no constituye un archivo de bloqueo universal multiplataforma.

<a id="es-2-clonar-el-repositorio-y-crear-un-entorno-virtual"></a>
#### 2. Clonar el repositorio y crear un entorno virtual

**macOS / Linux**

```bash
git clone https://github.com/patricio1979/pyrim.git
cd pyrim
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/patricio1979/pyrim.git
cd pyrim
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Utiliza Python 3.12 o superior al crear el entorno. Si PowerShell impide activarlo, utiliza directamente el `python.exe` del entorno virtual.

Para reproducir las versiones de referencia en un entorno nuevo compatible, utiliza los siguientes comandos en lugar de la instalación editable ordinaria:

```bash
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m pip check
```

<a id="es-3-comprobar-la-gui-y-las-dependencias-de-renderizado"></a>
#### 3. Comprobar la GUI y las dependencias de renderizado

```bash
python -m tkinter
python -m pip check
python -c "import verovio, resvg_py; print('Rendering imports OK')"
```

Verovio y resvg_py se instalan como dependencias Python. Se requieren distribuciones nativas compatibles con el sistema de destino. Las versiones de referencia son Verovio 6.2.1 y resvg_py 0.5.0. No se requiere descargar un renderizador independiente ni modificar permisos de ejecución.

<a id="es-guía-de-inicio"></a>
### Guía de inicio

<a id="es-1-preparar-una-carpeta-de-corpus"></a>
#### 1. Preparar una carpeta de corpus

Crea una carpeta con al menos dos partituras MusicXML válidas sin comprimir; para comparar mediante PCA son preferibles colecciones mayores:

```text
my_corpus/
├── piece_01.musicxml
├── piece_02.musicxml
└── subfolder/
    └── piece_03.xml
```

Las subcarpetas se examinan recursivamente. Comprueba que la información de instrumento y parte esté codificada de manera consistente.

<a id="es-2-iniciar-pyrim"></a>
#### 2. Iniciar PyRIM

Desde el repositorio clonado, con el entorno virtual activado:

```bash
python run_pyrim.py
```

<a id="es-3-configure-the-gui"></a>
#### 3. Configurar la GUI

Los nombres de los controles se indican en inglés como referencia; la interfaz dispone de español e inglés.

1. Selecciona el idioma mediante las banderas.
2. Pulsa **Load** y selecciona la carpeta del corpus.
3. Introduce **Instrument / MusicXML part** (predeterminado `piano`).
4. Define **Default Tempo (1/4, BPM)** (predeterminado 60 BPM).
5. Selecciona el tactus 1, 2 o 3.
6. Define **Maximum Difficulty Levels** (predeterminado 3, intervalo 1–999).
7. Opcionalmente activa **Only evaluate Rhythm and Pitch classes**. Limita las clases de información, no desactiva los demás indicadores.
8. Opcionalmente activa **Generate Regression Tree**.
9. Configura el diseño de página (estandarizado u original), formato, altura de pentagrama y DPI. Los valores de referencia son Carta estadounidense estandarizada (215.9 × 279.4 mm), 7 mm y 150 DPI.
10. Pulsa **Process**. La ventana de progreso muestra tiempo transcurrido, etapa y recuentos. Selecciona el destino del CSV cuando se solicite; el aviso de éxito muestra su ubicación.

El formulario permite desplazarse por los parámetros. Cerrar el formulario antes de procesar cancela la operación. Un corpus vacío o sin partituras válidas genera un aviso sin exportar CSV. La duración depende del tamaño y complejidad del corpus y de la rasterización. Se requiere un entorno gráfico de escritorio.

<a id="es-4-revisar-los-resultados"></a>
#### 4. Revisar los resultados

Abre el CSV en una hoja de cálculo o impórtalo en Python/R teniendo en cuenta las **secciones de metadatos que preceden a la tabla principal**. Conserva el CSV original para auditoría y documenta la versión de software y la configuración del corpus con las estadísticas derivadas.

<a id="es-understanding-the-results"></a>
### Interpretación de los resultados

<a id="es-csv-report-structure"></a>
#### Estructura del reporte CSV

El archivo contiene secciones de metadatos antes de la tabla principal:

1. **RIM Metadata:** carpeta del corpus, instrumento, tactus, versión, fecha y recuentos de archivos procesados y no procesados.
2. **PCA Metadata:** cargas de PC1 (MRU, Ink Amount, Fifths, Bits per MRU, Free Energy) y varianza explicada.
3. **Tabla principal:** una fila por partitura procesada correctamente.

Columnas del reporte (se indican los nombres ingleses como referencia):

| Columna | Interpretación |
| --- | --- |
| `File name` / `Title` | Identificador de archivo y título de la partitura. |
| `MRU` | Número de unidades de lectura musical. |
| `Ink Amount` | Área de tinta ponderada en mm²/ULM. |
| `Fifths` | Carga absoluta de alteraciones de armadura, ponderada por compás. |
| `Bits per MRU` | Indicador ponderado de información. |
| `Free Energy` | Indicador de información dependiente del tempo y tactus. |
| `PCA ranking` | Orden relativo al corpus; rango 1 corresponde al PC1 orientado más alto. |
| `Zscore` | Proyección PC1, no puntuación z estandarizada de manera independiente. |
| `difficulty levels` | Nivel relativo al corpus con máximo definido por el usuario. |

Los diagnósticos opcionales del árbol se mantienen separados de la tabla fija de diez columnas. Los parámetros de renderizado no se agregan a los metadatos CSV: documéntalos por separado.

**Importante:** el PCA se ajusta por separado a cada corpus. Agregar o retirar partituras puede modificar las cargas, la varianza, las coordenadas y el ranking.

<a id="es-pca-operationalization"></a>
#### Operacionalización del PCA

Los cinco indicadores de cada partitura procesada forman una matriz numérica. La implementación:

1. Escala las variables mediante `RobustScaler` (mediana y rango intercuartílico).
2. Ajusta `PCA(n_components=1)` a la matriz escalada.
3. Orienta PC1 para que la suma de las cargas sea no negativa.
4. Construye el ranking relativo al corpus. El CSV se ordena por PC1 ascendente (`reverse=False`), independientemente del significado del ranking.
5. Reporta las cargas y el porcentaje de varianza explicada.

El PCA es una combinación derivada de los datos, no una fórmula de pesos fijos. Las cargas individuales pueden ser negativas incluso después de orientar el componente.

<a id="es-optional-regression-tree-and-maximum-difficulty-levels"></a>
#### Árbol de regresión opcional y nivel máximo de dificultad

El control **Maximum Difficulty Levels** establece el máximo de niveles relativos al corpus (3 por defecto). El diseño del árbol utiliza los cinco indicadores como predictores y contempla los niveles de dificultad derivados del PCA como objetivo. Las predicciones pueden ser continuas; no deben interpretarse automáticamente como categorías enteras.

La correspondencia exacta del objetivo y los diagnósticos del árbol debe verificarse en el módulo integrado antes de afirmar su validación completa. La prueba de equivalencia de la aplicación independiente se realizó con el árbol desactivado.

> **Advertencia:** el ajuste a etiquetas derivadas del propio corpus RIM/PCA no constituye una validación externa de dificultad pedagógica o interpretativa. Se necesitan criterios independientes.

<a id="es-método-y-flujo-de-procesamiento"></a>
### Método y flujo de procesamiento

```text
Seleccionar carpeta / instrumento / tactus / BPM predeterminado
                         │
                         ▼
Buscar recursivamente archivos .xml / .musicxml / .mxl
                         │
                         ▼
Interpretar MusicXML y seleccionar la parte (gatherElts)
                         │
                         ▼
Extraer clases de notación y distribuciones (organize)
                         │
                         ▼
Construir unidades de lectura musical (mru)
                         │
             ├──► Indicador de armadura (histoFifths)
                         │
             ├──► Indicadores de información (his_to_prob, entropies_normalized)
                         │
             └──► Grabar y rasterizar (Verovio → resvg_py → área física de tinta ponderada)
                         │
                         ▼
Calcular los cinco indicadores por partitura
                         │
                         ▼
Escalamiento robusto + ordenamiento PC1 (build_complexity_index)
                         │
             ├──► Árbol de regresión opcional (build_regression_tree)
                         │
                         ▼
Mapear/registrar niveles relativos y guardar CSV (save_results_to_csv)
```

En la representación de eventos subyacente, una observación de una clase notacional se asocia con un identificador de evento, valor, índice de compás y posición MRU. El analizador preserva el orden de los eventos MusicXML sin convertir el documento en un JSON que pueda alterar la secuencia.

<a id="es-clases-de-notación"></a>
### Clases de notación

Las **19 clases** extraídas son distintas de los **cinco indicadores RIM**; constituyen los datos de base para el indicador de información.

| Clase | Descripción operacional |
| --- | --- |
| Rhythm duration | Duración notada, incluidos tipo de figura, grupos irregulares y puntillos. |
| Pitch | Altura derivada de nota diatónica, alteración y octava. |
| Rhythm interval | Diferencia entre duraciones sucesivas en la secuencia de análisis. |
| Pitch interval | Diferencia entre alturas sucesivas en la secuencia de análisis. |
| Accidentals | Alteraciones explícitas y expresiones textuales de alteración reconocidas. |
| Dynamics | Signos dinámicos y textos dinámicos reconocidos. |
| Clefs | Declaraciones de clave y persistencia hasta una nueva clave. |
| Rests | Presencia y distribución de silencios notados. |
| Dots | Puntillos de aumentación; su cantidad también interviene en la duración rítmica. |
| Ties | Presencia de ligaduras de prolongación. |
| Slurs | Presencia de ligaduras de expresión. |
| Wedges | Horquillas de crescendo/decrescendo. |
| Agogic / expression | Expresiones y términos agógicos reconocidos. |
| Articulations | Símbolos de articulación y atributos codificados. |
| Ornaments | Símbolos y atributos de ornamentación. |
| Barlines | Barras de compás y marcas estructurales relacionadas. |
| Repetition signs | Signos de repetición y textos reconocidos. |
| Octave signs | Tramos de cambio de octava. |
| Fermatas | Signos de calderón y atributos codificados. |

La información semejante a un encabezado —sobre todo **indicación de compás**, **armadura** y **tempo/carácter**— requiere tratamiento especial: condiciona eventos posteriores o la construcción de MRU, en vez de funcionar como una clase independiente más. La armadura alimenta `Fifths`; las indicaciones de tempo y carácter afectan los indicadores temporales.

Los intervalos rítmicos y de altura siguen el orden de eventos de la representación MusicXML. Esto no supone reconstruir todas las simultaneidades ni todas las relaciones perceptivas entre voces de partituras polifónicas.

<a id="es-preparación-de-un-corpus-fiable"></a>
### Preparación de un corpus fiable

Los resultados dependen de la calidad de la codificación de las partituras. Antes de un estudio comparativo:

1. **Seleccionar material comparable.** Registrar repertorio, edición/programa de exportación, instrumentación y criterios de inclusión.
2. **Comprobar que la notación esté completa.** No eliminar silencios solo por razones visuales; conservar compás, cambios relevantes de tempo, ligaduras y elementos de dirección.
3. **Revisar objetos ocultos.** Distintos programas pueden omitirlos, desplazarlos o codificarlos de otra forma en MusicXML.
4. **Comprobar partes y voces.** En material multipartita, verificar que se seleccione el instrumento esperado. PyRIM utiliza cuatro espacios internos de voz por pentagrama (1–4, 5–8, 9–12, etc.): es una convención del proyecto, **no** una obligación de [MusicXML `<voice>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/voice/).
5. **Revisar instrucciones textuales.** El programa utiliza vocabularios editables en `src/pyrim/resources/thesauri/` para reconocer clases de indicaciones.
6. **Analizar primero un corpus piloto pequeño**, especialmente al cambiar de software de notación o configuración de exportación.
7. **Mantener constantes los parámetros** y conservar los MusicXML de origen junto con el CSV generado.

<a id="es-vocabularios-textuales-editables"></a>
#### Vocabularios textuales editables

El repositorio incluye definiciones como:

```text
src/pyrim/resources/thesauri/
├── thesaurusAccidentals.txt
├── thesaurusDynamics.txt
├── thesaurusExpression.txt
├── thesaurusRepetition.txt
├── thesaurusCharacter.json
└── thesaurusTempo.json
```

Si una partitura utiliza una expresión no recogida en su vocabulario, la información puede quedar sin clasificar. Revisa y actualiza las definiciones **antes** de analizar el corpus y conserva copia de cualquier modificación para garantizar reproducibilidad.

En determinados pasos de análisis se normalizan abreviaturas de estos vocabularios (por ejemplo, `D.C.` puede compararse como `dc`). Comprueba este comportamiento al añadir entradas.

<a id="es-agrupación-de-acentos-en-compases-irregulares"></a>
#### Agrupación de acentos en compases irregulares

La implementación histórica admite una indicación textual oculta que redefine los grupos de acentos. Un texto unido a la primera nota del compás correspondiente puede comenzar con `a` seguido de valores rítmicos, por ejemplo:

```text
a 4 4. 4
```

Representa negra + negra con puntillo + negra para un compás de 7/8. En análisis de investigación, el tratamiento exacto debe comprobarse en el `mru.py` actual; la agrupación predeterminada puede ser diferente del barrado del editor.

<a id="es-limitaciones-conocidas-y-solución-de-problemas"></a>
### Limitaciones conocidas y solución de problemas

| Incidencia | Orientación práctica |
| --- | --- |
| **Un `.mxl` comprimido provoca errores de análisis o renderizado** | Los módulos actuales incluyen tratamiento del contenedor MXL tanto en el analizador como en el lector de píxeles. Comprueba los módulos instalados, la ruta `rootfile` y el renderizador; utiliza MusicXML sin comprimir para diagnosticar. |
| **Fallo de importación del renderizador** | Comprueba `python -m pip check`, las importaciones de `verovio` y `resvg_py` y la compatibilidad nativa con el sistema y CPU. |
| **No se abre Tkinter** | Comprueba que Python incluya Tk y que exista una sesión de escritorio. Ejecuta `python -m tkinter`. |
| **No se encuentra la parte o se analiza otro instrumento** | Revisa `<part-list>`, `<part-name>`, `<instrument-name>` e identificadores de parte; comprueba que análisis y renderizado seleccionen la misma parte. |
| **BPM o compás ausente/incorrecto** | Comprueba las indicaciones metronómicas y métricas exportadas; utiliza un BPM predeterminado documentado. |
| **No se reconocen textos** | Revisa el vocabulario correspondiente y la categoría en que se codificó la indicación. |
| **Cambian los resultados al agregar una pieza** | Es esperable porque el PCA se ajusta al corpus. Compara dentro de un corpus común o define una calibración externa. |
| **El CSV no se abre como tabla única** | Contiene deliberadamente metadatos previos; identifica el encabezado de la tabla principal al importarlo. |
| **Corpus pequeño u homogéneo** | El PCA puede ser inestable, degenerado o poco informativo; examina cargas y varianza explicada. |

**Hallazgos adicionales de la revisión de código v0.09 (no todos corregidos en la versión examinada):**

- La revisión histórica identificó variables gráficas sin inicializar en notas sin `default-x` ni `default-y`; comprobar este caso mediante pruebas específicas.
- Algunos casos de `<forward>` pueden fallar al inicio del compás o reutilizar una duración rítmica equivocada. Un `<forward>` sin notación de repetición no debe interpretarse automáticamente como repetición de compás.
- Las barras deben asociarse con **el identificador del compás correspondiente**, no con la posición en una lista filtrada de compases por voz. La barra es un límite compartido; no se aprobó un rediseño global de su representación.
- `<measure-repeat>` y `<beat-repeat>` deben comprobarse bajo `<measure-style>`, sin inferirlos a partir de un `<forward>` no relacionado.
- Los cambios de `<divisions>`, silencios de compás completo en métricas irregulares y ausencia de la primera indicación de compás necesitan pruebas específicas.
- Los errores por archivo se aíslan y contabilizan; un corpus sin partituras procesadas correctamente no pasa al PCA. Queda pendiente ampliar las pruebas de fallos.
- El objetivo exacto del árbol y los detalles de exportación siguen siendo prioridades de verificación; el CSV se presenta en orden ascendente de PC1.

Definiciones relevantes: [MusicXML 4.0 `<duration>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/duration/), [`<forward>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/forward/), [`<barline>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/barline/), [`<voice>`](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/voice/).

Otras limitaciones históricas que deben comprobarse incluyen:

- Asociación de `<direction>` y `<dynamics>` con una posición y una voz.
- Representación de silencios suprimidos (`<forward>`), repetición de compases, anacrusas y numeración irregular de compases.
- Silencios de múltiples compases y determinadas equivalencias metronómicas.
- Cambios de octava e indicaciones asociadas a silencios.
- Dependencia de Ink Amount respecto de la configuración del grabado y renderizado.
- Orden de intervalos entre notas para acordes y texturas polifónicas.

Son **prioridades de verificación** y no afirmaciones de que todos los archivos MuseScore o todos los casos MusicXML presenten los problemas descritos.

<a id="es-estructura-del-proyecto"></a>
### Estructura del proyecto

```text
pyrim/
├── run_pyrim.py               # Punto de entrada
├── pyproject.toml             # Configuración del paquete
├── requirements.txt           # Entorno de referencia fijado
├── installer.py               # Construcción con PyInstaller
├── src/pyrim/
│   ├── app.py                 # Orquestación de la aplicación
│   ├── core/                  # MusicXML, notación, MRU
│   ├── indicators/            # Información y quintas
│   ├── analysis/              # PCA y árbol de regresión
│   ├── io/                    # CSV y renderizado de píxeles
│   ├── gui/                   # Interfaz y controlador de progreso
│   └── resources/             # Rutas y recursos del paquete
│       ├── images/            # Imágenes e iconos
│       └── thesauri/          # Vocabularios textuales
├── tests/                     # Pruebas automatizadas
│   └── musicXML/              # Nueve partituras de referencia
├── docs/                      # Material complementario
├── LICENCE_MIT                # Licencia MIT
└── README.md
```

El lanzador delega en `pyrim.app.main()`. Los recursos acompañan al paquete. `pyproject.toml` es la configuración principal del paquete.

#### Construcción y pruebas

Instala las herramientas opcionales de distribución y construye en el sistema operativo de destino:

```bash
python -m pip install -e ".[distribution]"
python installer.py
```

El script localiza los recursos de Verovio mediante el módulo instalado e incorpora la dependencia nativa `resvg_py`. Genera una distribución onedir bajo `dist/`; en macOS produce `PyRIM.app`. En el entorno de referencia actual solo se ha validado la aplicación macOS ARM64.

Ejecuta las pruebas unitarias desde la raíz del repositorio:

```bash
python -m unittest discover -s tests -v
python -m pip check
```

Construye un wheel interno para inspeccionar el paquete:

```bash
python -m pip wheel . --no-deps --wheel-dir dist/
```

El wheel `py3-none-any` contiene 21 módulos Python y nueve recursos, sin ejecutables externos. Las dependencias nativas se instalan por separado para la plataforma de destino. La instalación temporal no editable superó importaciones y resolución de recursos; falta comprobar el análisis integral desde esa instalación. Antes de reconstruir, elimina los residuos de setuptools en `build/lib/` si existen, para evitar empaquetar archivos obsoletos.

<a id="es-plan-de-desarrollo"></a>
### Plan de desarrollo

Estos elementos son **mejoras previstas**, no funciones garantizadas en la versión actual:

- [ ] Validar de principio a fin la extracción y el grabado de `.mxl` en diferentes variantes de archivo y sistemas operativos.
- [ ] Ampliar las 231 pruebas automatizadas y el corpus de referencia de nueve partituras; validar otros sistemas y arquitecturas.
- [ ] Verificar el objetivo del mapeo de dificultad y las predicciones continuas del árbol integrado; ofrecer visualización exportable y archivo de modelo.
- [ ] Mejorar la asociación entre instrucciones y voces, anacrusas, silencios de varios compases y equivalencias metronómicas complejas.
- [ ] Ampliar el tactus con niveles menores que el pulso y patrones de acentuación más flexibles.
- [ ] Establecer procedimientos documentados de **validación externa** frente a criterios independientes de dificultad.
- [ ] Considerar importadores de ABC, Humdrum, GUIDO, MNX y MIDI; mientras tanto, convertir estos formatos a MusicXML mediante herramientas validadas por separado.

<a id="es-hitos-históricos-seleccionados"></a>
#### Hitos históricos seleccionados

- **v0.09 beta_open (versión documentada):** normalización científica y modelo temporal revisados, mantenimiento del análisis MusicXML/MXL, aislamiento de errores y recuentos por archivo, rediseño de GUI, niveles configurables, estructura modular, corrección de Ink Amount, 231 pruebas automatizadas, área física de tinta, progreso concurrente, validación del wheel y de la aplicación macOS ARM64. Véanse las notas detalladas.
- **v0.08 beta_open:** búsqueda recursiva de corpus, lectura de archivos `.mxl` en el analizador principal, PCA de cinco indicadores, árbol opcional y metadatos bilingües; compatibilidad multiplataforma todavía parcial.
- **v0.06 closed beta:** refactorización y mejoras de funciones genéricas.
- **v0.05 pre-beta:** refinamiento del tactus por acentos, procesamiento de `<forward>`, correcciones de MRU y barras de compás.
- **v0.04:** correcciones de tactus por compás completo, indicaciones de compás y barras finales; incorporación de un archivo de estilos.
- **v0.03:** correcciones de duración rítmica y cambios en normalización del indicador de información.
- **v0.02:** ajustes de asignación MRU, histogramas y coincidencia de textos.
- **v0.01:** adaptación inicial de JavaScript a Python.

Para el historial exacto de cada cambio, consulta los [commits del repositorio](https://github.com/patricio1979/pyrim/commits/main/).

<a id="es-investigación-y-citas"></a>
### Investigación y citas

<a id="es-fundamentos-científicos"></a>
#### Fundamentos científicos

La investigación RIM/ÍLeMus se desarrolló en el doctorado de **Patricio Federico Calatayud** en la UNAM y en colaboración con Pablo Padilla Longoria, María del Mar Galera-Núñez y Gabriela Pérez-Acosta.

1. **Tesis doctoral (publicada en español)**<br>
   Calatayud, P. F. (2024). *El ÍleMus (Índice de Legibilidad Musical): un nuevo modelo cognitivo matemático para la medición de la legibilidad en música escrita* [Tesis doctoral, Universidad Nacional Autónoma de México]. [Repositorio UNAM](https://repositorio.unam.mx/contenidos/3712922).

2. **Modelo teórico RIM (publicado en inglés, JMTE)**<br>
   Calatayud, P. F., Padilla Longoria, P., Galera-Núñez, M. del M., & Pérez-Acosta, G. (2025). *Towards a Readability Index for Music: A cognitive-based theoretical approach to complexity in written music.* *Journal of Music, Technology & Education, 16*(3), 247–269. [https://doi.org/10.1386/jmte_00066_1](https://doi.org/10.1386/jmte_00066_1). *(El volumen corresponde a 2023; el artículo se publicó en línea en 2025.)*

3. **Complejidad intrínseca de las clases notacionales**<br>
   Calatayud, P. F., Padilla Longoria, P., Galera-Núñez, M. del M., & Pérez Acosta, G. (2025). Un indicador para evaluar la Complejidad Intrínseca en notación musical de la Práctica Común. *Epistemus, 13*(1), e081. [https://doi.org/10.24215/18530494e081](https://doi.org/10.24215/18530494e081).

4. **Ordenamientos de dificultad en estudios de flauta**<br>
   Calatayud, P. F., Padilla-Longoria, P., Galera-Núñez, M. del M., & Pérez-Acosta, G. (2026). Legibilidad musical y aprendizaje computacional: comparación de ordenamientos de dificultad en música escrita para los niveles de estudios en flauta transversa. *FIGURAS Revista Académica de Investigación, 7*(2), 8–33. [https://doi.org/10.22201/fesa.26832917e.2026.7.2.463](https://doi.org/10.22201/fesa.26832917e.2026.7.2.463).

<a id="es-cómo-citar-el-software"></a>
#### Cómo citar el software

Al utilizar PyRIM en una publicación, cita **el repositorio y la versión o commit exactos**, además de los artículos metodológicos pertinentes. Registra corpus, instrumento, nivel de tactus, BPM predeterminado, aplicación de grabado y cualquier modificación a los vocabularios.

Referencia mínima sugerida (adaptable al estilo de la revista):

> Calatayud, P. F. (2026). *pyRIM: A Python implementation of the Readability Index for Music* [Computer software; `v0.09 beta_open`, o commit exacto utilizado]. GitHub. https://github.com/patricio1979/pyrim

*Esta referencia es una recomendación de citación, no un DOI ni una versión archivada.*

<a id="es-contribuciones-y-licencia"></a>
### Contribuciones y licencia

Se reciben informes de problemas, ejemplos MusicXML reproducibles, correcciones documentales y solicitudes de integración. Para reportar un fallo incluye la versión/commit, sistema operativo, versión de Python, un MusicXML mínimo cuando sea posible compartirlo y el mensaje exacto de error.

Este software se distribuye bajo la **licencia MIT**. Consulta [`LICENCE_MIT`](LICENCE_MIT) para los términos legales aplicables. Los artículos y la tesis doctoral tienen **sus propias condiciones de publicación y reutilización**, independientes de la licencia del software.


---

**Select language / Selecciona el idioma:** [🇺🇸 English](#english) · [🇪🇸 Español](#espanol) · [↑ Top / Inicio](#top)
