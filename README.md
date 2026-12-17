# Evidence AI – AI-Powered News Verification and Evidence Analysis System

An AI-powered application that analyzes news articles, URLs, pasted text, and individual claims by retrieving relevant web sources and evaluating supporting and contradicting evidence.

## Overview

Evidence AI aims to make information verification easier by combining Large Language Models (LLMs) with web search technology.

The system extracts verifiable claims from submitted content, retrieves relevant evidence using Tavily, and uses Groq-powered AI analysis to assess the available information.

Each claim receives one of four assessment labels:

- **Supported** – Retrieved evidence supports the claim.
- **Contradicted** – Retrieved evidence challenges the claim.
- **Mixed Evidence** – Available sources provide conflicting information.
- **Insufficient Evidence** – Not enough relevant evidence is available.

These assessments are AI-generated and should be independently reviewed.

## Key Features

- **Multiple Input Options:** Submit individual claims, article URLs, or pasted text.
- **Automated Claim Extraction:** Identify verifiable claims from submitted articles.
- **AI-Powered Evidence Analysis:** Use Groq with GPT-OSS 120B to analyze claims against retrieved evidence.
- **Live Web Search:** Retrieve relevant sources through the Tavily API.
- **Balanced Evidence Retrieval:** Search using multiple perspectives to identify supporting and contradicting information.
- **Citation Validation:** Validate references against the retrieved source registry.
- **Analysis History:** Store and retrieve previous verification results.
- **PDF Report Generation:** Generate downloadable verification reports.
- **Search Caching:** Reduce repeated search requests.
- **URL Security Checks:** Include URL validation and SSRF protection.
- **Database Support:** MongoDB with SQLite fallback.
- **Demo Mode:** Provide clearly labelled synthetic results when live search or AI services are unavailable.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite |
| Backend | Python, Flask |
| AI Model | Groq API – GPT-OSS 120B |
| Web Search | Tavily API |
| Database | MongoDB, SQLite |
| PDF Generation | ReportLab |
| Article Extraction | Trafilatura |
| HTTP Requests | Requests |

## System Architecture

```text
             User
               |
               v
       React Frontend
               |
               v
        Flask Backend
               |
       +-------+--------+
       |                |
       v                v
  Claim Extraction   Tavily API
       |             Web Search
       |                |
       +-------+--------+
               |
               v
        Evidence Collection
               |
               v
         Groq API
        GPT-OSS 120B
               |
               v
       Evidence Analysis
               |
               v
      Citation Validation
               |
        +------+------+
        |             |
        v             v
     Database      PDF Report
        |
        v
   Analysis History
```

## Project Structure

```text
EVIDENCEAI/
|
|-- backend/
|   |-- app.py
|   |-- config.py
|   |-- services/
|   |-- database/
|   |-- requirements.txt
|   |-- .env.example
|
|-- frontend/
|   |-- src/
|   |-- public/
|   |-- package.json
|
|-- .gitignore
|-- README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- MongoDB Atlas account (optional if using SQLite fallback)
- Groq API key
- Tavily API key

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd EVIDENCEAI
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file inside the backend directory using `.env.example` as a reference.

Configure the following variables:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b

TAVILY_API_KEY=your_tavily_api_key

MONGODB_URI=your_mongodb_connection_string
DATABASE_NAME=evidence_ai
```

Never commit your actual `.env` file or API credentials to GitHub.

### 4. Run the Backend

From the backend directory:

```bash
python app.py
```

The Flask server runs at:

```text
http://127.0.0.1:5000
```

### 5. Frontend Setup

Open a new terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the local URL displayed by Vite in your browser.

## How It Works

1. The user submits a claim, article URL, or text.
2. The backend extracts verifiable claims when necessary.
3. Tavily retrieves relevant web search results from multiple perspectives.
4. Groq processes the claims and retrieved evidence.
5. The system generates an assessment and associated source references.
6. Citation references are checked against the retrieved source registry.
7. Results are stored for future access.
8. Users can generate PDF reports of their analysis.

## Important Notes

- AI-generated assessments are not guaranteed to be factually correct.
- Citation validation confirms that references exist in the retrieved source registry; it does not independently prove that a source supports a claim.
- Source accessibility does not guarantee source credibility.
- Demo-mode results are synthetic or curated demonstration data and must not be interpreted as live verification.
- API availability and usage limits depend on the respective service providers.

## Future Enhancements

- Improve evidence ranking and source credibility evaluation.
- Enhance detection of misleading and context-dependent claims.
- Add more comprehensive evidence comparison.
- Improve report visualization and user experience.
- Expand multilingual claim analysis.

## Author

**Gouri Nandana K U**

B.Tech Student | Aspiring Software Developer

---

*Evidence AI – Making information verification more accessible through AI and evidence-based analysis.*
