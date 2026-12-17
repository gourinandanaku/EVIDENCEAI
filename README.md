# Evidence AI — AI-Powered News Verification and Evidence Analysis System

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![React 18](https://img.shields.io/badge/React-18-61dafb.svg)](https://reactjs.org/)
[![Vite](https://img.shields.io/badge/Vite-5-646cff.svg)](https://vitejs.dev/)
[![Anthropic Claude](https://img.shields.io/badge/AI-Anthropic%20Claude-8a2be2.svg)](https://anthropic.com/)
[![Tavily Search](https://img.shields.io/badge/Search-Tavily%20API-green.svg)](https://tavily.com/)
[![ReportLab](https://img.shields.io/badge/PDF-ReportLab-orange.svg)](https://www.reportlab.com/)

**Evidence AI** is a production-minded news verification and factual evidence analysis platform designed as a final-year B.Tech Computer Science capstone project. Unlike simplistic LLM wrappers that treat AI answers as unquestionable proof, Evidence AI isolates verifiable claims from news content, retrieves authentic web evidence from independent search indices, cross-examines supporting vs. refuting evidence, enforces **strict citation integrity** (zero hallucinated source links), and generates publication-quality PDF dossiers.

---

## Table of Contents
1. [Problem Statement](#problem-statement)
2. [Project Objectives](#project-objectives)
3. [Key Novelties & Technical Safeguards](#key-novelties--technical-safeguards)
4. [Architecture & Workflow](#architecture--workflow)
5. [Database Schema](#database-schema)
6. [Technology Stack](#technology-stack)
7. [API Endpoints](#api-endpoints)
8. [Setup & Installation (Windows PowerShell)](#setup--installation-windows-powershell)
9. [Configuration & Environment Variables](#configuration--environment-variables)
10. [Running the Application](#running-the-application)
11. [Evaluation Benchmark](#evaluation-benchmark)
12. [Automated Testing](#automated-testing)
13. [Project Demonstration Guide](#project-demonstration-guide)
14. [Limitations & Future Enhancements](#limitations--future-enhancements)

---

## Problem Statement
The proliferation of digital misinformation, deepfakes, and clickbait headlines presents a significant challenge to democratic institutions, public health, and societal cohesion. Standard language models (LLMs) frequently generate "hallucinations"—confidently asserting fabricated facts or non-existent URLs and citations. 

**Evidence AI solves this fundamental flaw by requiring that every factual assessment be grounded strictly in retrieved, verifiable evidence records with genuine URLs, published dates, and domain provenance.**

---

## Project Objectives
1. **Verifiable Claim Extraction**: Automatically isolate specific, independently testable factual assertions from unstructured article text while discarding mere opinions or rhetoric.
2. **Balanced Dual-Angle Web Retrieval**: Execute dual-angle queries via Tavily (affirmative + counter-evidence queries) to prevent confirmation bias.
3. **Four-Class Factual Classification**: Categorize each claim into one of four mutually exclusive, standardized assessment categories:
   - `Supported`
   - `Contradicted`
   - `Mixed Evidence`
   - `Insufficient Evidence`
4. **Citation Audit & Zero-Hallucination Enforcement**: Enforce a backend audit ensuring that every source cited by Claude maps 1:1 to an actual retrieved passage.
5. **Downloadable PDF Dossiers**: Programmatically compile publication-grade verification reports with metadata, findings, source links, and academic disclaimers.
6. **Dual-Mode Persistence**: Provide native support for MongoDB Atlas with an automatic, zero-configuration local SQLite fallback.

---

## Key Novelties & Technical Safeguards

- **SSRF (Server-Side Request Forgery) Defense**: Prevents malicious users from submitting URLs pointing to `localhost`, loopback addresses (`127.0.0.1`, `::1`), RFC 1918 private subnets (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), or cloud metadata endpoints (`169.254.169.254`). Validates every redirect hop dynamically.
- **Prompt Injection Isolation**: Retrieved web content is enclosed within strict `<evidence_passage>` XML tags with explicit system instructions prohibiting the model from treating external web content as executable directives.
- **Certainty Downgrade Protection**: If Claude assigns a "Supported" or "Contradicted" verdict but the cited sources fail citation verification, Evidence AI automatically downgrades the claim to "Insufficient Evidence" and logs a clear caveat.
- **Cost & API Optimization**: Multi-claim batched analysis in a single Claude request, Tavily result caching, stable SHA-256 query hashing, rate-limit backoff with jitter, and token-based cost tracking.

---

## Architecture & Workflow

```mermaid
graph TD
    User([User: Claim, URL, or Text]) --> Frontend[React + Vite Frontend Dashboard]
    Frontend -->|POST /api/analyze| Backend[Flask REST API Server]
    
    Backend --> SSRF{Input Type?}
    SSRF -->|URL| ArticleService[ArticleService: SSRF Validation + Trafilatura]
    SSRF -->|Claim/Text| Verifier[VerificationService Pipeline]
    ArticleService --> Verifier
    
    Verifier --> ClaimExtract[ClaudeService: Claim Extraction]
    ClaimExtract --> SearchService[SearchService: Tavily Web Search]
    
    SearchService --> CacheCheck{Cache Hit?}
    CacheCheck -->|Yes| CachedRes[Return Cached Passages]
    CacheCheck -->|No| TavilyAPI[Tavily Search API Dual Queries]
    TavilyAPI --> SearchCache[(MongoDB / SQLite Cache)]
    
    CachedRes --> EvidenceRegistry[Assemble Evidence Registry]
    SearchCache --> EvidenceRegistry
    
    EvidenceRegistry --> ClaudeEval[ClaudeService: Multi-Claim Batched Verification]
    ClaudeEval --> CitationService[CitationService: Citation Validation & Audit]
    
    CitationService --> Persistence[(MongoDB Atlas / SQLite Database)]
    Persistence --> Response[Structured JSON Response]
    Response --> Frontend
    
    Frontend --> PDFAction[Download PDF Report]
    PDFAction -->|GET /api/analyses/:id/report| ReportService[ReportLab PDF Engine]
    ReportService --> PDFFile[Downloadable PDF Dossier]
```

---

## Database Schema

Evidence AI supports **MongoDB Atlas** with an automatic fallback to embedded **SQLite** (`evidence_ai.db`).

### Collections / Tables
1. **`analyses`**
   - `_id` / `id` (String): Unique 24-hex identifier
   - `input_type` (String): `"claim"`, `"url"`, or `"text"`
   - `original_input` (String): Raw user input
   - `article_title` (String): Parsed or user-provided headline
   - `article_url` (String): Validated source URL (if applicable)
   - `status` (String): `"completed"` or `"failed"`
   - `created_at` (ISO8601 Timestamp)
   - `completed_at` (ISO8601 Timestamp)
   - `summary` (String): Executive summary of findings
   - `model_used` (String): Active Claude model
   - `total_tokens` (Integer): Total prompt and completion tokens
   - `estimated_cost_usd` (Float): Computed cost in USD

2. **`claims`**
   - `_id` / `id` (String)
   - `analysis_id` (String): Foreign reference to parent analysis
   - `claim_text` (String): Standalone factual assertion
   - `claim_type` (String): `"factual"`, `"statistical"`, `"event"`, etc.
   - `assessment` (String): `"Supported"`, `"Contradicted"`, `"Mixed Evidence"`, `"Insufficient Evidence"`
   - `explanation` (String): Synthesis justifying the classification
   - `supporting_source_ids` (Array of Strings): Validated IDs (e.g. `["s1", "s2"]`)
   - `contradicting_source_ids` (Array of Strings)
   - `limitations` (Array of Strings)
   - `uncertainty_notes` (String)

3. **`evidence`**
   - `_id` / `id` (String)
   - `analysis_id` (String)
   - `claim_id` (String)
   - `source_url` (String): Verifiable public web URL
   - `source_domain` (String): Extracted domain
   - `source_title` (String): Page title
   - `excerpt` (String): Extracted verbatim passage
   - `published_at` (String): Extracted publication date
   - `retrieved_at` (ISO8601 Timestamp)
   - `relation` (String): `"supporting"`, `"contradicting"`, or `"unverified"`

4. **`search_cache`**
   - `cache_key` (String, Primary Key): SHA-256 hash of query & parameters
   - `data_json` / `data` (Object): Cached search results or analysis ID
   - `created_at` (ISO8601 Timestamp)
   - `expires_at` (ISO8601 Timestamp)

---

## Technology Stack

- **Frontend**: React 18, Vite 5, Plain CSS (Investigative & Academic Theme), Semantic HTML5.
- **Backend**: Python 3.10+, Flask, Flask-CORS, python-dotenv.
- **AI Engine**: Anthropic Claude API (Official `anthropic` Python SDK; configurable via `CLAUDE_MODEL`).
- **Search Engine**: Tavily Search API (Official `tavily-python` SDK).
- **Web Extraction**: Trafilatura, Requests.
- **Database**: PyMongo (MongoDB Atlas) + Embedded SQLite fallback.
- **PDF Generation**: ReportLab.
- **Testing & Benchmark**: Pytest, Custom evaluation script.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health, active Claude model, DB status, and limits |
| `POST` | `/api/analyze` | Initiates verification (`input_type`: `claim` \| `url` \| `text`) |
| `GET` | `/api/analyses` | Retrieves paginated history of past verifications |
| `GET` | `/api/analyses/<id>` | Retrieves single analysis dossier with verified claims and evidence |
| `DELETE` | `/api/analyses/<id>` | Deletes an analysis record and associated claims |
| `GET` | `/api/analyses/<id>/report`| Generates and streams downloadable ReportLab PDF dossier |

---

## Setup & Installation (Windows PowerShell)

### Prerequisites
- Python 3.10 or newer (tested on Python 3.13)
- Node.js v18+ and npm (tested on Node v22, npm 11)

### 1. Backend Setup
Open Windows PowerShell:
```powershell
cd c:\Users\gouri\OneDrive\Desktop\EVIDENCEAI\backend

# (Optional) Create virtual environment:
# python -m venv venv
# .\venv\Scripts\Activate.ps1

# Install Python requirements
pip install -r requirements.txt
```

### 2. Frontend Setup
In another terminal:
```powershell
cd c:\Users\gouri\OneDrive\Desktop\EVIDENCEAI\frontend

# Install npm packages
npm install
```

---

## Configuration & Environment Variables

Create or edit `backend/.env`:
```env
# Server
PORT=5000
FLASK_DEBUG=True
FLASK_SECRET_KEY=development-secret-key-evidence-ai

# Anthropic Claude API (Add your key to test live Claude calls)
ANTHROPIC_API_KEY=
CLAUDE_MODEL=claude-3-5-sonnet-20241022

# Tavily Search API (Add your key to test live web search)
TAVILY_API_KEY=

# MongoDB Connection String (Leave empty to use automatic SQLite fallback)
MONGODB_URI=
DATABASE_NAME=evidence_ai

# Limits & Controls
MAX_CLAIMS_PER_ARTICLE=5
MAX_SEARCH_RESULTS_PER_CLAIM=4
MAX_OUTPUT_TOKENS=2048
CACHE_TTL_HOURS=24
```

> [!NOTE]
> If `ANTHROPIC_API_KEY` or `TAVILY_API_KEY` are left blank, Evidence AI operates seamlessly in **Mock/Dev Mode**, enabling full UI inspection, unit testing, and workflow validation without requiring API credentials.

---

## Running the Application

### 1. Start the Flask Backend
```powershell
cd c:\Users\gouri\OneDrive\Desktop\EVIDENCEAI\backend
python app.py
```
*Backend will start on `http://localhost:5000`.*

### 2. Start the Vite React Frontend
```powershell
cd c:\Users\gouri\OneDrive\Desktop\EVIDENCEAI\frontend
npm run dev
```
*Frontend will start on `http://localhost:5173`.*

Open your browser and navigate to `http://localhost:5173`.

---

## Evaluation Benchmark

Evidence AI includes a dedicated evaluation benchmark to measure fact-checking performance against a curated, multi-domain ground-truth dataset (`backend/evaluation/dataset.json`).

Run the evaluation script:
```powershell
cd c:\Users\gouri\OneDrive\Desktop\EVIDENCEAI\backend
python evaluation/evaluate.py --limit 8
```

### Metrics Measured:
- **Four-Class Accuracy**: Percentage of correct classifications across `Supported`, `Contradicted`, `Mixed Evidence`, and `Insufficient Evidence`.
- **Per-Class Precision, Recall, and F1-Score**.
- **Macro F1-Score**.
- **Citation Precision**: Proportion of citations that reference genuine, verified source passages.
- **Evidence Coverage**: Percentage of claims backed by retrieved external passages.
- **Latency & API Cost**: Processing duration and estimated Anthropic token expenditure.
- **Confusion Matrix**: Full breakdown of actual vs. predicted classifications.

---

## Automated Testing

Run the comprehensive pytest suite:
```powershell
cd c:\Users\gouri\OneDrive\Desktop\EVIDENCEAI\backend
python -m pytest tests/ -v
```

### Included Test Modules:
- `test_security_ssrf.py`: Tests private IP range blocking, loopback rejection, cloud metadata protection, and protocol filtering.
- `test_citations.py`: Tests source linking, hallucinated citation filtering, and certainty downgrades.
- `test_search_cache.py`: Tests query normalization, SHA-256 cache keys, and cache hit/miss behavior.
- `test_verification.py`: End-to-end pipeline execution for single claims.
- `test_report.py`: Tests ReportLab PDF compilation and valid binary stream generation.
- `test_api.py`: Tests all REST API endpoints (`/api/health`, `/api/analyze`, `/api/analyses`, `/api/analyses/:id`, delete, and PDF report stream).

---

## Project Demonstration Guide

1. **Verify a Single Claim**:
   - Select the **Verify a Claim** tab.
   - Click one of the example pills (e.g. *"Exoplanet K2-18 b"*).
   - Click **Analyze Evidence**.
   - Watch the multi-stage progress indicator: parsing claims $\rightarrow$ retrieving evidence $\rightarrow$ cross-examining $\rightarrow$ validating citations.
   - Inspect the resulting assessment badge (`Supported`), explanation, and verified supporting source cards with clickable links.

2. **Test Citation Integrity**:
   - Observe the `Citation Precision` indicator in the summary dossier header.
   - Check the `[s1]`, `[s2]` badges linking directly to retrieved passages.

3. **Download PDF Report**:
   - Click **Download PDF Report**.
   - Open the generated PDF to review the executive summary, claim cards, clickable references, and academic methodology disclaimer.

4. **Review History**:
   - Click the **History** button in the navigation bar.
   - Open or delete past analyses stored in the database.

---

## Limitations & Future Enhancements

- **Dynamic Web Index Freshness**: The quality of verification depends on the index coverage of the underlying search provider.
- **Paywalled News**: Articles behind subscription paywalls may yield limited excerpt text.
- **Future Work**: Integration of multimodal verification (fact-checking image claims via vision models) and claim timeline graphs for unfolding breaking news events.
