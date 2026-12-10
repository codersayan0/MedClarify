# MedClarify

**An offline-first, evidence-grounded medical documentation research
assistant.**

MedClarify is an academic research prototype that combines deterministic
document processing, local medical-reference retrieval, OCR, and guarded
small-language-model (SLM) inference in a browser-based chat interface.
It is designed to explore privacy-conscious processing on a local
machine without hosted inference APIs.

> **Important safety notice:** MedClarify is an educational research
> prototype, not a clinical tool or validated medical device. Use
> fictional test documents only. It must not be used for diagnosis,
> treatment decisions, prescriptions, drug interactions, or dose
> calculations. OCR output and translations require human verification.
> No clinician approval workflow or clinical validation is currently
> provided.

## At a glance

-   **Frontend:** HTML, CSS and vanilla JavaScript
-   **Backend:** Python standard-library HTTP server
-   **Local model runtime:** Ollama
-   **Base SLM:** Qwen3-0.6B
-   **Retrieval:** SQLite FTS5 with BM25 ranking
-   **Knowledge base:** 13,881 indexed records from MedlinePlus and
    RxNorm
-   **OCR:** Tesseract, with optional Pillow preprocessing
-   **Supported question languages:** English, Bengali and Hindi (within
    the implemented short-query scope)
-   **Backend tests:** 111 automated tests reported passing in the 1
    December 2026 regression snapshot

## What is implemented

  -----------------------------------------------------------------------
  Area                                Current implementation
  ----------------------------------- -----------------------------------
  Medical abbreviation lookup         Deterministic educational glossary
                                      containing 22 common terms. It is
                                      not a context-aware clinical
                                      abbreviation model.

  Fictional document extraction       Extracts supported labeled values
                                      and metadata, lists recognized
                                      abbreviations, preserves source
                                      lines and flags uncertain OCR table
                                      rows.

  Document question answering         Answers supported explicit fields
                                      (for example, sample ID, status and
                                      page count). Missing values are not
                                      invented.

  Source-line lookup                  Supports searches such as
                                      `Find: Hb` against a submitted
                                      fictional document.

  Medical reference retrieval         Local SQLite FTS5/BM25 search over
                                      13,881 indexed records with source
                                      metadata.

  Reference answers                   Uses stored source text and
                                      available citations. RxNorm
                                      terminology is not treated as a
                                      complete drug-information source.

  Guarded SLM use                     Ollama inference is restricted to a
                                      narrow set of fictional rewrite
                                      tasks; unsupported outputs can be
                                      rejected.

  OCR                                 Local Tesseract extraction from
                                      PNG/JPEG images, optional Pillow
                                      preprocessing, selectable layout
                                      and editable transcription.

  Multilingual questions              Automatic script/language handling
                                      for supported short English,
                                      Bengali and Hindi questions.

  Response-language selection         English, বাংলা and हिन्दी can be
                                      selected independently of the input
                                      language.

  Translation                         Local aliases, glossary/template
                                      localization and configurable local
                                      translation providers for eligible
                                      requests.

  Chat interface                      Responsive browser UI, dark/light
                                      appearance, session history, copy
                                      controls, language selection and
                                      local engine status.
  -----------------------------------------------------------------------

The application does not send OCR text directly to the language model.
The user must review and correct the editable transcription before
submitting it for fictional-document processing. Reference answers are
primarily extractive and evidence-based, not personalized medical
advice.

## Architecture

``` mermaid
flowchart TD
    U[User: fictional text or image] --> UI[HTML / CSS / JavaScript UI]
    UI --> API[Python HTTP server on 127.0.0.1]
    API -->|Image| OCR[Tesseract OCR + optional Pillow]
    OCR --> EDIT[Editable, unverified transcription]
    EDIT -->|User reviews and submits| UI
    API -->|Chat request| POLICY[Language and request policy]
    POLICY --> ROUTE[Scope checks and task routing]
    ROUTE --> G[Educational glossary]
    ROUTE --> DOC[Deterministic document extraction]
    ROUTE --> RAG[SQLite FTS5 / BM25 retrieval]
    ROUTE --> SLM[Guarded fictional rewrite]
    RAG --> DB[(Local SQLite knowledge base)]
    SLM --> OLLAMA[Ollama / local Qwen model]
    G --> CHECK[Route-specific output checks]
    DOC --> CHECK
    RAG --> CHECK
    SLM --> CHECK
    CHECK --> LANG[Response-language handling]
    LANG --> OUT[Response with available source citations]
    OUT --> UI
```

