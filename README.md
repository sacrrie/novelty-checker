# Novelty Check Skill

> **🤖 Agent Skill Project**  
> This repository is designed as an **Agent Skill** for AI coding assistants like **Claude Code**, **OpenCode**, and **Gemini CLI**. It provides a structured toolset for autonomous novelty validation.

*By YAN Guanyu (guanyu.yan@outlook.com)*

An advanced novelty detection system that combines literature collection (OpenAlex) with real-time LLM analysis to quickly validate research questions.

## Features

- **Real-time Processing**: Streams and analyzes papers immediately.
- **Early Stopping**: Stops automatically when novelty is compromised (exact matches found).
- **Targeted Search**: Focus on specific journals/conferences via CSV or LLM suggestions.
- **Agent-Ready**: Designed to be discovered and executed by AI agents.

## Quick Start

### 1. Install Dependencies
```bash
pip install openai pyyaml python-dotenv requests
```

### 2. Set Environment Variables
```bash
export OPENALEX_EMAIL="your-email@example.com"
export LLM_API_KEY="your-api-key"
```

### 3. Usage

**Basic Search:**
```bash
python scripts/novelty_check.py \
  --question "Can diffusion models generate synthetic training data for aerial object detection?" \
  --queries "diffusion models aerial detection,synthetic remote sensing"
```

**With Journal List:**
```bash
python scripts/novelty_check.py \
  --question "..." \
  --queries "..." \
  --journal-csv examples/computer_vision_journals.csv
```

**Verify Setup:**
```bash
python scripts/test_setup.py
```

## How It Works

1.  **Collect**: Streams papers from OpenAlex based on your queries.
2.  **Analyze**: Uses an LLM to classify each paper as an "Exact Match", "High Threat", or "Related".
3.  **Synthesize**: Generates a `NOVELTY_REPORT.md` with a Go/No-Go decision.

## Configuration

You can use a YAML config file for complex runs:

```yaml
research_question: "My question..."
search_queries: ["query1", "query2"]
year_start: 2023
early_stop_exact_matches: 2
```

Run with: `python scripts/novelty_check.py --config my_config.yaml`

## License

**Creative Commons Attribution 4.0 International (CC BY 4.0)**
Please attribute: "Novelty Check with Early Stopping tool by YAN Guanyu".

