# Novelty Check with Early Stopping

*By YAN Guanyu (guanyu.yan@outlook.com)*

An advanced novelty detection system that combines literature collection with real-time analysis to quickly determine research novelty.

> **⚠️ IMPORTANT DISCLAIMER**  
> This tool is designed as a **template and workflow framework** for researchers working with AI coding assistants (including OpenCode, Claude Code, Copilot, etc.). It is a **vibe coding product** - meaning it works best when guided by human expertise, design thinking, and domain knowledge.  
>   
> **What this is:** A structured workflow and template that accelerates novelty detection when combined with human judgment  
> **What this is not:** A fully automated, out-of-the-box solution that requires zero effort  
> **Success depends on:** Your research questions, query design, and interpretation of results in context  
>   
> **This tool serves all researchers** as a starting point for building custom novelty detection workflows. Manual labor and iterative refinement are expected and encouraged.

## Features

🚀 **Real-time Processing**: Streams OpenAlex data and analyzes papers immediately  
🛑 **Early Stopping**: Automatically stops when novelty threats are confirmed  
💾 **Checkpoint/Resume**: Save progress and resume interrupted runs  
📊 **Progress Tracking**: Detailed statistics and performance metrics  
⚙️ **Flexible Config**: YAML config files or command-line interface  
💰 **Cost Optimized**: Efficient batching and token usage  
🎯 **Journal-Targeted Search**: Focus on specific journals/conferences with CSV lists or LLM suggestions  

## Quick Start

### 1. Install Dependencies
```bash
pip install openai pyyaml python-dotenv requests
```

### 2. Set Environment Variables
```bash
export OPENALEX_EMAIL="your-email@example.com"
export LLM_API_KEY="your-api-key"  # DeepSeek or OpenAI-compatible
export LLM_API_BASE="https://api.deepseek.com"  # Optional
export LLM_MODEL="deepseek-chat"  # Optional
```

### 3. Create Sample Config
```bash
python scripts/novelty_check.py --create-sample-config
```

### 4. (Optional) Prepare Journal List
Create a CSV file with target journals:

```csv
journal_name
IEEE Transactions on Pattern Analysis and Machine Intelligence
Computer Vision and Pattern Recognition (CVPR)
International Conference on Computer Vision (ICCV)
Neural Information Processing Systems (NeurIPS)
IEEE Transactions on Image Processing
```

Or use LLM-suggested journals automatically.

### 5. Run Analysis
```bash
# Basic search
python scripts/novelty_check.py --config sample_config.yaml

# With journal list
python scripts/novelty_check.py --question "Your research question" --queries "query1,query2,query3" --journal-csv my_journals.csv

# With LLM-suggested journals
python scripts/novelty_check.py --question "Your research question" --queries "query1,query2,query3" --use-llm-journals

# Command line only
python scripts/novelty_check.py --question "Your research question" --queries "query1,query2,query3"
```

## How It Works

1. **Query Enhancement**: Optionally enhances search with target journals (from CSV or LLM suggestions)
2. **Collection Phase**: Streams papers from OpenAlex using multiple search queries  
3. **Real-time Analysis**: Processes papers in batches using LLM analysis 
4. **Early Stopping**: Monitors for exact matches and high-threat papers
5. **Synthesis**: Generates final novelty assessment with recommendations

## The Workflow (The Real Juice)

The value of this tool lies in the **structured workflow** it provides:

### 🧭 **Human-Guided Design**
- You design the research question and search strategy
- You interpret results in your domain context  
- You iterate and refine based on findings
- The tool accelerates the mechanical parts, not the thinking

### 🔄 **Iterative Process**
1. **Initial Search**: Broad queries to understand the landscape
2. **Review Results**: Read the exact matches and high-threat papers
3. **Refine Queries**: Based on what you find, narrow or expand search
4. **Target Journals**: Focus on venues most relevant to your work
5. **Final Assessment**: Make the go/no-go decision with confidence

### 🤝 **AI-Human Collaboration**
- **AI handles**: Large-scale data processing, initial filtering, pattern detection
- **Human handles**: Domain expertise, nuanced interpretation, strategic decisions
- **Result**: Faster, more comprehensive novelty detection than either alone

This isn't about replacing your literature review - it's about making it **smarter and more efficient**.

## Early Stopping Logic

The system stops automatically when:
- **Exact Matches Found**: `early_stop_exact_matches` papers doing exactly what you propose
- **High Threats Found**: `early_stop_high_threats` papers with very similar approaches

This prevents wasting time/money once novelty is clearly compromised.

## Configuration Options

