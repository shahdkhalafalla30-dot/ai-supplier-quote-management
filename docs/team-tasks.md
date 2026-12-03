# Team Tasks and Responsibilities

## Project Name
ProcureFlow — AI Supplier & Quote Management System

## Track
Digital Egypt Pioneers Initiative (DEPI) — AI & Data Science: AI Automation Workflow with n8n Professional

## Team Size
4 Members

## Project Goal
Build an end-to-end AI-powered procurement automation platform that manages purchase request intake, atomizes technical specifications, dispatches Requests for Quotation (RFQs), performs forensic PDF quote extraction and compliance auditing, normalizes multi-currency offers, and enforces mandatory human-in-the-loop approval before generating a Purchase Order (PO).

## Shared Team Responsibilities (All 4 Members)
All team members collaborated jointly on the core architecture, database layer, and frontend interface:
* **Database Architecture (`PostgreSQL / Supabase`):** Designed the normalized 11-table relational schema (`purchase_requests`, `purchase_request_items`, `spec_requirements`, `suppliers`, `rfq_invitations`, `quotes`, `quote_items`, `quote_files`, `quote_flags`, `quote_spec_checks`, `approvals`, `purchase_orders`, and `audit_logs`), foreign key constraints, and comparison views.
* **Interactive Dashboard (`Streamlit — src/app.py`):** Built and integrated the 6-page web application (`Overview`, `Purchase Requests`, `Suppliers`, `Quotations`, `Approvals`, and `Purchase Orders`) connected to Supabase and n8n webhooks.
* **End-to-End Integration & Testing:** Validated cross-workflow handoffs using synthetic quotation PDFs and multi-currency test scenarios.

## Individual Workflow Ownership

### 1. Seleem Salah — WF1 & WF2 (Request Intake, Spec Atomization & RFQ Dispatch)
* **WF1 (`POST /webhook/new-purchase-request`):** Implemented payload and line-item validation, duplicate request prevention (`HTTP 409`), initial `PENDING` state logging in `audit_logs`, and sub-workflow triggering.
* **WF2 (Sub-workflow):** Built the Google Gemini specification atomization pipeline (`spec_requirements`), implemented active supplier filtering and scoring by category and rating, automated top-3 supplier RFQ dispatch via Gmail, and tracked invitations in `rfq_invitations`.

### 2. Shahd Soliman & Hasnaa Ayman — WF3 (Forensic Extraction, Compliance & Ranking)
* **Dual-Channel Intake (`Gmail Trigger` & `POST /webhook/supplier-quote-upload`):** Implemented `%PDF-` header validation, `SHA-256` file hashing for deduplication, and automated archival in Supabase Storage (`quotes` bucket).
* **Forensic AI Extraction & Auditing:** Configured Google Gemini to extract pricing, terms, and verbatim `evidence_snippet` citations, paired with deterministic JavaScript checks for line-item arithmetic mismatches, subtotal discrepancies, excessive shipping (`>20%`), omitted VAT, and expired quotes (`quote_flags`).
* **Technical Compliance & Weighted Scoring:** Built the Gemini Specification Compliance Agent (`quote_spec_checks`), integrated live currency conversion to USD via `Frankfurter API`, implemented the 100-point weighted ranking engine (`40%` Price, `25%` Spec Compliance, `15%` Delivery, `10%` Rating, `10%` Payment Terms), and configured the scheduled timeout handler for expired RFQ deadlines.

### 3. Ahmed Abdelghany — WF4 (Human-in-the-Loop Approval & Atomic PO Generation)
* **Approval & Rejection Gateway (`POST /webhook/approve-quote`):** Built request state guards ensuring only `COMPARING` requests can be decided and enforcing mandatory written justifications for rejections or flagged quotations (`needs_review`).
* **Atomic Purchase Order Issuance:** Implemented the transactional PostgreSQL CTE to update request/quote statuses, record approver decisions in `approvals`, generate unique PO numbers (`PO-YYYY-XXXXX`), dispatch formatted HTML Purchase Orders to winning suppliers via Gmail, and write final `audit_logs` records.

## Collaboration Rules
* Coordinate any schema or webhook payload modifications across all team members before deployment.
* Use feature branches and Pull Requests on GitHub to review changes prior to merging into `main`.
* Test each workflow independently with synthetic data before running end-to-end integration tests.
* Keep documentation (`docs/`), workflow exports (`n8n-workflows/`), and `README.md` synchronized with the latest codebase.

## Security & Governance Rules
* **Zero Hardcoded Secrets:** Never commit database passwords, API keys, or OAuth tokens to GitHub (use `.env.example` and `.gitignore`).
* **Synthetic Data Only:** Use synthetic supplier profiles and test quotation PDFs during development and demonstration.
* **Mandatory Human Sign-Off:** No Purchase Order may be generated or dispatched without explicit human approval through the Streamlit dashboard.

## Current Status
Implementation, end-to-end testing, project documentation, and executive infographic are complete and ready for final DEPI submission.
