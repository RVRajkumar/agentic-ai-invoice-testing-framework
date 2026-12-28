# Agentic AI Invoice Processing QA Framework

An end-to-end invoice-processing agent and a dedicated QA framework for validating workflow execution, business decisions, extraction quality, and AI-generated values.

This project explores how to test an AI-enabled workflow not only for functional correctness, but also for trace consistency, business-rule behavior, and the reliability of LLM-based invoice extraction.

## Overview

The invoice agent processes an invoice through four main stages:

**Extract → Match → Decide → Act**

The QA framework evaluates the resulting execution trace and AI extraction output using validation utilities and automated tests.


## Architecture

GitHub renders Mermaid diagrams directly in Markdown, so the architecture below will appear as a visual diagram on the repository page.

### End-to-End System Architecture

```mermaid
flowchart TB
    subgraph INPUTS["1. Inputs"]
        INV["Invoice<br/>Text / Structured Data / Digital PDF"]
        PO["Purchase Order"]
        GR["Goods Receipt"]
    end

    subgraph AGENT["2. Agentic AI Invoice Processing"]
        EXT["Invoice Extractor"]
        LLM["LLM Extraction Client"]
        OLLAMA["Ollama<br/>Qwen 2.5 1.5B"]
        MATCH["Matching Engine<br/>Invoice ↔ PO ↔ Goods Receipt"]
        DECIDE["Decision Engine"]
        DECISION{"Decision"}
        ACT["Action Executor"]
        MOCK["Mock Payment API"]
        TRACE[("Execution Trace")]
    end

    subgraph QA["3. Quality Assurance & AI Evaluation"]
        TV["Trace Validator<br/>Stages / Decision / Action / Status"]
        DR["Defect Reporter<br/>Defect Evidence & Recommendations"]
        QAP["QA Pipeline"]
        AIE["AI Extraction Evaluator"]
        HD["Hallucination / Grounding Detector"]
        QARES["QA Results & Reports"]
    end

    INV --> EXT
    EXT -. "LLM-based extraction" .-> LLM
    LLM <--> OLLAMA
    EXT --> MATCH
    PO --> MATCH
    GR --> MATCH
    MATCH --> DECIDE
    DECIDE --> DECISION
    DECISION -->|"APPROVE"| ACT
    DECISION -->|"HOLD"| ACT
    DECISION -->|"ESCALATE"| ACT
    ACT --> MOCK
    ACT --> TRACE

    TRACE --> TV
    TV --> DR
    TV --> QAP
    QAP --> QARES
    AIE --> QAP
    HD --> QAP
    INV -. "Expected / source data" .-> AIE
    INV -. "Source grounding" .-> HD
    EXT -. "Extracted fields" .-> AIE
    EXT -. "Extracted values" .-> HD
    DR --> QARES

    classDef input fill:#e8f1ff,stroke:#4778b8,color:#16365c;
    classDef agent fill:#e7f6ec,stroke:#43845b,color:#174b2a;
    classDef llm fill:#f3eaff,stroke:#8660b3,color:#43256a;
    classDef qa fill:#fff3dd,stroke:#b8863b,color:#5e4013;
    classDef result fill:#e8f7f7,stroke:#438c8c,color:#174b4b;

    class INV,PO,GR input;
    class EXT,MATCH,DECIDE,DECISION,ACT,MOCK,TRACE agent;
    class LLM,OLLAMA llm;
    class TV,DR,QAP,AIE,HD qa;
    class QARES result;
```

### Testing, Containerization & CI Architecture