| Parameter | Default | Description |
|-----------|---------|-------------|
| `research_question` | Required | Your specific research question |
| `search_queries` | Required | List of search queries for OpenAlex |
| `year_start` | 2022 | Start year for literature search |
| `year_end` | 2025 | End year for literature search |
| `early_stop_exact_matches` | 2 | Stop after N exact matches |
| `early_stop_high_threats` | 4 | Stop after N high-threat papers |
| `max_concurrent_llm_calls` | 50 | Concurrent API calls |
| `batch_size` | 5 | Papers per LLM call |
| `checkpoint_interval` | 100 | Save progress every N papers |
| **Journal Search** | | |
| `journal_csv_path` | None | Path to CSV file with target journals |
| `use_llm_journals` | False | Ask LLM to suggest target journals |
| `journal_search_weight` | 0.3 | Fraction of queries for journal-specific search (0.0-1.0) |

## Journal-Targeted Search

### Why Use Journal Lists?

Different researchers and institutions have different journal quality standards:
- **JCR Q1**: Journal Citation Reports top quartile
- **Chinese Academy of Sciences Q1**: CAS ranking system  
- **CAST T1**: Chinese Association for Science and Technology Tier 1
- **Field-specific standards**: Conference-focused (CVPR, ICCV) vs journal-focused
- **Institutional requirements**: Specific venues for tenure/promotion

Instead of implementing complex filtering logic, we let **you** provide the exact journal list that matches your standards.

### CSV Format Options

**Simple list (one column):**
```csv
journal_name
IEEE Transactions on Pattern Analysis and Machine Intelligence
Computer Vision and Pattern Recognition
International Conference on Computer Vision
```

**With metadata (headers ignored, first column used):**
```csv
journal,impact_factor,quartile,publisher
IEEE TPAMI,24.3,Q1,IEEE
CVPR,8.5,Q1,IEEE
NeurIPS,10.2,Q1,MIT Press
```

### LLM Journal Suggestions

When using `--use-llm-journals`, the system will:
1. Analyze your research question
2. Suggest 15-20 relevant top-tier venues
3. Mix them with your base queries for targeted search

**Example LLM suggestions for computer vision:**
- IEEE TPAMI, IJCV (top journals)
- CVPR, ICCV, ECCV (top conferences)  
- NeurIPS, ICML (ML venues)
- Pattern Recognition, CVIU (specialized journals)

## Output Files

- `NOVELTY_REPORT.md` - Human-readable final report
- `final_synthesis.json` - Complete analysis with statistics  
- `all_papers.json` - All collected paper metadata
- `all_analyses.json` - Individual paper analyses
- `checkpoint_*.json` - Progress checkpoints

## Sample Research Questions

```
Can commercial text-to-image models generate synthetic training data for remote sensing object detection?

Can transformer architectures improve few-shot learning in medical image segmentation?

Does federated learning preserve privacy in autonomous vehicle coordination systems?
```

## Example Usage

### CLI Mode
```bash
python scripts/novelty_check.py \
  --question "Can diffusion models generate synthetic training data for aerial object detection?" \
  --queries "diffusion models aerial detection,synthetic data remote sensing,text-to-image satellite,YOLO synthetic training" \
  --output-dir "./my_novelty_check"
```

### Config File Mode
```yaml
# my_research.yaml
research_question: "Can diffusion models generate synthetic training data for aerial object detection?"
search_queries:
  - "diffusion models aerial detection"
  - "synthetic data remote sensing" 
  - "text-to-image satellite"
  - "YOLO synthetic training"
year_start: 2022
year_end: 2025
early_stop_exact_matches: 2
early_stop_high_threats: 4
max_concurrent_llm_calls: 30
batch_size: 5
```

```bash
python scripts/novelty_check.py --config my_research.yaml
```

## Cost Estimation

With DeepSeek-chat (~$0.14 per million input tokens, ~$0.28 per million output tokens):

- **10,000 papers**: ~$5-8
- **30,000 papers**: ~$15-20
- **50,000 papers**: ~$25-35

Early stopping typically reduces cost by 50-80% when novelty threats exist.

## Interpreting Results

### Decision Types
- **GO**: Novel research gap confirmed, proceed with confidence
- **PIVOT**: Similar work exists, but differentiation possible  
- **NO-GO**: Exact matches found, abandon this direction

### Threat Levels
- **Exact Match**: Does exactly what you propose
- **High Threat**: Very similar approach, minor differences
- **Medium Threat**: Related work with some overlap
- **Low/None**: Distantly related or irrelevant

## Best Practices

1. **Be Specific**: Precise research questions give more accurate results
2. **Multiple Queries**: Use 10-20 diverse queries covering different angles
3. **Adjust Time Windows**: Use longer ranges for established fields
4. **Review Exact Matches**: Always read exact match papers manually
5. **Iterate Queries**: Refine based on initial results if needed

