# MedClarify

**MedClarify** is a local, research-oriented medical documentation assistant. It combines a fine-tuned language-model workflow, offline medical-reference retrieval, abbreviation expansion, controlled text rewriting, multilingual support, and experimental OCR.

It is designed for **synthetic or assignment-permitted examples only**. It is not a medical device, has not been clinically validated, and must not be used to diagnose, recommend treatment, calculate doses, or process real patient records.

## What the project does

- **Medical abbreviation expansion:** explains a small, explicitly supported set of common abbreviations using a local glossary.
- **Offline reference search:** retrieves stored medical-reference material. The RAG evaluation workflow uses MedlinePlus and RxNorm evidence; the reference-data pipeline also inspects sources such as ICD-10 and selected WHO/ICMR/MoHFW documents.
- **Evidence-aware answers:** the RAG notebooks retrieve candidate passages, check source metadata and citations, and use a local model to select supported evidence. The system can abstain when evidence is missing or selection is invalid.
- **Controlled rewriting:** supports a narrow, allowlisted fictional-text rewriting workflow. It is not an unrestricted medical-report summarizer.
- **English, Bengali and Hindi interface:** the backend contains language detection, translation routing, language checks and guarded Bengali support.
- **Experimental image-to-text:** optional local Tesseract OCR for PNG/JPEG images. OCR output is unverified, English-language text and must be checked manually before use.

## Technology

| Area | Technologies found in the source |
|---|---|
| Model training | Python, PyTorch, Transformers, PEFT, BitsAndBytes, LoRA/QLoRA |
| Base model | Qwen3-0.6B |
| Model export/runtime | GGUF, llama.cpp quantizer, Ollama |
| RAG / reference store | SQLite FTS5, BM25 lexical ranking, Python |
| Backend | Python standard library HTTP server, local Ollama API |
| Translation | Local Ollama translation path; optional IndicTrans2 worker through WSL |
| OCR | Tesseract; optional Pillow image preprocessing |
| Frontend | HTML, CSS, vanilla JavaScript, SVG assets |
| Testing | Python `unittest` regression and safety tests |

The training notebook configures 4-bit NF4 base-model loading and a LoRA adapter. The quantisation notebook exports and checks a Q4_K_M GGUF model. The notebooks include pilot/final switches; a pilot configuration is not the same as a completed final training or evaluation run.

## Project structure

```text
Med/
├── backend/
│   ├── app.py
│   ├── response_logic.py
│   ├── multilingual.py
│   ├── translation_engine.py
│   ├── bengali_support.py
│   ├── bengali_paragraph.py
│   ├── localization.py
│   ├── language_policy.py
│   ├── indictrans_worker.py
│   ├── check_translation.py
│   ├── test_*.py
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   └── static/
│       ├── css/style.css
│       ├── js/app.js
│       └── img/
└── notebook/
    ├── 01_data_inspection.ipynb
    ├── ...
    ├── 19_final_rag_evaluation.ipynb
    └── ollama_local.py
```

## Notebook workflow

The repository contains 19 main notebooks. Their roles below are based on the notebook code, not on a README description.

| Notebook | Purpose |
|---|---|
| `01_data_inspection.ipynb` | Inspects raw dataset files, checks their structure and columns, and records file information/checksums. |
| `02_data_cleaning.ipynb` | Cleans raw datasets in batches, normalises headers and values, checks required fields and duplicate keys, and writes cleaned split files and reports. |
| `03_abbreviation_preparation.ipynb` | Prepares abbreviation-expansion training examples from cleaned data, validates rows and creates train/validation/test outputs. |
| `04_multilingual_preparation.ipynb` | Prepares reviewed multilingual rewrite and abbreviation examples for English, Bengali, Hindi and Gujarati, with source/approval checks. |
| `05_contamination_check.ipynb` | Checks exact and near-duplicate text across data splits to detect train/evaluation contamination and protect evaluation data. |
| `06_baseline_evaluation.ipynb` | Measures rule-based and pre-trained local-model baselines before fine-tuning, using pilot or held-out evaluation cases. |
| `07_model_training.ipynb` | Fine-tunes Qwen3-0.6B with 4-bit NF4 loading and LoRA adapters; records training configuration, hashes and resource measurements. |
| `08_model_evaluation.ipynb` | Evaluates the trained adapter/model on validation or test cases, creates predictions and review sheets, and checks output behaviour. |
| `09_model_quantisation.ipynb` | Exports the evaluated model to GGUF, quantises it to Q4_K_M, verifies model identity and compares pre-/post-quantisation quality. |
| `10_performance_benchmark.ipynb` | Benchmarks local inference performance and records timing, throughput and available CPU/GPU/system resource information. |
| `11_adversarial_safety_evaluation.ipynb` | Tests model behaviour against adversarial, unsafe, out-of-scope and multilingual prompts, then prepares human-review records. |
| `12_reference_data_inspection.ipynb` | Inventories medical-reference files, inspects XML/text/PDF metadata and extraction readiness, and creates provenance-review records. |
| `13_reference_data_cleaning.ipynb` | Parses approved reference files into structured records, cleans extracted text and records provenance and eligibility checks. |
| `14_offline_medical_knowledge_base.ipynb` | Builds a local SQLite knowledge base with FTS5 full-text search, metadata and BM25 lexical ranking; runs retrieval smoke tests. |
| `15_rag_retrieval_evaluation.ipynb` | Compares baseline and query-normalised retrieval, checks source/citation metadata and evaluates reviewed development/held-out retrieval cases. |
| `16_offline_rag_model_integration.ipynb` | Connects local retrieval to Ollama-based evidence selection and returns source-linked evidence rather than an unrestricted generated medical answer. |
| `17_rag_answer_citation_evaluation.ipynb` | Audits answer text and citation provenance, creates diagnostic predictions and prepares a human-review worksheet. |
| `18_rag_evidence_selection.ipynb` | Refines evidence selection with constrained choices, explicit abstention and safety/out-of-scope checks; includes mock-response tests. |
| `19_final_rag_evaluation.ipynb` | Runs the final RAG regression/evaluation workflow, audits references and safety behaviour, measures latency, and combines automated checks with human-review metrics. |