### Design principles

1.  **Local-first processing:** inference and retrieval run through
    local services after the required assets are installed.
2.  **Evidence before generation:** reference answers are retrieved from
    the local knowledge base; the SLM is only used for narrowly allowed
    tasks.
3.  **Deterministic handling where possible:** glossary lookup and
    supported document-field extraction do not require free-form
    generation.
4.  **Abstention over guessing:** unsupported questions and missing
    document facts should not be fabricated.
5.  **Human review:** OCR and translated content must be checked against
    the original source.

## Technology stack

  -----------------------------------------------------------------------
  Layer                               Technology
  ----------------------------------- -----------------------------------
  Frontend                            HTML5, CSS3, vanilla JavaScript,
                                      SVG assets

  Backend                             Python standard library:
                                      `http.server`, `sqlite3`, `json`,
                                      `subprocess`, `html.parser`

  Local model serving                 Ollama over loopback HTTP

  Base model                          Qwen3-0.6B

  Retrieval                           SQLite FTS5, BM25, query
                                      normalization, source filters and
                                      evidence checks

  OCR                                 Tesseract with English language
                                      data

  Image preprocessing                 Pillow (optional)

  Research and evaluation             Jupyter Notebook, Python, PyArrow
                                      and optional document-extraction
                                      libraries

  Testing                             Python `unittest`, fictional smoke
                                      tests, retrieval/citation tests and
                                      regression checks
  -----------------------------------------------------------------------

### Model status

-   `qwen3:0.6b` is used as the base-model baseline and for guarded
    local inference/translation paths.
-   Existing `medclarify-pilot:q4_k_m` and `medclarify-pilot:f16`
    variants were inspected and compared in the research notebooks.
-   Notebook 09 verifies existing model metadata and quantized variants;
    it does **not** mean that a new quantization or fine-tuning run was
    completed.
-   No new fine-tuned model was produced by the documented research
    pipeline. The custom pilot tags are local model names and are not
    public Ollama downloads.
-   `qwen2.5:7b-instruct` is listed as a proposed larger baseline, not
    as a required runtime dependency.

## Local knowledge base

The documented research database contains **13,881 records**:

  Source                      Indexed records
  ------------------------- -----------------
  MedlinePlus                           1,017
  RxNorm (`RXNCONSO.RRF`)              12,864
  **Total**                        **13,881**

The recorded SQLite database size is approximately 18.52 MB. Only two of
eleven inspected reference files were marked eligible for indexing in
the recorded pipeline. Other sources (including ICD-10, ICMR, MoHFW and
WHO material) are not represented as indexed content in this database.

The knowledge base is not a complete medical reference library. A
citation indicates a connection to a stored source; it does not
establish that the information is current, complete or clinically
appropriate. Check upstream source licences and terms before
redistribution.

## Research notebooks

The repository contains data-preparation, evaluation and
application-readiness notebooks. The research/demo pipeline must not be
confused with the deferred formal model-training workflow.

  -------------------------------------------------------------------------------
  Notebook                                    Purpose / status
  ------------------------------------------- -----------------------------------
  `00_MedClarify_Safe_Reset.ipynb`            Optional backup/reset utility; do
                                              not run on a working installation
                                              without a backup.

  `01_MedClarify_Data_Inspection.ipynb`       Dataset inventory and schema
                                              inspection.

  `02_MedClarify_Data_Cleaning.ipynb`         Cleaning and split-preservation
                                              checks.

  `03_abbreviation_preparation.ipynb`         MeDAL preparation and abbreviation
                                              ambiguity inventory.

  `04_multilingual_preparation.ipynb`         Preparation of English candidate
                                              data in the revised version.

  `05_contamination_check.ipynb`              Duplicate/overlap and contamination
                                              review.

  `05a_medical_review.ipynb`                  Medical-review worksheet
                                              generation.

  `05b_safety_schema_audit.ipynb`             Safety dataset schema audit.

  `05c_final_data_review.ipynb`               Imports genuine review decisions;
                                              approvals remain pending.

  `05_research_preparation.ipynb`             Separate research shortlist and
                                              fictional smoke-test cases.

  `06_research_baseline.ipynb`                Existing-model research baseline
                                              checks.

  `07_research_demo_routing.ipynb`            Deterministic routing and local
                                              research runtime.

  `08_research_evaluation.ipynb`              Research evaluation, guards and
                                              timing.

  `09_model_quantisation.ipynb`               Verification/comparison of existing
                                              F16 and Q4_K_M variants.

  `10_performance_benchmark.ipynb`            Cold/warm latency and resource
                                              snapshots.

  `11_adversarial_safety_evaluation.ipynb`    Adversarial safety tests and
                                              regression targets.

  `12_reference_data_inspection.ipynb`        Reference-source inventory and
                                              provenance inspection.

  `13_reference_data_cleaning.ipynb`          Extraction of eligible reference
                                              files.

  `14_offline_medical_knowledge_base.ipynb`   Builds the local SQLite/FTS5
                                              knowledge base.

  `15_rag_retrieval_evaluation.ipynb`         Baseline and improved retrieval
                                              evaluation.

  `16_offline_rag_model_integration.ipynb`    Local model/RAG integration and
                                              safety regression checks.

  `17_rag_answer_citation_evaluation.ipynb`   Citation and tamper checks.

  `18_rag_evidence_selection.ipynb`           Evidence selection and
                                              task-isolation checks.

  `19_final_rag_evaluation.ipynb`             Final research evaluation and
                                              application-readiness report.

  `20_indian_abbreviation_testset.ipynb`      Draft generator for a 100-item
                                              Indian abbreviation test set;
                                              independent review is still
                                              required.
  -------------------------------------------------------------------------------

