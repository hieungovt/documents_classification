-- =============================================================
-- 04_load_data.sql  |  Load tickets.csv + chunked docs
-- =============================================================

USE WAREHOUSE AI_WH;
USE DATABASE AI_DB;
USE SCHEMA CORTEX_DEMO;

-- ---------------------------------------------------------------
-- 1. Load structured tickets from @tickets_stage
-- ---------------------------------------------------------------
-- Run this AFTER uploading the file:
--   PUT file://data/tickets.csv @tickets_stage AUTO_COMPRESS=FALSE;

COPY INTO TICKETS (ticket_id, subject, body, queue, language, sentiment_label)
FROM (
    SELECT
        $1::VARCHAR(20),   -- ticket_id
        $2::VARCHAR(500),  -- subject
        $3::TEXT,          -- body
        $4::VARCHAR(50),   -- queue  ← label column
        $5::VARCHAR(10),   -- language
        $6::VARCHAR(20)    -- sentiment_label
    FROM @tickets_stage/tickets.csv
)
FILE_FORMAT = (
    TYPE            = 'CSV'
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    SKIP_HEADER     = 1
    EMPTY_FIELD_AS_NULL = TRUE
    ENCODING        = 'UTF-8'
)
ON_ERROR = 'CONTINUE';

-- Verify row count (expect 200)
SELECT COUNT(*) AS ticket_count FROM TICKETS;

-- Label distribution (should reflect 4 queues)
SELECT queue, COUNT(*) AS n FROM TICKETS GROUP BY queue ORDER BY n DESC;

-- ---------------------------------------------------------------
-- 2. Load unstructured document chunks into DOC_CHUNKS
--    (Chunks are inserted as VALUES here for portability.
--     In production, parse files via Snowpark or Cortex Parse Document.)
-- ---------------------------------------------------------------

INSERT INTO DOC_CHUNKS (source_file, section, chunk_text) VALUES

-- SOPs.txt chunks --
('SOPs.txt', 'Section 1.1 - Password Reset',
 'When a customer reports being unable to log in or states their password reset link has expired: verify customer identity by asking for the registered email address and account creation date. Initiate a new password reset from Admin > Users > Reset Password. The reset link expires after 60 minutes. If the customer cannot receive reset emails, escalate to the Technical team.'),

('SOPs.txt', 'Section 1.2 - Locked Accounts',
 'Accounts are automatically locked after 5 failed login attempts within 15 minutes. To unlock: Admin > Users > Search by email > Account Status > Unlock. Log the unlock action with timestamp and agent ID. If locked due to suspected unauthorized access, flag it for the Security team.'),

('SOPs.txt', 'Section 1.3 - 2FA Issues',
 'If the customer reports not receiving SMS OTP, verify phone number is correct in their profile. Check the correct country code. If SMS delivery is delayed, offer TOTP authenticator app as alternative. Backup codes can be regenerated from Admin > Users > 2FA > Regenerate Backup Codes.'),

('SOPs.txt', 'Section 1.4 - SSO Troubleshooting',
 'SSO failures are usually caused by Identity Provider misconfigurations or certificate expiry. Ask the customer for the error message from the IdP. Common fix: re-upload the SAML metadata in Settings > Authentication > SSO. Escalate persistent SSO issues to Engineering with the full SAML trace.'),

('SOPs.txt', 'Section 1.5 - Account Ownership Transfer',
 'Requires written consent from the current account owner. New owner must verify identity with government-issued ID. Process: Admin > Account > Transfer Ownership. Timeline: 3–5 business days.'),

('SOPs.txt', 'Section 1.6 - Suspension Appeals',
 'Review suspension reason in Admin > Users > Suspension Log. Payment failure suspensions: coordinate with Billing. Policy violations require escalation to Trust & Safety team. SLA for suspension appeal review: 2 business days.'),

('SOPs.txt', 'Section 1.7 - Data Privacy Requests',
 'GDPR Article 17 right to erasure must be completed within 30 days. CCPA right to know: export all user data within 45 days. Log all data requests with timestamp, regulation, and agent ID. Forward to the Legal/Privacy team using the dedicated privacy ticket queue.'),

('SOPs.txt', 'Section 2.1 - Duplicate Charge Resolution',
 'Verify the duplicate charge in Admin > Billing > Transactions. If confirmed: initiate refund from Billing > Refunds > New Refund. Credit card refund timeline: 5–7 business days. Bank transfer refunds may take up to 14 business days.'),

