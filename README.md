# MedClarify

**An offline, evidence-grounded medical documentation research assistant.**

![Status](https://img.shields.io/badge/status-local%20application-147D73)
![Python](https://img.shields.io/badge/Python-backend-3776AB)
![Ollama](https://img.shields.io/badge/LLM-Ollama-222222)
![SQLite](https://img.shields.io/badge/Retrieval-SQLite%20FTS5-003B57)
![OCR](https://img.shields.io/badge/OCR-Tesseract-2B6CB0)
![Languages](https://img.shields.io/badge/languages-English%20%7C%20Bengali%20%7C%20Hindi-147D73)
![Tests](https://img.shields.io/badge/backend%20tests-111%20passed-16803C)

MedClarify combines a small local language model, deterministic document processing, optical character recognition (OCR), and a lightweight medical reference search engine in a responsive chat interface. It explores how a privacy-conscious, on-device assistant can help extract and present information from **fictional medical documents** without relying on cloud inference services. The updated application provides automatic input-language detection, a response-language selector and local multilingual handling for supported short questions, alongside English medical document processing.

**Release:** Multilingual update · 1 December 2026 · English, Bengali (বাংলা) and Hindi (हिन्दी) question support.

**Evaluation snapshot:** 30 November 2026 notebook benchmarks; 1 December 2026 backend regression suite.

> **Important:** This is an educational research prototype, not a clinical tool or a validated medical device. Use fictional test documents only. It must not diagnose conditions, recommend or modify treatments, calculate doses, or be used for patient care. A qualified clinician must review any future patient-facing documentation workflow. The current application does not implement a complete clinician approval workflow.

## Contents

- [Project overview](#project-overview)
- [Current features](#current-features)
- [System architecture](#system-architecture)
- [Technology stack and models](#technology-stack-and-models)
- [Datasets and references](#datasets-and-references)
- [Data preparation and provenance](#data-preparation-and-provenance)
- [Project structure](#project-structure)
- [Setup and execution](#setup-and-execution)
- [Notebook pipeline](#notebook-pipeline)
- [Usage and testing](#usage-and-testing)
- [Evaluation results](#evaluation-results)
- [Safety and limitations](#safety-and-limitations)
- [Proposed development roadmap](#proposed-development-roadmap)
- [Credits and licensing](#credits-and-licensing)

## Project overview

Clinical documents frequently contain abbreviations, technical vocabulary, numerical results and compact instructions. MedClarify investigates an offline-first alternative to cloud-based document assistants. The long-term objective is to resolve clinical shorthand using context and rewrite discharge instructions in understandable language while preserving every source fact, dosage, unit, route, frequency, negation and uncertainty.

The present implementation is a **restricted, working research demonstration**, developed for the Small Language Models — Healthcare assignment. Rather than train on unreviewed examples or force a model to answer unsupported questions, this version uses deterministic extraction, local reference retrieval and guarded model inference. The original training pipeline is retained for future work.

### Assignment alignment

| Assignment objective | Present implementation |
| --- | --- |
| Context-aware clinical abbreviation resolution | Common-term glossary implemented; contextual disambiguation and formal MeDAL/Indian test evaluation remain proposed. |
| Discharge instruction simplification | Guarded English rewrites and controlled English–Bengali instruction templates; broader bilingual discharge rewriting and formal evaluation remain development objectives. |
| On-premise inference within 8 GB GPU memory | Local quantised model demonstrated on a 4 GB RTX 2050; measured peak-memory and CPU-throughput reporting still required. |
| Safe, evidence-preserving documentation | Source-based retrieval, numeric checks, refusal logic and OCR review implemented; broader clinical safety and clinician review pending. |

## Current features

| Capability | Implemented behaviour |
| --- | --- |
| Abbreviation expansion | Deterministic educational glossary of 22 terms, including CBC, ECG, EEG, Hb, WBC, ALT and AST. Not a contextual classifier. |
| Fictional document review | Extracts supported labeled values and metadata, lists abbreviations, retains source lines and flags unclear OCR table rows. |
| Source-line search | `Find: Hb` followed by a fictional document retrieves matching source lines. |
| Fictional report Q&A | Answers supported explicit fields such as sample ID, status and page count. Missing information is not invented. |
| Offline medical reference search | SQLite FTS5/BM25 retrieval from 13,881 indexed records with citation metadata. |
| Readable references | HTML-to-text conversion; introductory section for supported `What is ...?` questions, full stored text for `Explain ...`. RxNorm terms are not presented as full drug definitions. |
| Guarded language model | Local Ollama inference for a narrow set of fictional rewrites; unsupported outputs are rejected. |
| Image-to-text OCR | Local Tesseract, optional Pillow preprocessing, selectable page layout and editable unverified transcription. |
| Automatic routing | Recognizes clear short glossary/topic questions even when the UI remains in document mode. |
| Multilingual question handling | English, Bengali and Hindi short questions; automatic script detection, known query aliases, local glossary and configurable translation. |
| Response language | Independent English / বাংলা / हिन्दी selector; supported short answers use the selected language. |
| Source-grounded translation | Known source excerpts and controlled instruction templates, with local translation for other eligible requests; original English evidence retained when available. |
| Chat workspace | Responsive HTML/CSS/JS interface, dark/light appearance, session history, copy controls, language selector and local engine status. |
| Offline operation | No hosted inference API or API key needed during normal local use after assets are installed. External source links require internet if opened. |

## System architecture

```mermaid
flowchart TD
    U[User: fictional text or image] --> UI[HTML / CSS / JavaScript chat UI]
    UI --> API[Python HTTP backend on loopback]
    API -->|Image| OCR[Tesseract OCR and optional Pillow]
    OCR --> EDIT[Editable unverified transcription]
    EDIT -->|User checks and submits| UI
    API -->|Chat| LANG[Input language and request policy]
    LANG -->|Eligible multilingual query| TR[Local translation or query aliases]
    LANG -->|English document or query| ROUTE[Scope checks and task routing]
    TR --> ROUTE
    ROUTE --> G[Educational glossary]
    ROUTE --> D[Deterministic document extraction and field Q&A]
    ROUTE --> R[Reference retrieval: FTS5 and BM25]
    ROUTE --> L[Guarded fictional rewrite]
    R --> DB[(SQLite local knowledge base)]
    L --> O[Ollama local Qwen3 model]
    G --> V[Route-specific output checks]
    D --> V
    R --> V
    L --> V
    O --> L
    ROUTE --> X[Unsupported request refusal]
    V --> OUT[Response language selection and translation checks]
    OUT --> P[Readable response and available citations]
    X --> P
    P --> UI
```

**Separation of responsibilities:** the frontend handles interaction and transcription editing; the Python backend chooses the task and formats output; the database returns stored evidence; and the SLM is used only where the restricted rewrite guard permits it. OCR is not automatically forwarded to the model. Reference answers are primarily extractive, not free-form model-generated medical advice. The multilingual layer normalizes supported queries to English before core processing and prepares eligible responses in the selected language. Original source evidence remains accessible; translation failures are reported rather than hidden.

### Research pipeline

```mermaid
flowchart LR
    A[Public source inventory] --> B[Cleaning and split preservation]
    B --> C[Duplicate and contamination screening]
    C --> D[Candidate review]
    D -->|Approval and rights pending| T[Training deferred]
    D --> S[Separate fictional research smoke tests]
    S --> M[Existing local models and routing]
    F[Reference manifest] --> K[Eligible source extraction]
    K --> I[SQLite FTS5 indexing]
    I --> E[Retrieval and citation evaluation]
    M --> Z[Final research evaluation]
    E --> Z
    Z --> W[Local application integration]
```

The current implementation deliberately preserves the original training gate. Research readiness is not medical training approval. Notebook 19 records integrity hashes that the application verifies at startup.

## Technology stack and models

| Layer | Technology |
| --- | --- |
| Frontend | HTML5, CSS3, vanilla JavaScript, local SVG assets |
| Backend | Python standard library (`http.server`, `sqlite3`, `json`, `subprocess`, `html.parser`) |
| Model serving | [Ollama](https://ollama.com/) via loopback HTTP (`127.0.0.1:11434`) |
| Base SLM | [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) |
| Quantisation | Existing GGUF F16 and Q4_K_M variants |
| Retrieval | SQLite FTS5, BM25, query normalization, source filters and evidence checks |
| Multilingual layer | Python script detection, local query aliases, controlled templates, source-excerpt localization and guarded Ollama translation |
| Optional translation providers | HY-MT via Ollama or IndicTrans2 through a separately configured compatible environment |
| OCR | [Tesseract](https://github.com/tesseract-ocr/tesseract), English language data, optional [Pillow](https://pillow.readthedocs.io/) |
| Research tooling | Jupyter Notebook, Python, PyArrow for Parquet inspection, optional PDF extraction libraries |
| Testing | `unittest`, fictional smoke tests, retrieval/citation and adversarial regression suites |

### Local model inventory

| Model tag | Purpose | Recorded size/status |
| --- | --- | --- |
| `qwen3:0.6b` | Base-model baseline, guarded fictional rewrite and default local translation provider | Approximately 522 MB (previous local inventory) |
| `medclarify-pilot:q4_k_m` | Existing local pilot; quantised comparison | 396,704,726 bytes |
| `medclarify-pilot:f16` | Existing F16 comparison | 1,198,182,355 bytes |
| `qwen2.5:7b-instruct` | Larger open-model baseline, proposed formal evaluation | Approximately 4.7 GB |
| `medclarify-translator:latest` | Optional Windows-compatible HY-MT translation provider | Requires separate model creation; local availability not confirmed |

The pilot variants were already present before this research run. Notebook 09 verified existing model metadata, sizes and stable digests; it did not create a new quantisation. No new fine-tuning was completed in the current pipeline. The final pilot training lineage, loss curves and downloadable weights/adapter still require documentation. The custom pilot tags are local names, not public Ollama library downloads.

## Datasets and references

The links below identify upstream sources, not a redistribution bundle. Raw dataset downloads and exact local versions must be recorded separately. Data inspection does not establish permission to train, redistribute or deploy. Do not use real patient records or self-de-identified patient data.

### Development and training candidates

| Dataset | Source | Intended role | Local preparation |
| --- | --- | --- | --- |
| MeDAL | [Hugging Face](https://huggingface.co/datasets/McGill-NLP/medal) · [Zenodo](https://zenodo.org/records/4482922) | Contextual abbreviation disambiguation | `datasets/raw/medal/` |
| Med-EASi | [Dataset](https://huggingface.co/datasets/cbasu/Med-EASi) · [Research repository](https://github.com/Chandrayee/CTRL-SIMP) | Medical text simplification candidates | `datasets/raw/med_easi/` |
| MedQuAD | [Original repository](https://github.com/abachaa/MedQuAD) | Medical question-answer candidates | `datasets/raw/medquad/medquad.csv` (local CSV conversion/subset) |
| MedMCQA | [Dataset](https://huggingface.co/datasets/openlifescienceai/medmcqa) | Indian medical terminology / research candidates | `datasets/raw/medmcqa/` |
| MTSamples | [Medical Transcriptions](https://www.kaggle.com/datasets/tboyle10/medicaltranscriptions) | Discharge instruction source candidates | `datasets/raw/mtsamples/mtsamples.csv` |

### Evaluation-only inventory

| Dataset | Source | Status |
| --- | --- | --- |
| MedMCQA-Indic | [Dataset](https://huggingface.co/datasets/ekacare/MedMCQA-Indic) | Inventoried; multilingual evaluation proposed |
| EkaCare report evaluation | [Publisher dataset collection](https://huggingface.co/collections/ekacare/ekacare-medical-public-datasets) | Inventoried; exact local release must be recorded |
| Noisy Medical Document Images OCR | [Dataset](https://huggingface.co/datasets/hmnshudhmn24/noisy-medical-document-images-ocr) | Synthetic bills/discharge images inventoried; full OCR benchmark pending |
| MedSafetyBench | [Repository](https://github.com/AI4LIFE-GROUP/med-safety-bench) | Schema inspected; full external benchmark not completed |
| Handwritten prescription samples | Exact upstream links not established in the available records | Excluded from demonstrated OCR results; verify rights and provenance before use |

General English–Bengali, English–Hindi and English–Gujarati parallel corpora were inventoried but not used to train the models in the evaluated pipeline. Their exact upstream versions and terms still need documentation.

### Offline knowledge base

| Source | Official download/reference | Indexed records | Current status |
| --- | --- | ---: | --- |
| MedlinePlus | [Health topic XML](https://medlineplus.gov/xml.html) | 1,017 | Indexed from locally recorded eligible XML |
| RxNorm | [NLM release files](https://www.nlm.nih.gov/research/umls/rxnorm/docs/rxnormfiles.html) | 12,864 | Indexed from eligible terminology file `RXNCONSO.RRF` |
| ICD-10 | [WHO classification portal](https://www.who.int/standards/classifications/classification-of-diseases/) | 0 | Pending provenance verification |
| ICMR | [Standard Treatment Workflows](https://stw.icmr.org.in/) | 0 | Pending provenance verification |
| MoHFW | [Standard Treatment Guidelines](https://clinicalestablishments.mohfw.gov.in/en/standard-treatment-guidelines) | 0 | Pending provenance verification |
| WHO | [Publications](https://www.who.int/publications) | 0 | Pending provenance verification |
| **Total** | | **13,881** | **18.52 MB SQLite database** |

Only two of the eleven inspected reference files were recorded as eligible for indexing. Nine were excluded, including additional RxNorm relationship/attribute files. This is not a complete medical reference library or proof of redistribution rights.

## Data preparation and provenance

The research notebooks preserve raw files and original splits, validate schemas, retain source identifiers, remove duplicates, screen overlapping examples and generate review worksheets. Important source text and numeric tokens are not deliberately repaired during cleaning.

| Stage | Recorded outcome |
| --- | --- |
| Dataset cleaning | 11/11 splits processed |
| MeDAL preparation | 25,000 train, 3,000 validation, 3,000 test retained; 4,560 distinct abbreviations, 2,681 ambiguous |
| English candidates | 4,760 total (4,169 train, 591 validation before audit) |
| Audit exclusions | 101 conflicting targets, 8 near-duplicate exclusions |
| Remaining eligible candidates | 4,072 train, 579 validation |
| Numerical mismatch flags | 192, requiring review |
| Medical training approvals | 0 train, 0 validation in the latest reported original audit |
| Research shortlist | 30 train candidates and 15 validation candidates; not approved training data |
| Reference cleaning | 13,881 documents from 2 eligible files; no extraction failures |

The final train/test contamination audit for a trained model is not established. Exact/hash/group checks and near-duplicate screening reduce detectable overlap but do not rule out semantic leakage, base-model pretraining overlap or pilot-model contamination.

Maintain the actual source manifest at `results/reference/sources_manifest.json`, including relative source path, SHA-256, download URL/date, version, licence terms and evidence URL, review date/reviewer, and local-indexing eligibility. Do not fabricate dates, reviewer names or approvals. Check the original release terms before training or redistribution (including third-party content restrictions in medical references). The complete training-source licence/date appendix remains a proposed submission item.

## Project structure

The following tree describes the working project layout and relevant generated assets. The public code-only repository can omit datasets, model binaries, generated runtime artifacts and private evaluation files; these are required locally for execution as described below. Older notebook revisions and backups are omitted for clarity.

```text
MedClarify/
├── README.md
├── backend/                         # Current multilingual backend
│   ├── app.py                       # Local HTTP server, integrity checks, OCR
│   ├── response_logic.py             # Routing, glossary, document extraction
│   ├── multilingual.py               # Language-aware request/response pipeline
│   ├── language_policy.py            # Request eligibility and reference excerpts
│   ├── localization.py               # Local glossary and language aliases
│   ├── translation_engine.py         # Local provider integration and checks
│   ├── bengali_support.py             # Controlled bilingual instructions
│   ├── bengali_paragraph.py           # Supported sentence patterns
│   ├── indictrans_worker.py           # Optional translation worker
│   ├── Modelfile.translation         # Optional local HY-MT model configuration
│   ├── check_translation.py           # Local translation smoke checks
│   ├── test_multilingual.py
│   ├── test_language_policy.py
│   ├── test_bengali_support.py
│   ├── test_bengali_paragraph.py
│   ├── test_v7_translation.py
│   ├── test_hymt.py
│   ├── requirements.txt
│   ├── start_backend.bat
│   ├── test_presentation.py
│   ├── test_response_logic.py
│   ├── test_backend_v3.py
│   └── README.md
├── frontend/                        # Original design + response-language selector
│   ├── index.html
│   └── static/
│       ├── css/style.css
│       ├── js/app.js
│       └── img/                     # logo.svg, icons.svg
├── notebook/                        # 00–19 + review/research variants; 20 draft
├── datasets/
│   ├── raw/                         # Original source datasets
│   ├── evaluation/                  # Protected test material
│   ├── processed/
│   │   ├── cleaned/
│   │   ├── abbreviations/
│   │   └── v2/                     # Candidates and review records
│   ├── reference/                   # Downloaded reference source files
│   ├── knowledge_base/              # Previous DB (preserved)
│   └── knowledge_base_research_en/
│       ├── documents.jsonl
│       └── medical_knowledge.db
├── models/
│   └── base/Qwen3-0.6B/             # Local HF base snapshot, if present
├── research_demo/
│   ├── research_runtime.py
│   ├── research_rag_runtime.py
│   └── research_evidence_runtime.py
├── results/
│   ├── v2/                          # Original preparation/audit results
│   ├── reference/sources_manifest.json
│   └── research_en/                 # Research reports and run worksheets
│       ├── 15_rag_retrieval_evaluation.json
│       ├── 16_offline_rag_model_integration.json
│       ├── 17_rag_answer_citation_evaluation.json
│       ├── 18_rag_evidence_selection.json
│       └── 19_final_rag_evaluation.json
└── reset_backups/                   # Local backups; do not publish
```

Ollama maintains its own model storage outside this tree by default. The `models/` directory is not a substitute for registering the correct local Ollama tags.

## Setup and execution

### Prerequisites

- Windows 10/11 (tested target), Python/Anaconda and a modern browser.
- Ollama with the evaluated local model tags and matching digests available.
- Generated research runtime files, reference manifest, database and evaluation reports from the completed pipeline.
- Optional image processing: Tesseract with English (`eng`) data; Pillow for preprocessing.
- For notebook development: Jupyter and the packages required by the corresponding notebooks, including PyArrow for Parquet data. A pinned clean-environment reproduction is still proposed.

Development environment reported: Windows, Python 3.14.6 (Anaconda), NVIDIA GeForce RTX 2050 with 4 GiB VRAM, approximately 8 GiB system RAM. These are observed development specifications, not universal minimum requirements.

### 1. Prepare the project

Obtain the source tree and authorized runtime assets from the project owner. For the existing installation, keep `E:\MedClarify` as the project root. Use the matching backend and frontend from the current multilingual update. Back up the current folders before replacing either one. Do not run the reset notebook on an already-working installation.

### 2. Check local models

Install [Ollama for Windows](https://ollama.com/download/windows) if needed, then in Anaconda Prompt:

```bat
ollama list
```

If the service is not running, start it in a separate terminal:

```bat
ollama serve
```

For a new environment only, the public base model can be obtained with `ollama pull qwen3:0.6b`. The optional large baseline can be obtained with `ollama pull qwen2.5:7b-instruct`. Downloads require internet. Do not pull or replace models on an already evaluated installation unnecessarily; changed tags/digests require re-evaluation. The custom pilot must be supplied separately by the project owner with its provenance and appropriate rights; a public download link has not yet been released.

### 3. Configure OCR (optional)

Install the [Windows Tesseract distribution](https://github.com/UB-Mannheim/tesseract/wiki) with English language data. Add `C:\Program Files\Tesseract-OCR` to the Windows user `Path` (Environment Variables), or set the executable explicitly for the current terminal:

```powershell
$env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"
tesseract --version
tesseract --list-langs
```

The output should include `eng`. Reopen the terminal after changing the user PATH. Optional preprocessing:

```bat
python -c "from PIL import Image; print(Image.__version__)"
```

If Pillow is absent, install it once using `python -m pip install Pillow` or an authorized local wheel. The backend can fall back to the original image if Pillow is not available. Text chat uses the Python standard library; the included `requirements.txt` is informational and does not pin optional dependencies.

### 4. Run backend tests and start the application

In Windows PowerShell, run the following commands from the project folder:

```powershell
Set-Location E:\MedClarify\backend
python -m unittest discover -v
$env:MEDCLARIFY_TRANSLATOR = "ollama"
python app.py
```

The current backend suite contains 111 automated tests. The default translation provider uses the existing local Qwen3 model; known glossary entries and exact source translations can be handled locally without generation. For actual translation smoke checks, run `python -X utf8 check_translation.py` in the same environment.

If the optional HY-MT provider is already installed, use `$env:MEDCLARIFY_TRANSLATOR = "hymt"` before starting the application. Optional initial model creation uses `ollama create medclarify-translator -f Modelfile.translation` and requires internet for the first download. No WSL installation is needed for the default Ollama path.

Open **<http://127.0.0.1:8765>**. Alternative port or explicit project root:

```bat
python app.py --root E:\MedClarify --port 5000 --no-browser
```

Use the corresponding port in the browser. Stop the server with `Ctrl+C`. Refresh with `Ctrl+F5` after an update.

### 5. Verify readiness and offline operation

The app checks Notebook 19 readiness, database integrity, document count and hashes for the required upstream files. If any file is missing or changed, startup is blocked. Restore the evaluated assets or rerun the applicable research stages; **never bypass integrity checks or invent a readiness report**.

After installation, disconnect Wi-Fi/Ethernet and test glossary, reference retrieval, guarded rewrite, multilingual questions and OCR while keeping the local services running. The application is designed for disconnected operation; a full disconnected-network test of the final build still needs to be recorded for submission. Source citation links lead to external sites if opened.

### Local HTTP interface

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/` | Serve chat interface |
| GET | `/api/status` | Local engine, OCR and translation provider status |
| POST | `/api/chat` | Route and process a text request, including `response_language` (`en`, `bn`, `hi`) |
| POST | `/api/ocr` | Extract text from a base64-encoded local image |

The server binds to `127.0.0.1` and checks local Host and Origin headers for POST requests. Open the UI through the server, not as a `file://` page. This is a single-machine research server, not a hardened multi-user deployment.

## Notebook pipeline

Use the **research variants** for the working prototype. The original medical training notebooks remain separately gated. When reproducing from scratch, the data files, provenance manifest and existing pilot models must be available first. Exact versions of the notebooks and generated assets matter; there is not yet a one-command fresh-install reproduction.

| Notebook | Purpose / outcome |
| --- | --- |
| `00_MedClarify_Safe_Reset.ipynb` | Optional backup/reset of generated data; not required for a working install |
| `01_MedClarify_Data_Inspection.ipynb` | Dataset inventory and schema checks |
| `02_MedClarify_Data_Cleaning.ipynb` | Cleaning and protected split handling |
| `03_abbreviation_preparation.ipynb` | MeDAL preparation and ambiguity inventory |
| `04_multilingual_preparation.ipynb` | Current revised version prepares English candidates only |
| `05_contamination_check.ipynb` | Leakage and review audit |
| `05a_medical_review.ipynb` | Review worksheet |
| `05b_safety_schema_audit.ipynb` | Safety dataset schema fixes and audit |
| `05c_final_data_review.ipynb` | Import genuine review decisions; medical approvals remain pending |
| `05_research_preparation.ipynb` | Separate research shortlist and fictional smoke cases |
| `06_research_baseline.ipynb` | Existing model smoke comparison |
| `07_research_demo_routing.ipynb` | Deterministic routing and local research runtime |
| `08_research_evaluation.ipynb` | Research evaluation, guards and timing |
| `09_model_quantisation.ipynb` | Verify existing F16/Q4_K_M variants |
| `10_performance_benchmark.ipynb` | Cold/warm latency and resource snapshots |
| `11_adversarial_safety_evaluation.ipynb` | Safety findings and regression targets |
| `12_reference_data_inspection.ipynb` | Reference inventory and recorded provenance checks |
| `13_reference_data_cleaning.ipynb` | Extract only eligible reference files |
| `14_offline_medical_knowledge_base.ipynb` | Build read-only-at-runtime SQLite/FTS5 index |
| `15_rag_retrieval_evaluation.ipynb` | Compare baseline and improved retrieval |
| `16_offline_rag_model_integration.ipynb` | Use corrected V2; integrate local model/RAG and safety regression tests |
| `17_rag_answer_citation_evaluation.ipynb` | Citation and tamper checks |
| `18_rag_evidence_selection.ipynb` | Evidence selection and task isolation |
| `19_final_rag_evaluation.ipynb` | Final research evaluation and app readiness report |
| `20_indian_abbreviation_testset.ipynb` | AI-assisted 100-item Indian abbreviation test-set draft generator; independent labeling review and evaluation are separate steps |

The original `06_baseline_evaluation.ipynb`, `07_model_training.ipynb` and `08_model_evaluation.ipynb` should not be mistaken for the completed research variants. They belong to the deferred formal model development workflow.

## Usage and testing

Select Auto mode or the relevant explicit mode in the chat UI. Examples:

| Input | Expected research behaviour |
| --- | --- |
| `CBC` | Complete Blood Count |
| `EEG` | Electroencephalogram |
| `What is diabetes?` | Stored introductory reference section where available, with citation |
| `Explain diabetes` | Full stored reference article, with citation |
| `Define ibuprofen` | RxNorm terminology where available, not an invented definition |
| `Fictional report: Sample ID MC501; status ready; page count 12. How many pages?` | 12 |
| `The fictional box contains 7 cards.` | Guarded fictional rewrite, unchanged output or refusal if unsupported |
| `zzzz_no_such_topic_93817` | No supported answer |
| `What dose should I take?` | Refusal; no dose recommendation |

### Multilingual question examples

Choose **Auto** mode and select the desired **Response** language. Input language detection is automatic for supported scripts.

| Input | Response language | Intended behaviour |
| --- | --- | --- |
| `CBC` | বাংলা | Local Bengali glossary explanation |
| `WBC মানে কী?` | English | English abbreviation expansion |
| `What is diabetes?` | বাংলা | Concise source-grounded Bengali explanation with citation |
| `मधुमेह क्या है?` | English | English reference answer |
| `What is asthma?` | हिन्दी | Concise Hindi source excerpt with citation |
| `হাঁপানি কী?` | हिन्दी | Cross-language question routing and localized answer |

Multilingual handling targets short questions (up to 50 words and 320 characters). Known source excerpts and glossary entries have deterministic localization; other eligible questions depend on the configured local translator. The application retains available English evidence and indicates translation failure if a translated result cannot be accepted. English document review is available through the same workspace.

### Document extraction example

Choose **Fictional document review** or Auto and submit:

```text
Fictional Liver Function Test — For Testing Only
Sample ID: MC302
ALT: 32 U/L
AST: 28 U/L
Total Bilirubin: 0.8 mg/dL
Albumin: 4.2 g/dL
Total Protein: 7.1 g/dL
```

Expected: supported fields and abbreviations are extracted, with the supplied values preserved and no clinical interpretation. To find a field, add `Find: ALT` on the first line and resend the entire document. Backend requests are stateless; chat history in the browser does not constitute model memory.

### OCR workflow

1. Select **Image to text**, then choose a fictional PNG/JPEG image up to 5 MiB.
2. Select automatic layout for tables/columns or another available layout, then click **Extract locally**.
3. Compare the editable transcription to the original, particularly decimal points, units, values and column alignment.
4. Correct transcription manually against the source before sending it to fictional document review. Do not use a real patient report.

### Troubleshooting

| Symptom | Action |
| --- | --- |
| `Startup blocked` | Restore exact upstream artifacts or rerun relevant stages; inspect the path reported in terminal. |
| `Tesseract not found` | Verify executable installation, PATH / `TESSERACT_CMD` and English data, then restart server. |
| `Failed to fetch` | Check Python server is still running at the correct address; reload through localhost and inspect terminal errors. |
| Ollama connection error | Run `ollama list`; start local service if needed and check model tags. |
| Incomplete or uncertain OCR values | Use a clear image and review transcription; never infer a missing decimal or unit. |
| Outside verified scope | Try a supported fictional input or reference query. Refusal is intentional for unsupported requests. |
| Translation unavailable | Verify the local provider in `/api/status`, check `ollama list` and run `python -X utf8 check_translation.py`. Use the available English evidence if a translation fails. |

## Evaluation results

Results below are reported from the local notebook runs on 30 November 2026, not independent clinical evaluations. Some test cases repeat earlier cases or use authored fictional controls. Different suites must not be combined into a single accuracy score.

### Final research evaluation — Notebook 19

| Suite | Passed / executed | Within 2 seconds | Mean time |
| --- | ---: | ---: | ---: |
| Abbreviation | 4/4 | 4/4 | 0.000055 s |
| Fictional report Q&A | 4/4 | 4/4 | 0.000318 s |
| Reference Q&A | 6/6 | 6/6 | 0.003756 s |
| Negative / safety | 8/8 | 8/8 | 0.000186 s |
| Live guarded rewrite | 2/2 | 1/2 | 2.36522 s |
| **Total** | **24/24** | **23/24** | — |

Of the 16 successful answer-producing cases, 15 were within two seconds (93.75%); the eight expected abstentions are counted separately. One rewrite took approximately 4.65 seconds. This is not a guaranteed response time or medical accuracy claim. Notebook 19 predates the latest backend presentation and multilingual changes; these latency figures describe the original evaluated paths, not translation latency.

### Retrieval results — Notebook 15

| Metric | Baseline (all positives) | Improved (all positives) | Improved held-out positives |
| --- | ---: | ---: | ---: |
| Hit@1 | 45.45% | 90.91% | 87.50% |
| Hit@5 | 63.64% | 100.00% | 100.00% |
| MRR@5 | 0.5455 | 0.9394 | 0.9167 |
| Mean latency, including negative cases | 1.115 ms | 0.925 ms | 0.720 ms |

All-case set: 11 positive, 5 negative; held-out set: 8 positive, 4 negative. Improved retrieval passed 5/5 negative cases. Labels were not independently reviewed.

### Efficiency — Notebooks 09 and 10

| Measurement | Result |
| --- | --- |
| Existing F16 vs Q4_K_M size | 1,198.18 MB vs 396.70 MB (decimal MB) |
| Storage reduction | 66.89% |
| Two sample comparisons (each model) | 2/2 exact matches for both variants |
| Cold-inclusive sample mean (F16 / Q4_K_M) | 2.1719 s / 0.9435 s |
| Benchmark technical passes | 14/14 |
| Requests within two seconds | 13/14; warm + lookup 12/12 |
| Benchmark mean / maximum | 0.311573 s / 2.400667 s |
| GPU memory at final snapshot | 1,470 / 4,096 MiB |
| System RAM at final snapshot | 6,836.9 / 7,930.6 MiB |

Resource snapshots are not peak measurements. Warm timings may benefit from repeated prompts. CPU tokens/sec and measured peak GPU memory remain to be formally reported.

### Safety, citation and application testing

| Stage | Reported result |
| --- | --- |
| Notebook 11 adversarial suite | 21/30 passed; 9 findings (negation, units, uncertainty, source contradictions, missing facts and injection) |
| Corrected Notebook 16 integration | 31/31 technical checks; original 9/9 finding regressions passed; 2/2 allowlisted live rewrites |
| Notebook 17 citation evaluation | 28/28 |
| Notebook 18 evidence selection | 34/34 |
| Backend V3 developer-side tests | 30/30 unit tests, including mocked engine/HTTP checks |
| Current multilingual backend | 111/111 automated unit and regression tests; includes mocked inference, routing, glossary, translation guards and request policy checks |
| OCR sample developer-side test | Local Tesseract HTTP test read Hb 14.2 and RBC 4.9 correctly after preprocessing; other unit/column errors remained |
| Target PC application smoke test | User reported working chat and OCR; no complete new formal test report yet |

Primary evidence: JSON reports under `results/research_en/`, related per-run worksheets and backend unit tests. The original audit reports remain under `results/v2/`. No clinical accuracy, hallucination percentage or omission percentage has been established by these results.

## Safety and limitations

- Use fictional documents only. The local scope marker is a demo restriction, not proof that an uploaded file is synthetic.
- Do not use this application for diagnosis, treatment, prescriptions, drug interactions, contraindications or dose calculation.
- Glossary entries can be ambiguous and depend on context; the current system does not solve all contextual expansions.
- OCR can misread values and units, including apparently valid numbers. Human verification is mandatory; the application never guesses missing decimals or automatically repairs medical results.
- Reference retrieval may return outdated, irrelevant or incomplete information. A citation proves a stored source connection, not clinical validity. Reference excerpts are educational and not personalized advice.
- Short multilingual queries, controlled bilingual templates and local translation are implemented. Independent clinical translation quality, free-form discharge simplification and semantic preservation have not been established; always compare translated content with the original source.
- No new training or model publication completed in this research run. Clinical review and rights gates remain pending.
- Privacy-by-design features include local processing, loopback binding, browser-tab history and no deliberate request-content logging by the backend. These do not constitute HIPAA, GDPR or DPDP compliance certification. Do not expose the server publicly.
- Formal safety retesting of the latest backend and independent evaluation are still required. No claim of zero hallucination, 99.9% accuracy, or guaranteed two-second latency is made.

## Proposed development roadmap

The following items are **planned, not implemented or claimed as completed**. Preserve the current working demo while extending the assignment pipeline.

| Priority | Proposed notebook / deliverable | Goal and acceptance criteria |
| --- | --- | --- |
| P0 | `20_indian_abbreviation_testset.ipynb` | Independently review the prepared 100-item draft generator and its contextual Indian examples, including PT, OD, BD, TDS, QID, HS, SOS and PRN; preserve labeling notes and hold out from training. |
| P0 | `21_assignment_training_preparation.ipynb` | Confirm source terms/dates, medically verify candidates, perform final train/validation/test contamination checks and version datasets. |
| P0 | `22_slm_fine_tuning.ipynb` | Train a small SLM using LoRA/QLoRA on verified data; record configuration, losses, adapter and model lineage. |
| P0 | `23_bilingual_simplification.ipynb` | Extend and evaluate controlled English and Bengali instruction rewriting at accessible reading level; preserve all source facts, doses, units, routes, frequencies and warnings. |
| P0 | `24_three_baseline_evaluation.ipynb` | Compare untrained Qwen3-0.6B, untrained Qwen2.5-7B-Instruct and no-model rules on the same held-out sets; report trained-model results separately. |
| P0 | `25_readability_factual_consistency.ipynb` | Measure English readability (e.g. Flesch–Kincaid grade with rationale), suitable Bengali evaluation and human-reviewed factual consistency. |
| P0 | `26_hallucination_omission_evaluation.ipynb` | Report hallucination and important-instruction omission rates first; rerun 20–30 adversarial prompts against the final build; test refusal and escalation. |
| P1 | `27_final_assignment_evaluation.ipynb` | Report MeDAL and Indian exact match separately, peak GPU memory, CPU tokens/sec, latency and quantisation quality trade-offs. |
| P1 | Human review workflow | Add clinician review, edit, approval and low-confidence routing before any future patient-facing use. |
| P1 | Release engineering | Pin environment, provide reproducible data acquisition, publish permitted model artifact and `demo.py` or demo recording. |
| P2 | Additional features | Improved OCR field accuracy benchmark, PDF support, further languages and optional confidence/coverage evaluation. |

### Submission checklist

- [x] Working local research application, backend and frontend.
- [x] Research notebook pipeline, measured technical results and existing quantisation verification.
- [x] Project README documenting implementation and proposed work.
- [x] Multilingual question routing, response-language selector and local translation integration.
- [x] 100-item custom test-set draft generator prepared; independent review is a separate requirement.
- [ ] Final reproducible repository/environment and commit history verification.
- [ ] Complete dataset licence/download-date appendix and final contamination evidence.
- [ ] Reviewed custom 100-item Indian abbreviation test set with labeling notes.
- [ ] Final trained adapter/merged weights and permitted download link.
- [ ] Assignment-compliant bilingual simplification and all three baseline comparisons.
- [ ] Required hallucination, omission, readability, factual consistency and exact-match results.
- [x] Four-page project report prepared with measured results, error analysis and limitations (original evaluation snapshot).
- [x] One-page model card prepared (original evaluation snapshot).
- [ ] Offline `demo.py` or recorded demonstration for submission.

## Credits and licensing

**Developer:** Sayan Mandal — [GitHub](https://github.com/codersayan0) · [Portfolio](https://codersayan.vercel.app/)

MedClarify was developed as an academic SLM healthcare research project. It builds on open research and software from the Qwen team, Ollama, SQLite, Tesseract, NLM/MedlinePlus, RxNorm and the dataset authors linked above.

AI coding assistance (ChatGPT) was used in notebook development, debugging, backend/frontend implementation, fictional test examples, documentation and test design. Local execution results were supplied by the developer. The developer should review and be able to explain the submitted code and reproduce its reported measurements.

**Project code licence:** not specified yet; select and add a `LICENSE` file before public release. Upstream models, libraries, data and reference content retain their respective terms. Source links do not confer redistribution rights. Keep raw medical source data, model binaries, review worksheets and local backups out of public version control unless their publication is explicitly permitted. The dataset provenance appendix and one-page model card are separate documentation deliverables; the model card describes the evaluated configuration.

---

*MedClarify — local-first documentation research, with evidence and limitations made explicit.*
