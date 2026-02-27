# Business Overview: AI-Powered Customer Support Workflow

> **Live evaluation completed 2026-02-27 — all numbers from real Snowflake Cortex results on 200 tickets**

---

## What We Built and Why

Customer support teams receive hundreds of tickets daily — password issues, billing disputes, shipping complaints, technical bugs — often written in different languages. Manually reading and routing each ticket is slow and inconsistent.

This project automates first-line triage using **Snowflake Cortex AI**:
- Reads each ticket and decides which department it belongs to
- Judges how urgent it is
- Detects whether the customer is frustrated
- Writes a one-sentence summary
- Instantly answers agent questions using internal policy documents

All processing happens **inside your Snowflake account** — data never leaves your cloud environment.

---

## The Problem It Solves

| Without AI | With This System |
|---|---|
| Agent reads ticket → manually routes | AI classifies topic and urgency in <1 second |
| Inconsistent routing between agents | Every ticket classified by the same rules, every time |
| Agent searches SOPs manually | Agent asks a question; AI retrieves the right policy |
| No audit trail | Every AI decision logged and traceable |
| Volume spikes overwhelm teams | AI handles any volume for $1.20 per 1,000 tickets |

---

## How It Works — Plain Language

The AI adds four fields to every ticket:

| AI Field | What It Does | Example |
|---|---|---|
| **Category** | Which team handles this | `billing`, `shipping`, `technical`, `account_access` |
| **Urgency** | How quickly to respond | `low`, `medium`, `high`, `critical` |
| **Sentiment** | Customer mood | `positive`, `neutral`, `negative` |
| **Summary** | One sentence description | "Customer was double-charged, requests refund." |

It also makes 38 internal documents (SOPs + operational notes) searchable by meaning — agents ask plain-language questions and get the right policy section instantly.

---

## The Numbers That Matter (Live Results)

### Accuracy: Classification F1 Score

![F1 Comparison](../evaluate/charts/f1_comparison.png)

| Classifier | Score | What This Means |
|---|---|---|
| Simple keyword rules | 0.60 | Catches 60% — misses indirect language |
| **Cortex AI (live)** | **0.92** | **Catches 92% — understands context** |
| **Improvement** | **+54%** | AI outperforms rules on all 4 categories |

**By department:**

![Per-Class F1](../evaluate/charts/per_class_f1.png)

| Department | Rule Score | AI Score | Gain |
|---|---|---|---|
| Account Access | 0.63 | 0.89 | +41% |
| Billing | 0.59 | 0.91 | +55% |
| **Shipping** | **0.49** | **0.95** | **+94% — largest gain** |
| Technical | 0.63 | 0.94 | +49% |

Shipping shows the biggest improvement because customers use indirect language ("my package never showed up", "item damaged on arrival") that keyword rules completely miss — Cortex AI understands the meaning.

---

### Knowledge Base: Find-Rate (Answerable@5)

![Answerable@5](../evaluate/charts/answerable_at5.png)

9 out of 10 times an agent searches for a policy, the correct section appears in their top 5 results immediately.

| Metric | Result |
|---|---|
| Questions tested | 30 |
| Correct answer in top 5 | 27 out of 30 |
| **Success rate** | **90%** |

---

### Speed & Cost

| Metric | Value |
|---|---|
| Time to classify one ticket | **318 ms** (about ⅓ of a second) |
| Cost per 1,000 tickets | **$1.20** |
| Cost per 10,000 tickets/day | **~$12/day** |

![Cost Scaling](../evaluate/charts/cost_scaling.png)

---

## Return on Investment

A support agent earning $20/hour takes ~2 minutes to read and route one ticket manually.

| Scale | Manual Routing Cost | AI Cost | Daily Savings |
|---|---|---|---|
| 1,000 tickets/day | ~$667/day | ~$1.20/day | **~$666/day** |
| 10,000 tickets/day | ~$6,667/day | ~$12/day | **~$6,655/day** |

---

## Governance and Compliance

- **Audit trail:** Every AI recommendation stored in the `RECOMMENDATIONS` table with timestamp
- **Ground truth preserved:** Original labels remain; AI predictions are in separate columns
- **Explainable baseline:** A pure keyword classifier runs in parallel for comparison
- **Grounded answers:** Knowledge base answers come from internal documents, not AI memory

---

## Next Steps for Expansion

| Enhancement | Business Value | Effort |
|---|---|---|
| Real-time ticket intake | Live classification as tickets arrive | Medium |
| Auto-suggest response templates | Reduce agent writing time | Medium |
| Escalation trigger on `critical` urgency | Faster SLA compliance | Low |
| Streamlit dashboard in Snowflake | Live metrics for team leads | Medium |
| Fine-tune on company-specific tickets | Higher accuracy for your domain | High |