## Technical Details

- **Data Source**: OpenAlex (free academic database with 200M+ papers)
- **LLM Analysis**: Structured prompts for consistent classification
- **Processing**: Async/await with concurrent API calls
- **Storage**: JSON format for easy downstream analysis
- **Resumption**: Checkpoint files for interrupted runs

## Troubleshooting

**"ERROR: LLM_API_KEY required"**
- Set environment variable or add to config file

**"Rate limit exceeded"**
- Reduce `max_concurrent_llm_calls`
- Increase delays between API calls

**"No papers found"**  
- Check search query syntax
- Verify year range matches your field
- Confirm OpenAlex email is set

**Early stopping too aggressive?**
- Increase `early_stop_*` thresholds
- Manual override: continue despite warnings

## Integration with Research Workflows

1. **Literature Review Phase**: Run before deep literature dive
2. **Proposal Writing**: Include novelty check results in motivation
3. **Grant Applications**: Demonstrate due diligence on novelty
4. **Project Planning**: Make go/no-go decisions early
5. **Publication Strategy**: Position work relative to competitors

## Sample Journal Lists

We provide pre-configured CSV files for common research fields:

### Available Examples
```bash
# Computer Vision / ML
examples/computer_vision_journals.csv

# Remote Sensing (our project focus)
examples/remote_sensing_journals.csv

# Multidisciplinary / High-Impact
examples/multidisciplinary_journals.csv

# Simple format (just journal names)
examples/simple_journal_list.csv
```

### Usage Examples
```bash
# Use our remote sensing journal list
python scripts/novelty_check.py \
  --question "Can diffusion models generate synthetic training data for aerial object detection?" \
  --queries "diffusion models aerial detection,synthetic remote sensing" \
  --journal-csv examples/remote_sensing_journals.csv

# Use with LLM suggestions + existing list
python scripts/novelty_check.py \
  --question "Your question" \
  --queries "q1,q2" \
  --journal-csv examples/computer_vision_journals.csv \
  --use-llm-journals \
  --journal-weight 0.4
```

## Journal Quality Standards

Different institutions use different ranking systems. We don't enforce specific standards - we let **you** provide the exact journal list that matches your requirements:

- **JCR Q1**: Web of Science Journal Citation Reports
- **CAS Q1**: Chinese Academy of Sciences ranking
- **CAST T1/T2**: Chinese Association for Science and Technology
- **Field-specific**: Conferences vs journals balance
- **Custom**: Your institution's specific requirements

This flexibility ensures the tool works for **all researchers** regardless of their local quality standards.

## License

**Creative Commons Attribution 4.0 International License (CC BY 4.0)**

This work is licensed under CC BY 4.0 - you are free to:
- ✅ **Share** - copy and redistribute the material in any medium or format
- ✅ **Adapt** - remix, transform, and build upon the material for any purpose
- ✅ **Use commercially** - use this work for commercial purposes

**Under the following condition:**
- 🏷️ **Attribution** - You must give appropriate credit to the original author, provide a link to the license, and indicate if changes were made. You may do so in any reasonable manner, but not in any way that suggests the licensor endorses you or your use.

**How to attribute:**
```text
This work uses "Novelty Check with Early Stopping" tool by YAN Guanyu.
Available at: [GitHub Repository URL]
Licensed under CC BY 4.0.
```

*Note: This license ensures early researchers get proper attribution for their work while keeping it accessible to everyone.*

## Attribution Examples

**In Academic Papers:**
```text
This research used the "Novelty Check with Early Stopping" tool developed by YAN Guanyu 
to conduct literature novelty assessment. The tool is available at [URL] and licensed 
under CC BY 4.0.
```

**In Software Projects:**
```text
Credits:
- Novelty detection framework: "Novelty Check with Early Stopping" by YAN Guanyu
- Repository: [GitHub URL]
- License: CC BY 4.0
```

**In Presentations:**
```text
Literature analysis performed using "Novelty Check with Early Stopping" tool 
(YAN Guanyu, CC BY 4.0, available at [URL]).
```

**Why Attribution Matters:**
- 🎓 **Academic Credit**: Early researchers need citations and recognition
- 🔄 **Reproducibility**: Others can find and use the same tools
- 📈 **Impact Tracking**: Helps demonstrate tool adoption and impact  
- 🤝 **Community**: Encourages sharing and collaboration

## Contributing

Issues and pull requests welcome. Please include:
- Detailed bug reports with steps to reproduce
- Feature requests with use cases  
- Performance benchmarks and improvements
- Additional journal CSV examples for other fields
- Attribution information when used in derivative works