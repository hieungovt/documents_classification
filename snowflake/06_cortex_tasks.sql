-- =============================================================
-- 06_cortex_tasks.sql  |  Classification, Sentiment, Summary
-- =============================================================

USE WAREHOUSE AI_WH;
USE DATABASE AI_DB;
USE SCHEMA CORTEX_DEMO;

-- ---------------------------------------------------------------
-- 1. AI Classification: predicted_category from ticket body
--    Valid labels: account_access | billing | shipping | technical
--
--    REGEXP_SUBSTR extracts the first valid label from the response,
--    so even if Cortex adds explanation text it is safely discarded.
-- ---------------------------------------------------------------
UPDATE TICKETS
SET predicted_category = NULLIF(
    REGEXP_SUBSTR(
        LOWER(TRIM(
            SNOWFLAKE.CORTEX.COMPLETE(
                'mistral-7b',
                CONCAT(
                    '[INST] Classify the support ticket below into EXACTLY ONE label. ',
                    'Output the label word only — no explanation, no punctuation, no extra text. ',
                    'Labels: account_access, billing, shipping, technical\n\n',
                    'Example 1\nBody: I cannot log in to my account.\nLabel: account_access\n\n',
                    'Example 2\nBody: I was charged twice this month.\nLabel: billing\n\n',
                    'Example 3\nBody: My package never arrived.\nLabel: shipping\n\n',
                    'Example 4\nBody: The mobile app crashes on startup.\nLabel: technical\n\n',
                    'Now classify:\nSubject: ', COALESCE(subject, ''), '\n',
                    'Body: ', COALESCE(LEFT(body, 400), ''), '\nLabel: [/INST]'
                )
            )
        )),
        -- Extract first matching label word (discards any explanation text)
        'account_access|billing|shipping|technical'
    ),
    ''   -- NULLIF('', '') → NULL so failed matches still allow re-run
)
WHERE predicted_category IS NULL;

-- ---------------------------------------------------------------
-- 2. AI Urgency: predicted_urgency
--    Valid labels: low | medium | high | critical
-- ---------------------------------------------------------------
UPDATE TICKETS
SET predicted_urgency = NULLIF(
    REGEXP_SUBSTR(
        LOWER(TRIM(
            SNOWFLAKE.CORTEX.COMPLETE(
                'mistral-7b',
                CONCAT(
                    '[INST] Rate the urgency of the support ticket below as EXACTLY ONE label. ',
                    'Output the label word only — no explanation, no punctuation, no extra text. ',
                    'Labels: low, medium, high, critical\n',
                    'critical=security breach or account compromised; ',
                    'high=cannot access account; medium=billing or shipping issue; low=minor bug or question\n\n',
                    'Example 1\nBody: Someone logged into my account from another country.\nUrgency: critical\n\n',
                    'Example 2\nBody: I was charged twice.\nUrgency: medium\n\n',
                    'Now classify:\nSubject: ', COALESCE(subject, ''), '\n',
                    'Body: ', COALESCE(LEFT(body, 400), ''), '\nUrgency: [/INST]'
                )
            )
        )),
        'critical|high|medium|low'
    ),
    ''
)
WHERE predicted_urgency IS NULL;

-- ---------------------------------------------------------------
-- 3. AI Sentiment: predicted_sentiment
--    Valid labels: positive | neutral | negative
-- ---------------------------------------------------------------
UPDATE TICKETS
SET predicted_sentiment = NULLIF(
    REGEXP_SUBSTR(
        LOWER(TRIM(
            SNOWFLAKE.CORTEX.COMPLETE(
                'mistral-7b',
                CONCAT(
                    '[INST] Classify the sentiment of the customer message as EXACTLY ONE label. ',
                    'Output the label word only — no explanation, no punctuation, no extra text. ',
                    'Labels: positive, neutral, negative\n\n',
                    'Example 1\nMessage: I love this product!\nSentiment: positive\n\n',
                    'Example 2\nMessage: I was charged twice and need a refund.\nSentiment: negative\n\n',
                    'Now classify:\n',
                    COALESCE(LEFT(body, 400), subject, ''),
                    '\nSentiment: [/INST]'
                )
            )
        )),
        'positive|neutral|negative'
    ),
    ''
)
WHERE predicted_sentiment IS NULL;

-- ---------------------------------------------------------------
-- 4. Summarize ticket body (1–2 sentences)
-- ---------------------------------------------------------------
UPDATE TICKETS
SET summary = SNOWFLAKE.CORTEX.SUMMARIZE(body)
WHERE summary IS NULL
  AND body IS NOT NULL
  AND LENGTH(body) > 50;


-- ---------------------------------------------------------------
-- 5. Baseline keyword rule classifier (for F1 comparison in eval)
--    Simple deterministic rule — no AI credits used
-- ---------------------------------------------------------------
UPDATE TICKETS
SET baseline_category =
    CASE
        WHEN LOWER(body) LIKE '%password%'
          OR LOWER(body) LIKE '%login%'
          OR LOWER(body) LIKE '%locked%'
          OR LOWER(body) LIKE '%account%'
          OR LOWER(body) LIKE '%suspend%'
          OR LOWER(body) LIKE '%sso%'
          OR LOWER(body) LIKE '%sign in%'
          OR LOWER(body) LIKE '%gdpr%'
          OR LOWER(body) LIKE '%ccpa%'
          OR LOWER(body) LIKE '%deletion%'
          THEN 'account_access'
        WHEN LOWER(body) LIKE '%charge%'
          OR LOWER(body) LIKE '%billing%'
          OR LOWER(body) LIKE '%refund%'
          OR LOWER(body) LIKE '%invoice%'
          OR LOWER(body) LIKE '%payment%'
          OR LOWER(body) LIKE '%subscription%'
          OR LOWER(body) LIKE '%cancell%'
          OR LOWER(body) LIKE '%points%'
          OR LOWER(body) LIKE '%discount%'
          OR LOWER(body) LIKE '%promo%'
          THEN 'billing'
        WHEN LOWER(body) LIKE '%ship%'
          OR LOWER(body) LIKE '%deliver%'
          OR LOWER(body) LIKE '%package%'
          OR LOWER(body) LIKE '%tracking%'
          OR LOWER(body) LIKE '%return%'
          OR LOWER(body) LIKE '%courier%'
          OR LOWER(body) LIKE '%customs%'
          OR LOWER(body) LIKE '%damaged%'
          OR LOWER(body) LIKE '%lost%'
          THEN 'shipping'
        ELSE 'technical'
    END
WHERE baseline_category IS NULL;

-- ---------------------------------------------------------------
-- 6. Results preview
-- ---------------------------------------------------------------
SELECT
    ticket_id,
    language,
    queue                AS true_category,
    predicted_category,
    baseline_category,
    predicted_urgency,
    predicted_sentiment,
    sentiment_label      AS true_sentiment,
    LEFT(summary, 100)   AS summary_preview
FROM TICKETS
ORDER BY ticket_id
LIMIT 20;