('SOPs.txt', 'Section 2.2 - Subscription Cancellation and Refunds',
 'Customers must cancel before renewal date to avoid the next charge. Partial refunds (pro-rated) available within 7 days of billing cycle start. After 7 days, no refund for the current billing cycle. Process: Billing > Subscriptions > Customer > Cancel / Adjust.'),

('SOPs.txt', 'Section 2.3 - Failed Payment Handling',
 'System retries payment after 3 days then again after 7 days. If all retries fail, account is downgraded to free tier automatically. Notify customer at each retry failure. To re-activate: customer must update payment method in Account > Billing > Payment Method.'),

('SOPs.txt', 'Section 2.4 - Invoice Corrections',
 'Wrong billing address or VAT number: issue corrected invoice from Billing > Invoices > Edit. Corrected invoices are sent automatically by email. For multi-currency billing, ensure customer region is correctly set in their profile.'),

('SOPs.txt', 'Section 2.5 - Loyalty Points',
 'Points are credited within 72 hours of a successful purchase. If points are missing after 72 hours, manually credit via Admin > Loyalty > Adjust Points. Points cannot be transferred between accounts.'),

('SOPs.txt', 'Section 3.1 - Lost or Delayed Packages',
 'Check tracking information in Admin > Orders > Tracking. If no movement for 7 business days, initiate a carrier trace request. For orders marked as delivered but not received: file a non-delivery claim. Resolution timeline: 7–14 business days. If carrier confirms loss, issue full refund or replacement within 2 business days.'),

('SOPs.txt', 'Section 3.2 - Damaged Product on Arrival',
 'Ask customer to provide photos of the damage and the packaging. Issue immediate replacement from Admin > Orders > Replacement. If product is out of stock: process full refund immediately. Do not ask the customer to return a damaged item unless required for insurance.'),

('SOPs.txt', 'Section 3.3 - Wrong Item Delivered',
 'Log error in Admin > Orders > Discrepancy Log. Arrange prepaid return label via Shipping > Return Labels > Generate. Once wrong item is dropped off, ship the correct item. Timeline: replace within 3–5 business days of drop-off confirmation.'),

('SOPs.txt', 'Section 3.4 - Return Label Requests',
 'Generate via Admin > Orders > Return > Generate Label. Send by email within 30 minutes. Labels are valid for 14 days from generation. International return labels require pre-approval from the Logistics team.'),

('SOPs.txt', 'Section 3.5 - International Customs',
 'Provide a commercial invoice copy to the customer for customs clearance. Duties and taxes are the responsibility of the customer unless stated otherwise. If customs hold exceeds 21 days, escalate to the Logistics team for intervention.'),

('SOPs.txt', 'Section 4.1 - Mobile App Crashes',
 'Ask for device model, OS version, and app version. Common fix: clear app cache or reinstall. If persistent: collect crash logs via Settings > Help > Send Diagnostic Report in-app. Escalate crash logs to Mobile Engineering team within 4 hours.'),

('SOPs.txt', 'Section 4.2 - Integration and API Issues',
 'For webhook signature failures: verify the customer''s endpoint is using the correct secret key. API keys can only be regenerated by the account owner via Settings > API > Regenerate Key. Regenerating an API key immediately invalidates the old one.'),

('SOPs.txt', 'Section 4.3 - Data Sync and Export Issues',
 'For scheduled report failures: check report configuration in Reports > Scheduled > Logs. For CSV import errors: validate UTF-8 encoding and column headers. Export failures may be due to data size limits; advise using date-range filters.'),

('SOPs.txt', 'Section 4.4 - SSL / Custom Domain Issues',
 'SSL certificates are auto-renewed 30 days before expiry. Check renewal status in Domains > Certificates. For custom domain propagation delays, DNS TTL is typically 24–48 hours. For expired certificates, trigger manual renewal via Domains > Certificates > Force Renew.'),

('SOPs.txt', 'Section 4.5 - Performance Issues',
 'For slow dashboard loading: ask the customer to clear browser cache and disable extensions. Check the status page at status.example.com. If a recent deployment caused regression, escalate to Engineering with reproduction steps.'),