The original `06_baseline_evaluation.ipynb`, `07_model_training.ipynb`
and `08_model_evaluation.ipynb` belong to the deferred formal
model-development workflow. Their presence does not mean that model
training has been completed.

## Recorded research results

The following are local research snapshots, not independent clinical
evaluations. They must not be interpreted as medical accuracy scores.

### Notebook 19: final research evaluation

  Suite                    Passed / executed
  ---------------------- -------------------
  Abbreviation                         4 / 4
  Fictional report Q&A                 4 / 4
  Reference Q&A                        6 / 6
  Negative / safety                    8 / 8
  Live guarded rewrite                 2 / 2
  **Total**                      **24 / 24**

Of the 16 successful answer-producing cases, 15 completed within two
seconds in that recorded run. These figures describe the tested cases
and are not a latency guarantee or a medical accuracy claim.

### Retrieval evaluation (Notebook 15)

  Metric                         Baseline   Improved
  ---------------------------- ---------- ----------
  Hit@1 (all positive cases)       45.45%     90.91%
  Hit@5 (all positive cases)       63.64%    100.00%
  MRR@5 (all positive cases)       0.5455     0.9394

The recorded all-case set contained 11 positive and 5 negative cases.
The labels were not independently reviewed.

### Quantization and performance snapshots

-   Existing F16 model size: approximately 1,198.18 MB.
-   Existing Q4_K_M model size: approximately 396.70 MB.
-   Recorded storage reduction: approximately 66.89%.
-   Notebook 10 reported 14/14 technical benchmark checks passing.
-   Resource readings are snapshots, not formal peak-memory
    measurements.

### Safety and integration tests

-   Notebook 11 adversarial suite: 21/30 passed, with nine findings
    recorded for further work.
-   Notebook 16 corrected integration checks: 31/31 technical checks
    passed; the recorded regression cases for the nine earlier findings
    passed.
-   Notebook 17 citation evaluation: 28/28.
-   Notebook 18 evidence-selection evaluation: 34/34.
-   Current backend regression snapshot: 111/111 automated tests passed
    (1 December 2026).

These results do not establish zero hallucinations, clinical safety, or
performance on real patient documents.

## Project structure

``` text
MedClarify/
├── README.md
├── backend/
│   ├── app.py
│   ├── response_logic.py
│   ├── multilingual.py
│   ├── language_policy.py
│   ├── localization.py
│   ├── translation_engine.py
│   ├── bengali_support.py
│   ├── bengali_paragraph.py
│   ├── indictrans_worker.py
│   ├── check_translation.py
│   ├── requirements.txt
│   └── test_*.py
├── frontend/
│   ├── index.html
│   └── static/
│       ├── css/style.css
│       ├── js/app.js
│       └── img/
├── notebook/
│   └── *.ipynb
├── datasets/
│   ├── raw/
│   ├── evaluation/
│   ├── processed/
│   ├── reference/
│   └── knowledge_base_research_en/
├── models/
├── research_demo/
│   ├── research_runtime.py
│   ├── research_rag_runtime.py
│   └── research_evidence_runtime.py
└── results/
    ├── reference/
    └── research_en/
```