```mermaid
flowchart LR
    DEV["Developer / Local Project"]
    SRC["Python Source<br/>agent / api / utils"]
    TESTS["Pytest Test Suite"]
    RESULT["Test Results"]

    subgraph DOCKER["Docker"]
        IMAGE["Build Image<br/>Dockerfile + requirements.txt"]
        CONTAINER["Run Framework Tests<br/>in Container"]
    end

    subgraph GHA["GitHub Actions CI"]
        PUSH["Git Push / Pull Request"]
        CHECKOUT["Checkout Repository"]
        PY["Setup Python 3.14"]
        DEPS["Install Dependencies"]
        CI_TEST["Run Full Pytest Suite"]
        STATUS["CI Pass / Fail"]
    end

    DEV --> SRC
    SRC --> TESTS
    TESTS --> RESULT

    SRC --> IMAGE
    IMAGE --> CONTAINER
    CONTAINER --> RESULT

    DEV --> PUSH
    PUSH --> CHECKOUT
    CHECKOUT --> PY
    PY --> DEPS
    DEPS --> CI_TEST
    CI_TEST --> STATUS
    CI_TEST -. "Tests source and QA logic" .-> TESTS
```

### What Each Layer Does

| Layer | Responsibility |
|---|---|
| Inputs | Provides invoice content, purchase order, and goods receipt data |
| Invoice Agent | Extracts invoice fields, matches records, decides the outcome, and performs a simulated action |
| Ollama / Qwen | Provides local LLM-based invoice extraction when configured |
| Mock Payment API | Simulates downstream actions; no real payments are made |
| Execution Trace | Records agent stages, decisions, statuses, and actions for QA review |
| Trace Validator | Checks that the execution trace follows expected stages and action/decision rules |
| Defect Reporter | Produces defect details, evidence, and recommendations for detected issues |
| QA Pipeline | Combines trace validation and AI quality checks into QA evaluation |
| AI Evaluator | Compares extracted values with expected invoice data |
| Hallucination Detector | Checks whether extracted values are supported by the source invoice |
| Docker | Packages the project and dependencies for repeatable test execution |
| GitHub Actions | Installs dependencies and runs the pytest suite automatically on push and pull request |


## Workflow Architecture

### Invoice Processing

1. **Extract** — Extract required invoice fields from structured input or text. The extractor supports label variations and numeric normalization; the agent also accepts digital PDF invoice paths.
2. **Match** — Compare invoice information against the supplied purchase order and goods receipt.
3. **Decide** — Apply business rules and return one of the supported decisions: `APPROVE`, `HOLD`, or `ESCALATE`.
4. **Act** — Execute the decision through an action executor and mock payment API, then record the result in an execution trace.

### QA Pipeline

The QA utilities work with the agent's output to:

- Validate execution stages, sequence, statuses, decisions, and action consistency.
- Identify failures in the execution trace.
- Generate defect reports with reasons and recommendations.
- Evaluate AI extraction results against expected data.
- Detect extracted values that are unsupported by the original invoice text.
- Exercise extraction and processing across invoice-format variations and edge cases.

## Features

- Agent workflow with Extract, Match, Decide, and Act stages
- Invoice field extraction and validation
- Text-based invoice parsing with common field-label variations
- Numeric value normalization for amounts and tax
- Purchase order and goods receipt matching
- Business decision engine with `APPROVE`, `HOLD`, and `ESCALATE` outcomes
- Mock action execution without real payment processing
- Structured execution traces
- Trace validation and decision/action consistency checks
- Defect reporting that distinguishes certain expected business exceptions from software defects
- Ollama integration for LLM-based invoice extraction
- AI extraction evaluation and hallucination/unsupported-value checks
- Digital PDF text extraction using PyMuPDF
- Automated unit, integration, error-handling, and QA tests
- Docker-based test execution
- GitHub Actions CI workflow

## Technology Stack

| Technology | Usage |
|---|---|
| Python | Agent, QA utilities, and tests |
| Pytest | Automated test suite |
| Ollama | Local LLM inference for invoice extraction |
| Qwen 2.5 1.5B | Default local extraction model |
| Requests | HTTP client for Ollama |
| PyMuPDF | Text extraction from digital PDFs |
| Docker | Containerized execution |
| GitHub Actions | Continuous Integration |

## Repository Structure

