---
name: Novelty Check
description: A research tool for validating novelty by streaming papers from OpenAlex and analyzing them with LLMs.
---

# Novelty Check Skill

This skill allows you to perform deep literature analysis to validate research novelty. It streams papers from OpenAlex, analyzes them using an LLM (via `deepseek-chat` by default), and identifies potential "novelty threats" (existing papers that are too similar to the proposed research).

## When to Use

Use this skill when a user:
- Wants to check if their research idea is novel.
- Needs to find existing literature on a specific topic.
- Asks to "validate my research question".
- Wants to know if a specific method has been applied to a specific problem.

## Tools Available

### 1. `scripts/novelty_check.py`

The main entry point for running the analysis.

**Usage:**

```bash
python scripts/novelty_check.py --question "RESEARCH_QUESTION" --queries "QUERY1,QUERY2,..." [OPTIONS]
```

**Key Arguments:**
- `--question`: The full research question to analyze.
- `--queries`: Comma-separated list of search queries for OpenAlex.
- `--config`: Path to a YAML configuration file (alternative to CLI args).
- `--output-dir`: Directory to save results (default: `./novelty_check_results`).
- `--journal-csv`: Path to a CSV file containing specific journals to target.
- `--use-llm-journals`: Flag to let the LLM suggest relevant journals.

**Environment Variables Required:**
- `OPENALEX_EMAIL`: Email address for OpenAlex API (polite pool).
- `LLM_API_KEY`: API key for the LLM (DeepSeek or OpenAI-compatible).

**Example:**

```bash
export OPENALEX_EMAIL="user@example.com"
export LLM_API_KEY="sk-..."

python scripts/novelty_check.py \
  --question "Can diffusion models generate synthetic training data for aerial object detection?" \
  --queries "diffusion models aerial detection,synthetic remote sensing" \
  --output-dir "./results"
```

### 2. `scripts/test_setup.py`

Verifies that the environment (API keys, connectivity) is set up correctly.

**Usage:**

```bash
python scripts/test_setup.py
```

## Configuration

For complex runs, prefer creating a configuration file.

1.  Create a config file (e.g., `my_config.yaml`):
    ```yaml
    research_question: "My question..."
    search_queries:
      - "query 1"
      - "query 2"
    year_start: 2023
    year_end: 2026
    early_stop_exact_matches: 2
    ```
2.  Run with config:
    ```bash
    python scripts/novelty_check.py --config my_config.yaml
    ```

## Interpreting Output

The tool generates:
- `NOVELTY_REPORT.md`: A summary of findings.
- `final_synthesis.json`: JSON data including "go_no_go" decision.

**Decision Logic:**
- **GO**: No exact matches found. Novelty is likely.
- **PIVOT**: Some overlap found. Suggest refining the question.
- **NO-GO**: Exact matches found. The idea is already implemented.
