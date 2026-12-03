# ProcureFlow — AI Supplier & Quote Management System

An end-to-end automated procurement and supplier quotation management system built for the **Digital Egypt Pioneers Initiative (DEPI)** — *AI & Data Science: AI Automation Workflow with n8n Professional* track.

## Project Overview

**ProcureFlow** automates the complete B2B procurement lifecycle—from purchase request submission and technical specification atomization to automated RFQ dispatch, forensic PDF quote extraction, multi-currency normalization, weighted supplier ranking, and human-in-the-loop Purchase Order (PO) issuance.

The system combines **LLM reasoning (Google Gemini)** for unstructured document understanding with **deterministic code validation (JavaScript & SQL)** to eliminate calculation errors, hidden costs, and AI hallucinations before any financial commitment is approved.

## End-to-End Automation Workflows

* **WF1 — Purchase Request Intake & Deduplication (`POST /webhook/new-purchase-request`):** Validates incoming request payloads and line items, blocks duplicate active submissions (`HTTP 409`), logs initial state transitions in `audit_logs`, and triggers WF2.
* **WF2 — Spec Atomization & RFQ Dispatch (Sub-workflow):** Uses Google Gemini to decompose item specifications into atomic requirements (`spec_requirements`), scores and selects the top 3 active suppliers by category and rating, dispatches RFQs via Gmail, and tracks invitations in `rfq_invitations`.
* **WF3 — Forensic Extraction, Compliance & Ranking (`POST /webhook/supplier-quote-upload` & `Gmail Trigger`):**
  * Verifies `%PDF-` headers and computes **SHA-256** file hashes to prevent duplicate uploads.
  * Stores PDFs in Supabase Storage and extracts structured JSON with verbatim `evidence_snippet` proofs via Gemini.
  * Runs deterministic checks for line-item arithmetic errors, subtotal mismatches, excessive shipping (`>20%`), omitted VAT, and expired quotes (`quote_flags`).
  * Evaluates technical spec compliance (`MET`, `EXCEEDS`, `PARTIAL`, `NOT_MET`, `NOT_STATED`) per atomic requirement (`quote_spec_checks`).
  * Converts all currencies to **USD** via live exchange rates (`Frankfurter API`) and ranks eligible offers using a 100-point weighted model: **40%** Net Price | **25%** Spec Compliance | **15%** Delivery Speed | **10%** Supplier Rating | **10%** Payment Terms.
* **WF4 — Human Approval & Atomic PO Issuance (`POST /webhook/approve-quote`):** Enforces mandatory human approval (and mandatory justification for rejections or flagged quotes), executes an atomic PostgreSQL CTE to generate Purchase Orders (`PO-YYYY-XXXXX`), emails the official HTML PO to the winning supplier, and marks the request `COMPLETED`.
* **Scheduled Timeout Handler (`Schedule Trigger`):** Periodically checks `rfq_invitations` past their `deadline_date` so requests proceed to comparison without deadlocking on unresponsive suppliers.

## Main Features

* **6-Page Interactive Dashboard (`src/app.py`):** Overview analytics pipeline, itemized Purchase Request creation, Supplier directory management, direct PDF Quotation uploads, Human-in-the-Loop Approvals, and Purchase Order tracking.
* **Hybrid AI + Deterministic Forensic Auditing:** Eliminates AI hallucination by verifying every extracted number against verbatim PDF text snippets and mathematical rules.
* **Full Audit Trail:** Logs every request creation, comparison run, human decision, and PO issuance in `audit_logs`.

## System Architecture & Tech Stack

* **Frontend Dashboard:** Streamlit (`Python`, `Pandas`, `psycopg2`, `Requests`)
* **Workflow Orchestration:** n8n (4 Event-Driven Workflows + Scheduled Timeout Handler)
* **AI & LLM Engine:** Google Gemini (`gemini-3.5-flash-lite` / `gemini-3.1-flash-lite-preview`)
* **Database & File Storage:** Supabase (PostgreSQL relational schema + `quotes` Storage Bucket)
* **External Integrations:** Gmail OAuth2 API, Frankfurter Currency Exchange API