```text
agentic_ai_invoice_testing_framework/
├── agent/
│   ├── invoice_agent.py
│   ├── invoice_extractor.py
│   ├── matching_engine.py
│   ├── decision_engine.py
│   ├── action_executor.py
│   └── llm_client.py
├── api/
│   └── mock_payment_api.py
├── utils/
│   ├── pdf_extractor.py
│   ├── trace_validator.py
│   ├── defect_reporter.py
│   ├── qa_pipeline.py
│   ├── ai_evaluator.py
│   └── hallucination_detector.py
├── tests/
│   ├── test_invoice_agent.py
│   ├── test_invoice_extractor.py
│   ├── test_matching_engine.py
│   ├── test_business_rules.py
│   ├── test_action_executor.py
│   ├── test_trace_validator.py
│   ├── test_defect_reporter.py
│   ├── test_agent_qa_integration.py
│   ├── test_ai_extraction_evaluation.py
│   ├── test_ai_hallucination.py
│   ├── test_hallucination_detector.py
│   ├── test_invoice_format_robustness.py
│   ├── test_llm_client.py
│   ├── test_mock_payment_api.py
│   └── test_pdf_extractor.py
├── .github/
│   └── workflows/
│       └── pytest.yml
├── test_ollama_connection.py
├── Dockerfile
├── .dockerignore
├── .gitignore
├── requirements.txt
└── pytest.ini
```

## Requirements

- Python 3.14
- Git
- Docker (optional, for containerized test execution)
- Ollama (needed for local LLM inference workflows)

## Setup and Run Locally

Clone the repository (replace the URL below with your GitHub repository URL):

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd agentic_ai_invoice_testing_framework
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the full test suite:

```bash
python -m pytest
```

## Local Ollama Setup

Install and start Ollama, then pull the configured model:

```bash
ollama pull qwen2.5:1.5b
```

The LLM client supports environment-based configuration. Defaults are the local Ollama endpoint and the `qwen2.5:1.5b` model.

PowerShell example:

```powershell
$env:OLLAMA_BASE_URL = "http://localhost:11434"
$env:OLLAMA_MODEL = "qwen2.5:1.5b"
```

A standalone connectivity/extraction example is available in `test_ollama_connection.py`.

## Docker

Build the image:

```bash
docker build -t agentic-ai-invoice-qa .
```

Run the test suite inside the container:

```bash
docker run --rm agentic-ai-invoice-qa
```

If the container needs to connect to Ollama running on the Windows host, pass the host endpoint:

```powershell
docker run --rm -e OLLAMA_BASE_URL=http://host.docker.internal:11434 agentic-ai-invoice-qa
```

## Continuous Integration

The GitHub Actions workflow at `.github/workflows/pytest.yml` runs on:

- Pushes
- Pull requests
- Manual workflow dispatch

It checks out the repository, sets up Python 3.14, installs `requirements.txt`, and runs the complete pytest suite.

## Test Coverage Areas

The test modules cover:

- Invoice agent processing and stage behavior
- Extraction and input validation
- Matching engine and business rules
- Action execution and mock payment API behavior
- Trace validation and defect reporting
- Integration of the agent with the QA pipeline
- AI extraction evaluation and hallucination-related checks
- Invoice format robustness
- LLM client response and error handling
- PDF extraction behavior

**Validation result recorded during project development:** 280 tests passed locally and 280 tests passed in Docker. GitHub Actions should be checked after the first push to confirm the hosted CI run.

## Scope and Limitations

- Payment-related actions use a mock API; the project does not make real payments.
- LLM extraction requires a running Ollama service and the configured local model.
- PDF support extracts embedded text from digital PDFs.
- Scanned or image-only PDFs that require OCR are not supported by the current PDF extractor.
- This is a QA/portfolio project and not a production financial-processing system.

## Project Objective

Demonstrate an agentic invoice-processing workflow alongside a QA framework that checks execution correctness, business-rule outcomes, trace consistency, and AI extraction reliability.

**Focus areas:** SDET • Test Automation • Agentic AI • AI Quality Engineering