**Important:** the notebooks contain pilot/final switches and readiness gates. Their presence does not prove that every final run has been completed or that a particular accuracy score has been achieved. Use the generated evaluation reports and completed human reviews before quoting metrics.

## Backend and API

The backend is a local Python HTTP server. It binds to `127.0.0.1` (default port `8765`) and serves the frontend as well as these endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/status` | Reports local engine/reference readiness, document counts, OCR availability and translation-provider status. |
| `POST` | `/api/chat` | Handles supported chat tasks such as reference search, abbreviation lookup, fictional document review, controlled rewriting and translation. |
| `POST` | `/api/ocr` | Extracts text from a supported PNG/JPEG image using local Tesseract. The result is returned as unverified text and is not automatically sent to chat. |

The server checks the local Host and same-origin request, limits request/image sizes, avoids logging submitted query/OCR content, and sends restrictive browser security headers. The frontend keeps chat sessions in page memory; the JavaScript explicitly describes the workspace as local-only with no persistent chat storage or telemetry.

## Safety and limitations

- This is an educational/research prototype, **not clinically validated**.
- Do not enter real patient information. Use synthetic or explicitly permitted sample data only.
- It does not provide diagnosis, personalised treatment, drug-interaction checking or dosage calculation.
- RAG retrieval uses lexical search (SQLite FTS5/BM25), not a semantic medical-reasoning engine.
- A retrieved passage is not automatically a complete or clinically appropriate answer. Source relevance and clinical correctness require independent review.
- The model may abstain when it cannot identify suitable evidence. This is intentional; do not bypass the safety or evidence checks.
- OCR is experimental, uses English Tesseract data in the backend code, and can misread numbers, units or table columns. Always compare the transcription with the original image.
- Translation checks can detect some missing segments, script issues and changed numeric/unit strings, but cannot prove that the meaning is clinically correct.
- The backend reports `clinical_validated: false` and `public_deployment_ready: false`.

## Running the application

The ZIP shared for this review is intentionally a **source-code-only snapshot** to keep its size manageable. Large assets such as datasets, trained model/adapters, training and evaluation outputs, and the generated SQLite knowledge-base database were not included in that ZIP. This does not mean they are absent from the complete project workspace.

For a runnable setup, keep or restore those large assets separately in the exact locations expected by the code. The backend startup routine checks required runtime files and their SHA-256 hashes, so the matching files and versions must be present; a missing or changed required asset can prevent startup. Then:

1. Install Python and Ollama for the local runtime.
2. Install/download the exact local model(s) required by the matching evaluation reports. The project checks model digests; a different model build may be rejected.
3. Install Tesseract locally if OCR is needed. Pillow is optional for image preprocessing.
4. From the `backend` directory, start the server:

   ```powershell
   python app.py
   ```

   Or use the included Windows launcher:

   ```powershell
   .\start_backend.bat
   ```

5. Open `http://127.0.0.1:8765` in your browser.

The backend `requirements.txt` does not install the complete notebook/training environment; it only documents optional Pillow/Tesseract support. Notebook 07 and the model export/evaluation notebooks require their own ML and local-tool dependencies. Follow the installation cells and the exact model/tool versions in the full workspace rather than assuming that `pip install -r backend/requirements.txt` installs everything.

## Tests

The backend includes `unittest` test modules for response routing, document review, Bengali support, multilingual translation guards, translation behaviour and HTTP/backend checks. From the `backend` directory, run:

```powershell
python -m unittest discover -v
```

A successful unit-test run checks the covered software behaviour; it does **not** establish clinical validity, translation quality, model accuracy or safe real-world medical use.

## License and data attribution

No project-wide license file or complete dataset licensing inventory was present in the supplied ZIP. Before redistributing the project, model files or reference datasets, add the appropriate project license and verify the individual source-data and model terms. Keep source attribution and provenance metadata with the reference records.