## Project Structure

    ai-supplier-quote-management/
    ├── ai-extraction/          # AI prompts, extraction schemas, and forensic validation rules
    ├── database/               # PostgreSQL schema, views, and ERD diagram
    ├── docs/                   # Project documentation, infographic, and team tasks
    ├── n8n-workflows/          # Exported n8n workflow JSON files (WF1–WF4 & Timeout Handler)
    ├── src/                    # Streamlit web application (app.py) & utilities
    ├── tests/                  # Sample quotation PDFs and end-to-end test scenarios
    ├── .env.example            # Environment variables template (no secrets)
    ├── .gitignore              # Ignored local/secret files
    └── README.md               # Project overview and setup guide

## Team Members & Responsibilities

All four team members collaborated jointly on designing the **PostgreSQL/Supabase database schema** and building the **Streamlit dashboard**, alongside dedicated ownership of the n8n automation workflows:

| Team Member | Primary Workflow Ownership | Shared Contributions |
| :--- | :--- | :--- |
| **Seleem Salah** | **WF1** (Request Intake & Deduplication) & **WF2** (Spec Atomization & RFQ Dispatch) | Database Schema & Streamlit Dashboard |
| **Shahd Soliman** | **WF3** (PDF Extraction, Forensic Validation, Spec Compliance & Ranking) | Database Schema & Streamlit Dashboard |
| **Hasnaa Ayman** | **WF3** (PDF Extraction, Forensic Validation, Spec Compliance & Ranking) | Database Schema & Streamlit Dashboard |
| **Ahmed Abdelghany** | **WF4** (Human-in-the-Loop Approval, Rejection & PO Generation) | Database Schema & Streamlit Dashboard |

## Setup & Installation

### 1. Prerequisites
* Python 3.10+
* n8n instance (self-hosted via Docker or n8n Cloud)
* Supabase project (PostgreSQL database + `quotes` storage bucket)
* Google Gemini API key & Gmail OAuth2 credentials

### 2. Clone the Repository

    git clone [https://github.com/shahdkhalafalla30-dot/ai-supplier-quote-management.git](https://github.com/shahdkhalafalla30-dot/ai-supplier-quote-management.git)
    cd ai-supplier-quote-management

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your local credentials (never commit real secrets):

    cp .env.example .env

### 4. Import Database Schema & n8n Workflows
1. Execute the SQL script inside `database/` in your Supabase SQL Editor and create a storage bucket named `quotes`.
2. Import the workflow JSON file from `n8n-workflows/` into n8n, attach your Postgres, Supabase, Gmail, and Google Gemini credentials, and activate the workflow.

### 5. Run the Streamlit Dashboard

    pip install -r requirements.txt
    streamlit run src/app.py

## API Webhooks Overview

| Endpoint | Method | Workflow | Purpose |
| :--- | :--- | :--- | :--- |
| `/webhook/new-purchase-request` | `POST` | WF1 -> WF2 | Validates a new purchase request, checks duplicates, atomizes specs, and dispatches RFQs. |
| `/webhook/supplier-quote-upload` | `POST` | WF3 | Receives multipart PDF upload, hashes file (`SHA-256`), extracts & audits quote data. |
| `/webhook/approve-quote` | `POST` | WF4 | Processes human `APPROVE` or `REJECT` decision and issues the Purchase Order (`PO`). |

## Security & Governance Rules

* **No Secrets in Version Control:** Database passwords, API keys, and OAuth tokens are excluded via `.gitignore` and `.env.example`.
* **Synthetic Data:** Only synthetic supplier and quotation data is used during development and testing.
* **Mandatory Human Sign-Off:** No Purchase Order is generated or dispatched without explicit human approval through the dashboard.