('SOPs.txt', 'Section 4.6 - Security Incidents',
 'For suspicious login alerts: immediately reset customer session tokens via Admin > Users > Invalidate Sessions. For phishing reports: forward email headers to security@example.com. For active account compromises: escalate to Security team immediately. SLA: 1 hour.'),

('SOPs.txt', 'Section 5 - Escalation Matrix',
 'Escalation SLAs: Account access → Account Team (4 hours). Billing / Refund → Billing Team (24 hours). Shipping / Logistics → Logistics Team (24 hours). Technical / App Bug → Engineering (4 hours). Security / Phishing → Security Team (1 hour). Legal / Privacy (GDPR) → Legal Team (48 hours). SSO / Enterprise → Enterprise Engineering (2 hours).'),

-- notes.txt chunks --
('notes.txt', 'Refund SLA Change 2026-01-10',
 'Effective 2026-02-01, the refund processing SLA has been reduced from 14 business days to 5–10 business days. The billing system now sends an automatic confirmation email when a refund is initiated, so customers no longer need to call in to confirm.'),

('notes.txt', 'SSO Enterprise Rollout 2026-01-08',
 'Enterprise accounts are now required to use SSO. Legacy username/password login will be disabled for enterprise accounts on 2026-03-01. Customers should receive migration instructions from their account manager. Direct customers to the Enterprise SSO Setup Guide in the Help Center.'),

('notes.txt', 'App Version 4.2 Known Issues 2026-01-06',
 'Known issues in mobile app version 4.2: Dark mode setting resets after update (fix ETA 4.3). Calendar sync fails with more than 5 Google calendars (workaround: archive unused calendars). Profile picture upload fails for HEIC format on iOS (workaround: convert to JPG).'),

('notes.txt', 'Holiday Shipping Delays 2025-12-20',
 'Due to high volume, carriers may experience 3–5 additional business days on deliveries during the holiday season. Do not initiate lost package claims until 14 business days have elapsed from the expected delivery date.'),

('notes.txt', 'GDPR Request Intake Process 2025-12-15',
 'All GDPR, CCPA, and LGPD data requests must be logged in the Privacy Ticket Queue, not the general queue. Use the "Privacy Request" ticket type. Misrouted requests cause SLA breaches. The Legal team has SLA alerts set up on the Privacy queue.'),

('notes.txt', 'Phishing Campaign Alert 2025-12-10',
 'Security team detected a phishing campaign using a spoofed version of our domain. If a customer reports a suspicious email claiming to be from us, collect the email headers and forward to security@example.com. We will never ask customers for their password.'),

('notes.txt', 'Loyalty Points Q4 Promotion 2025-11-28',
 'During Q4 2025, all purchases earn 2x loyalty points. Points will be visible within 72 hours. If a customer reports missing promotion points, verify the purchase was made between 2025-11-01 and 2025-12-31.'),

('notes.txt', 'Multi-Currency Billing Launch 2025-11-20',
 'The platform now supports EUR, GBP, AUD, and CAD in addition to USD. EU customers on legacy USD billing should be offered migration to EUR. Invoice language can be set in Account > Billing > Invoice Settings.'),

('notes.txt', 'CSV Import UTF-8 Requirement 2025-11-15',
 'The data import system strictly enforces UTF-8 encoding. Files encoded in ISO-8859-1 or Windows-1252 will cause garbled character errors. Advise customers to use Notepad++ Encoding > Convert to UTF-8 before importing.'),

('notes.txt', 'Custom Domain Propagation 2025-11-05',
 'DNS propagation times for custom domains are now up to 48 hours. SSL auto-provisioning triggers only after DNS propagation is confirmed. Customers should wait the full 48 hours before contacting support.'),

('notes.txt', 'API Rate Limits 2025-10-30',
 'API rate limits per plan tier: Free = 100 req/min, Pro = 1,000 req/min, Enterprise = 10,000 req/min. Full documentation is available in the public API docs. Advise customers who hit limits to consider upgrading.'),

('notes.txt', 'Webhook Troubleshooting Guide 2025-10-15',
 'The webhook secret key is shown only once at creation time. Rotating the secret key immediately invalidates the old one. Test payloads can be sent from Settings > Integrations > Webhooks > Test. Full guide: help.example.com/webhooks.')
;

-- Verify chunk count (expect ~36 rows)
SELECT source_file, COUNT(*) AS chunks FROM DOC_CHUNKS GROUP BY source_file;
