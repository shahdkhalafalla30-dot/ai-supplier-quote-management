CREATE TABLE approvals (
  decision_reason text,
  decided_at timestamp with time zone,
  decision character varying NOT NULL,
  approver_name character varying NOT NULL,
  selected_quote_id uuid NOT NULL,
  request_id uuid NOT NULL,
  id uuid NOT NULL,
  approver_email character varying NOT NULL
);

CREATE TABLE audit_logs (
  operation_reference character varying,
  old_state jsonb,
  new_state jsonb,
  created_at timestamp with time zone,
  actor character varying NOT NULL,
  id uuid NOT NULL,
  action character varying NOT NULL
);

CREATE TABLE purchase_orders (
  quote_id uuid NOT NULL,
  id uuid NOT NULL,
  approval_id uuid NOT NULL,
  issued_at timestamp with time zone,
  supplier_id uuid NOT NULL,
  final_amount numeric NOT NULL,
  currency character varying NOT NULL,
  pdf_path text,
  po_number character varying NOT NULL
);

CREATE TABLE purchase_request_items (
  quantity integer NOT NULL,
  id uuid NOT NULL,
  unit character varying,
  specifications text,
  item_name character varying NOT NULL,
  request_id uuid NOT NULL
);

CREATE TABLE purchase_requests (
  title character varying NOT NULL,
  notes text,
  id uuid NOT NULL,
  estimated_budget numeric,
  created_at timestamp with time zone,
  department character varying NOT NULL,
  target_delivery_date date,
  requested_by character varying NOT NULL,
  category character varying NOT NULL,
  currency character varying,
  status character varying
);

CREATE TABLE quote_files (
  file_hash character varying NOT NULL,
  original_filename character varying NOT NULL,
  file_path text NOT NULL,
  quote_id uuid,
  id uuid NOT NULL,
  received_at timestamp with time zone,
  file_type character varying
);

CREATE TABLE quote_flags (
  message text NOT NULL,
  evidence_snippet text,
  severity text NOT NULL,
  quote_id uuid NOT NULL,
  id uuid NOT NULL,
  flag_code text NOT NULL,
  resolved_by text,
  created_at timestamp with time zone,
  field_name text,
  resolution_note text,
  resolved_at timestamp with time zone,
  is_resolved boolean
);

CREATE TABLE quote_items (
  id uuid NOT NULL,
  total_line_price numeric NOT NULL,
  quote_id uuid NOT NULL,
  item_description character varying NOT NULL,
  request_item_id uuid,
  quantity integer NOT NULL,
  unit_price numeric NOT NULL
);

CREATE TABLE quote_spec_checks (
  id uuid NOT NULL,
  quote_id uuid NOT NULL,
  requirement_id uuid NOT NULL,
  quote_item_id uuid,
  needs_human_review boolean NOT NULL,
  reviewed_at timestamp with time zone,
  created_at timestamp with time zone NOT NULL,
  status text NOT NULL,
  evidence_snippet text,
  evaluation_reason text,
  equivalence_suggestion text,
  human_override_status text,
  human_override_reason text,
  reviewed_by text
);

CREATE TABLE quotes (
  delivery_time character varying,
  warranty_period character varying,
  payment_terms text,
  rfq_invitation_id uuid,
  created_at timestamp with time zone,
  confidence_score numeric,
  evidence_snippets jsonb,
  needs_review boolean,
  vat_amount numeric,
  item_coverage_pct numeric,
  spec_compliance_pct numeric,
  raw_ai_extraction jsonb,
  shipping_cost numeric,
  status character varying,
  review_reason text,
  total_price numeric NOT NULL,
  document_url text NOT NULL,
  quotation_reference character varying,
  currency character varying NOT NULL,
  id uuid NOT NULL,
  discount numeric,
  rfq_id uuid,
  quote_valid_until date,
  request_id uuid NOT NULL,
  supplier_id uuid NOT NULL,
  quotation_date date,
  extraction_mode text
);

CREATE TABLE rfq_invitations (
  id uuid NOT NULL,
  request_id uuid NOT NULL,
  supplier_id uuid NOT NULL,
  sent_at timestamp with time zone,
  deadline_date date,
  status character varying
);

CREATE TABLE rfqs (
  id uuid NOT NULL,
  deadline_date date,
  status character varying,
  sent_at timestamp with time zone,
  supplier_id uuid NOT NULL,
  request_id uuid NOT NULL
);

CREATE TABLE spec_requirements (
  request_item_id uuid NOT NULL,
  id uuid NOT NULL,
  is_mandatory boolean NOT NULL,
  required_value text,
  unit text,
  requirement_text text NOT NULL,
  attribute_name text,
  created_at timestamp with time zone NOT NULL
);

CREATE TABLE suppliers (
  category character varying NOT NULL,
  is_active boolean,
  created_at timestamp with time zone,
  rating numeric,
  phone character varying,
  email character varying NOT NULL,
  name character varying NOT NULL,
  id uuid NOT NULL
);

CREATE TABLE view_quote_comparisons (
  quotation_reference character varying,
  supplier_name character varying,
  evidence_snippets jsonb,
  needs_review boolean,
  open_flags_count bigint,
  request_id uuid,
  supplier_id uuid,
  supplier_rating numeric,
  quote_id uuid,
  total_price numeric,
  discount numeric,
  shipping_cost numeric,
  vat_amount numeric,
  calculated_net_total numeric,
  currency character varying,
  delivery_time character varying,
  warranty_period character varying,
  payment_terms text,
  extraction_mode text,
  review_reason text,
  quote_status character varying,
  confidence_score numeric,
  request_title character varying
);