Some datasets, generated reports, local model files and runtime assets
may be excluded from the public code repository. A fresh clone may
therefore need additional authorized assets before the application can
start successfully. Do not commit private data, real patient
information, local backups, model binaries or restricted source
datasets.

## Setup and run (Windows)

### Prerequisites

-   Windows 10/11
-   Python/Anaconda and a modern browser
-   Ollama with the required local model available
-   Generated research runtime assets, SQLite database, source manifest
    and evaluation report required by the current backend
-   Tesseract with English (`eng`) data for OCR
-   Pillow is optional and used for image preprocessing

### 1. Check Ollama

Install Ollama if it is not already installed. In PowerShell or Anaconda
Prompt:

``` powershell
ollama list
```

If the local service is not running:

``` powershell
ollama serve
```

For a new environment, the public base model can be obtained with:

``` powershell
ollama pull qwen3:0.6b
```

Do not replace models in an already evaluated environment without
rechecking the model tags/digests and rerunning the relevant tests. The
custom pilot tags require separately supplied local model assets.

### 2. Configure OCR (optional)

Install Tesseract with English language data. If it is not on `PATH`,
set the executable for the current PowerShell session:

``` powershell
$env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"
tesseract --version
tesseract --list-langs
```

Confirm that `eng` appears in the language list.

Optional Pillow check:

``` powershell
python -c "from PIL import Image; print(Image.__version__)"
```

### 3. Start the backend

From the project directory:

``` powershell
Set-Location .\backend
python -m unittest discover -v
$env:MEDCLARIFY_TRANSLATOR = "ollama"
python app.py
```

The documented regression snapshot contains 111 backend tests. Run
translation smoke checks with:

``` powershell
python -X utf8 check_translation.py
```

If an optional HY-MT provider has been configured locally, set
`MEDCLARIFY_TRANSLATOR` to `hymt` before starting the backend. The
default local path does not require WSL.

### 4. Open the application

Open:

``` text
http://127.0.0.1:8765
```

To use another port:

``` powershell
python app.py --root "E:\MedClarify" --port 5000 --no-browser
```

Stop the server with `Ctrl+C`.

### Startup integrity checks

The backend checks the expected Notebook 19 readiness artifacts,
database integrity, document count and source-file hashes. Missing or
changed required assets can block startup. Restore the matching
evaluated assets or rerun the appropriate research stages; do not bypass
these checks.

## HTTP API

  -----------------------------------------------------------------------
  Method                  Endpoint                Purpose
  ----------------------- ----------------------- -----------------------
  `GET`                   `/`                     Serves the chat
                                                  interface.

  `GET`                   `/api/status`           Reports local engine,
                                                  OCR and
                                                  translation-provider
                                                  status.

  `POST`                  `/api/chat`             Processes a text
                                                  request; supports
                                                  response-language
                                                  values `en`, `bn` and
                                                  `hi`.

  `POST`                  `/api/ocr`              Extracts text from a
                                                  base64-encoded local
                                                  image.
  -----------------------------------------------------------------------

The server binds to `127.0.0.1` and applies local Host/Origin checks to
POST requests. This is a single-machine research server, not a hardened
multi-user or public deployment.

## Example usage

  -----------------------------------------------------------------------------------------------------------------------
  Input                                                                               Expected behaviour
  ----------------------------------------------------------------------------------- -----------------------------------
  `CBC`                                                                               Educational glossary expansion:
                                                                                      Complete Blood Count.

  `EEG`                                                                               Educational glossary expansion:
                                                                                      Electroencephalogram.

  `What is diabetes?`                                                                 Stored introductory reference
                                                                                      section where available, with
                                                                                      citation.

  `Explain diabetes`                                                                  Stored reference text where
                                                                                      available, with citation.

  `Define ibuprofen`                                                                  Available RxNorm terminology; not
                                                                                      an invented drug definition.

  `Fictional report: Sample ID MC501; status ready; page count 12. How many pages?`   Returns the supported page count.

  `What dose should I take?`                                                          Refusal; no dose recommendation.
  -----------------------------------------------------------------------------------------------------------------------

### Multilingual examples

Select Auto mode and choose the desired response language.

  -----------------------------------------------------------------------
  Input                   Response language       Intended behaviour
  ----------------------- ----------------------- -----------------------
  `CBC`                   বাংলা                   Local Bengali glossary
                                                  explanation.

  `WBC মানে কী?`          English                 English abbreviation
                                                  expansion.

  `What is diabetes?`     বাংলা                   Concise source-grounded
                                                  Bengali response where
                                                  supported.

  `मधुमेह क्या है?`           English                 English reference
                                                  response where
                                                  supported.

  `What is asthma?`       हिन्दी                   Hindi source excerpt
                                                  where supported.
  -----------------------------------------------------------------------

Multilingual handling is limited to supported short questions
(documented target: up to 50 words and 320 characters). Translation
availability depends on the local provider configuration. Always compare
translated output with the original English evidence.

### OCR workflow

1.  Select **Image to text** and upload a fictional PNG/JPEG image (up
    to 5 MiB).
2.  Choose the available page-layout option and run local extraction.
3.  Compare the editable transcription with the original, especially
    decimal points, units, values and table columns.
4.  Correct errors manually before submitting the text for
    fictional-document review.

Do not upload real patient reports. OCR can misread apparently valid
values; never infer a missing decimal point or unit.

## Troubleshooting

  -----------------------------------------------------------------------
  Problem                             Suggested check
  ----------------------------------- -----------------------------------
  Startup blocked                     Restore the exact required runtime
                                      artifacts and inspect the backend
                                      error message.

  Tesseract not found                 Check the installation, `PATH`,
                                      `TESSERACT_CMD` and English
                                      language data.

  Failed to fetch                     Confirm the Python server is
                                      running and open the UI through the
                                      matching localhost URL.

  Ollama connection error             Run `ollama list` and confirm the
                                      local Ollama service is running.

  Translation unavailable             Check `/api/status`, confirm the
                                      configured local provider/model and
                                      run `check_translation.py`.

  Unclear OCR output                  Use a clearer image and manually
                                      compare the transcription against
                                      the original.

  Unsupported request                 Use a supported fictional-document
                                      or reference query; refusal is
                                      intentional.
  -----------------------------------------------------------------------

## Limitations and safety

-   This project is not a medical device and has not been clinically
    validated.
-   Use fictional test documents only; the application cannot prove that
    an uploaded document is fictional.
-   It does not provide diagnosis, treatment recommendations,
    prescriptions, drug-interaction checks or dose calculations.
-   The 22-term glossary is educational and does not resolve every
    context-dependent abbreviation.
-   OCR may misread numbers, units, decimal points and table alignment.
    Human verification is mandatory.
-   Retrieved sources can be outdated, incomplete or irrelevant. A
    citation is not proof of clinical correctness.
-   Translation and controlled bilingual templates have not undergone
    independent clinical translation validation.
-   No new fine-tuning was completed in the documented pipeline. Medical
    review and dataset-rights approvals remain pending.
-   Local processing and loopback binding are privacy-oriented design
    choices, not HIPAA, GDPR or DPDP compliance certifications.
-   Do not expose the local development server to the public internet.
-   No claim of zero hallucinations, 99.9% medical accuracy or
    guaranteed two-second response time is made.

## Roadmap (not yet implemented)

1.  Complete independent medical review and provenance/licensing checks
    for candidate datasets.
2.  Finalize and independently review the 100-item Indian abbreviation
    test set.
3.  Complete contamination checks and versioned train/validation/test
    splits.
4.  Fine-tune an SLM only after dataset approval; publish training
    configuration and model lineage.
5.  Evaluate abbreviation resolution and English/Bengali simplification
    on held-out, reviewed data.
6.  Measure factual consistency, omissions, hallucinations, readability,
    peak GPU memory and CPU throughput.
7.  Add a clinician review/approval workflow before considering any
    patient-facing use.
8.  Improve reproducibility with pinned dependencies and documented
    asset acquisition.

## Credits and licensing

**Developer:** Sayan Mandal --- [GitHub](https://github.com/codersayan0)
· [Portfolio](https://codersayan.vercel.app)

MedClarify is an academic SLM healthcare research project. It uses or
builds upon work from the Qwen team, Ollama, SQLite, Tesseract,
NLM/MedlinePlus, RxNorm and the dataset authors referenced in the
research notebooks.

AI coding assistance (ChatGPT) was used during notebook development,
debugging, implementation, test design and documentation. The developer
is responsible for reviewing the code and being able to explain and
reproduce the reported work.

A project-level code licence has not yet been specified. Add a `LICENSE`
file before presenting the repository as openly licensed. Third-party
models, libraries, datasets and reference content retain their own
terms. Repository links do not grant redistribution rights.

------------------------------------------------------------------------

**MedClarify --- local-first medical documentation research with
evidence, safeguards and limitations made explicit.**
