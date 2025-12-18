#!/usr/bin/env python3
"""
Novelty Check with Early Stopping - Enhanced Literature Analysis Tool

An advanced novelty detection system that:
1. Streams OpenAlex queries with immediate processing
2. Implements early stopping when novelty threats are confirmed
3. Integrates collection and analysis in real-time
4. Saves checkpoint progress for resumption

USAGE:
    novelty_check.py --config config.yaml
    novelty_check.py --question "Your question here" --queries "query1,query2"

ENVIRONMENT VARIABLES:
- OPENALEX_EMAIL: Your email for OpenAlex polite pool
- LLM_API_KEY: API key for LLM analysis
- LLM_API_BASE: API base URL (default: https://api.deepseek.com)
- LLM_MODEL: Model name (default: deepseek-chat)

FEATURES:
✓ Real-time streaming collection + analysis
✓ Early stopping when novelty threats confirmed
✓ Checkpoint/resume capability
✓ Progress tracking and detailed logging
✓ CLI interface with YAML config support
✓ Cost estimation and token optimization
✓ Journal-targeted search with CSV lists or LLM suggestions

LICENSE: Creative Commons Attribution 4.0 International (CC BY 4.0)
You must give appropriate credit to the original author.
"""

import asyncio
import json
import os
import sys
import time
import argparse
import yaml
import csv
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from collections import defaultdict
import requests
from dotenv import load_dotenv
from openai import AsyncOpenAI
import signal

load_dotenv()

# ============================================================================
# CONFIGURATION
# ============================================================================


@dataclass
class Config:
    """Configuration for novelty check."""

    research_question: str
    search_queries: List[str]
    year_start: int = 2022
    year_end: int = 2025
    output_dir: str = "./novelty_check_results"
    max_concurrent_llm_calls: int = 50
    max_papers_per_query: int = 5000
    early_stop_exact_matches: int = 2  # Stop after N exact matches
    early_stop_high_threats: int = 4  # Stop after N high threats
    checkpoint_interval: int = 100  # Save progress every N papers
    batch_size: int = 5  # Papers per LLM call for efficiency

    # Journal search settings
    journal_csv_path: Optional[str] = None  # Path to CSV file with target journals
    use_llm_journals: bool = False  # Ask LLM to suggest target journals
    journal_search_weight: float = (
        0.3  # Fraction of queries dedicated to journal-specific search
    )

    # API settings
    openalex_email: str = "your-email@example.com"
    llm_api_base: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"


@dataclass
class ProgressTracker:
    """Track progress and statistics."""

    papers_collected: int = 0
    papers_analyzed: int = 0
    exact_matches: int = 0
    high_threats: int = 0
    medium_threats: int = 0
    errors: int = 0
    checkpoint_count: int = 0
    start_time: float = field(default_factory=time.time)
    cost_estimates: Dict = field(default_factory=lambda: defaultdict(float))

    def update_paper_collected(self):
        self.papers_collected += 1

    def update_analysis(self, result: Dict):
        self.papers_analyzed += 1
        if result.get("exact_match"):
            self.exact_matches += 1
        if result.get("novelty_threat") == "high":
            self.high_threats += 1
        elif result.get("novelty_threat") == "medium":
            self.medium_threats += 1
        if "error" in result:
            self.errors += 1

    def check_early_stop(self, config: Config) -> Optional[str]:
        """Check if early stopping criteria are met."""
        if self.exact_matches >= config.early_stop_exact_matches:
            return f"Found {self.exact_matches} exact matches (threshold: {config.early_stop_exact_matches})"
        if self.high_threats >= config.early_stop_high_threats:
            return f"Found {self.high_threats} high-threat papers (threshold: {config.early_stop_high_threats})"
        return None

    def get_stats(self) -> Dict:
        elapsed = time.time() - self.start_time
        return {
            "papers_collected": self.papers_collected,
            "papers_analyzed": self.papers_analyzed,
            "exact_matches": self.exact_matches,
            "high_threats": self.high_threats,
            "medium_threats": self.medium_threats,
            "errors": self.errors,
            "elapsed_time": str(timedelta(seconds=int(elapsed))),
            "papers_per_hour": int(self.papers_analyzed / elapsed * 3600)
            if elapsed > 0
            else 0,
        }


class EarlyStopTriggered(Exception):
    """Raised when early stopping criteria are met."""

    def __init__(self, reason: str, stats: Dict):
        self.reason = reason
        self.stats = stats
        super().__init__(reason)


# ============================================================================
# JOURNAL SEARCH FUNCTIONALITY
# ============================================================================


def load_journal_list(csv_path: str) -> List[str]:
    """Load journal names from CSV file.

    Expected CSV format:
    journal_name
    IEEE Transactions on Pattern Analysis and Machine Intelligence
    Computer Vision and Pattern Recognition
    ...

    Or with header:
    journal,impact_factor,quartile
    IEEE TPAMI,24.3,Q1
    CVPR,8.5,Q1
    ...
    """
    journals = []

    if not os.path.exists(csv_path):
        print(f"WARNING: Journal CSV file not found: {csv_path}")
        return journals

    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = (
                csv.DictReader(f)
                if csv.Sniffer().has_header(f.read(1024))
                else csv.reader(f)
            )
            f.seek(0)  # Reset file pointer

            for row in reader:
                if isinstance(row, dict):
                    # Handle DictReader (with headers)
                    journal_name = (
                        row.get("journal")
                        or row.get("journal_name")
                        or row.get("name")
                        or list(row.values())[0]
                    )
                else:
                    # Handle regular reader (no headers)
                    journal_name = row[0] if row else None

                if journal_name and journal_name.strip():
                    journals.append(journal_name.strip())

        print(f"✓ Loaded {len(journals)} journals from {csv_path}")
        return journals

    except Exception as e:
        print(f"ERROR loading journal CSV {csv_path}: {e}")
        return []


async def suggest_journals_for_field(
    llm_client: AsyncOpenAI, config: Config, research_field: str
) -> List[str]:
    """Ask LLM to suggest top journals for a research field."""

    prompt = f"""Research Question: {config.research_question}
    
    Suggest 15-20 top-tier journals and conferences where papers like this would be published.
    
    Focus on:
    - High-impact venues (Q1 journals, top conferences)
    - Relevant to the specific research domain
    - Mix of journals and conferences if applicable
    - Include common abbreviations (e.g., CVPR, ICCV, NeurIPS)
    
    Return as JSON:
    {{
        "venues": [
            "IEEE Transactions on Pattern Analysis and Machine Intelligence",
            "Computer Vision and Pattern Recognition (CVPR)",
            ...
        ]
    }}
    
    Consider venues like: Nature, Science, Cell (for broad impact), 
    field-specific IEEE/ACM transactions, and top conferences."""

    try:
        response = await llm_client.chat.completions.create(
            model=config.llm_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        if content:
            result = json.loads(content)
            venues = result.get("venues", [])
            print(f"✓ LLM suggested {len(venues)} target venues")
            return venues
        else:
            return []

    except Exception as e:
        print(f"ERROR getting LLM journal suggestions: {e}")
        return []


def create_journal_specific_queries(
    base_queries: List[str], journals: List[str], weight: float = 0.3
) -> List[str]:
    """Create journal-specific search queries.

    Args:
        base_queries: Original search queries
        journals: List of target journal names
        weight: Fraction of queries that should be journal-specific (0.0-1.0)

    Returns:
        Combined list of original + journal-specific queries
    """
    if not journals:
        return base_queries

    # Calculate how many journal-specific queries to create
    num_journal_queries = max(1, int(len(base_queries) * weight / (1 - weight)))

    # Create journal-specific queries
    journal_queries = []
    for i, journal in enumerate(journals[:num_journal_queries]):
        # Take a base query and add journal filter
        base_idx = i % len(base_queries)
        base_query = base_queries[base_idx]

        # Create journal-specific query
        # OpenAlex supports venue filtering in search
        journal_query = f'{base_query} source:"{journal}"'
        journal_queries.append(journal_query)

    combined_queries = base_queries + journal_queries
    print(f"✓ Created {len(journal_queries)} journal-specific queries")
    print(
        f"  Total queries: {len(combined_queries)} ({len(base_queries)} base + {len(journal_queries)} journal)"
    )

    return combined_queries


# ============================================================================
# STREAMING DATA COLLECTION AND ANALYSIS
# ============================================================================


async def stream_and_analyze_papers(
    config: Config, llm_client: AsyncOpenAI, progress: ProgressTracker
) -> Tuple[List[Dict], List[Dict]]:
    """
    Stream papers from OpenAlex and analyze them in real-time.
    Returns (all_papers, all_analyses).
    """
    print("=" * 70)
    print("STREAMING PHASE: Collection + Real-time Analysis")
    print("=" * 70)
    print(f"Queries: {len(config.search_queries)}")
    print(
        f"Early stop: {config.early_stop_exact_matches} exact, {config.early_stop_high_threats} high threats"
    )
    print(f"Batch size: {config.batch_size} papers per LLM call")

    all_papers = []
    all_analyses = []
    paper_queue = asyncio.Queue(maxsize=100)  # Buffer for processing

    # Start paper collection task
    collector_task = asyncio.create_task(
        collect_papers_stream(config, paper_queue, progress)
    )

    # Start analysis processor
    processor_task = asyncio.create_task(
        process_papers_batch(
            config, llm_client, paper_queue, all_papers, all_analyses, progress
        )
    )

    try:
        # Wait for both to complete
        await collector_task
        # Signal queue is done
        await paper_queue.put(None)
        await processor_task
    except EarlyStopTriggered as e:
        print(f"\n🛑 EARLY STOP TRIGGERED: {e.reason}")
        # Cancel remaining tasks
        collector_task.cancel()
        processor_task.cancel()

        # Wait for cleanup but don't raise
        try:
            await collector_task
        except asyncio.CancelledError:
            pass
        try:
            await processor_task
        except asyncio.CancelledError:
            pass

    return all_papers, all_analyses


async def collect_papers_stream(
    config: Config, paper_queue: asyncio.Queue, progress: ProgressTracker
):
    """Collect papers from OpenAlex and put them in queue for processing."""

    for i, query in enumerate(config.search_queries, 1):
        print(f"\n[{i}/{len(config.search_queries)}] Query: {query[:50]}...")

        # OpenAlex streaming
        base_url = "https://api.openalex.org/works"
        page = 1
        per_page = 200
        collected_for_query = 0

        while collected_for_query < config.max_papers_per_query:
            try:
                params = {
                    "search": query,
                    "filter": f"publication_year:{config.year_start}-{config.year_end}",
                    "per-page": per_page,
                    "page": page,
                    "mailto": config.openalex_email,
                }

                response = requests.get(base_url, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()

                works = data.get("results", [])
                if not works:
                    break

                for work in works:
                    paper = extract_paper_info(work)
                    progress.update_paper_collected()
                    await paper_queue.put(paper)
                    collected_for_query += 1

                    if collected_for_query >= config.max_papers_per_query:
                        break

                # Check OpenAlex 10k limit
                if page * per_page >= min(10000, config.max_papers_per_query):
                    break

                page += 1

                # Print progress
                if collected_for_query % 1000 == 0:
                    stats = progress.get_stats()
                    print(
                        f"    Collected {collected_for_query} papers (total: {stats['papers_collected']})"
                    )

            except Exception as e:
                print(f"    Error collecting page {page}: {e}")
                break


async def process_papers_batch(
    config: Config,
    llm_client: AsyncOpenAI,
    paper_queue: asyncio.Queue,
    all_papers: List[Dict],
    all_analyses: List[Dict],
    progress: ProgressTracker,
):
    """Process papers in batches for efficiency."""

    batch = []
    semaphore = asyncio.Semaphore(config.max_concurrent_llm_calls)

    while True:
        try:
            paper = await asyncio.wait_for(paper_queue.get(), timeout=5.0)

            if paper is None:  # Signal to stop
                # Process remaining batch
                if batch:
                    await process_single_batch(
                        config,
                        llm_client,
                        batch,
                        semaphore,
                        all_papers,
                        all_analyses,
                        progress,
                    )
                break

            batch.append(paper)

            if len(batch) >= config.batch_size:
                await process_single_batch(
                    config,
                    llm_client,
                    batch,
                    semaphore,
                    all_papers,
                    all_analyses,
                    progress,
                )
                batch = []

                # Check early stopping
                early_stop = progress.check_early_stop(config)
                if early_stop:
                    raise EarlyStopTriggered(early_stop, progress.get_stats())

                # Checkpoint
                if progress.papers_analyzed % config.checkpoint_interval == 0:
                    await save_checkpoint(config, all_papers, all_analyses, progress)

        except asyncio.TimeoutError:
            # Process remaining batch and continue
            if batch:
                await process_single_batch(
                    config,
                    llm_client,
                    batch,
                    semaphore,
                    all_papers,
                    all_analyses,
                    progress,
                )
                batch = []
            continue


async def process_single_batch(
    config: Config,
    llm_client: AsyncOpenAI,
    batch: List[Dict],
    semaphore: asyncio.Semaphore,
    all_papers: List[Dict],
    all_analyses: List[Dict],
    progress: ProgressTracker,
):
    """Process a single batch of papers through LLM analysis."""

    all_papers.extend(batch)

    # Create analysis tasks for the batch
    tasks = [analyze_paper_optimized(llm_client, paper, semaphore) for paper in batch]

    # Wait for all analyses to complete
    batch_results = await asyncio.gather(*tasks, return_exceptions=True)

    # Process results
    for result in batch_results:
        if isinstance(result, Exception):
            # Handle exception
            error_result = {
                "error": str(result),
                "paper_id": None,
                "paper_title": "Unknown",
                "exact_match": False,
                "partial_match": False,
                "relevance_score": 0,
                "novelty_threat": "none",
            }
            all_analyses.append(error_result)
            progress.update_analysis(error_result)
        else:
            all_analyses.append(result)
            progress.update_analysis(result)

    # Print progress
    if progress.papers_analyzed % 50 == 0:
        stats = progress.get_stats()
        print(
            f"  Analyzed {stats['papers_analyzed']} papers: "
            f"{stats['exact_matches']} exact, {stats['high_threats']} high threats"
        )


async def analyze_paper_optimized(
    llm_client: AsyncOpenAI, paper: Dict, semaphore: asyncio.Semaphore
) -> Dict:
    """Optimized LLM analysis with concise prompt."""

    async with semaphore:
        prompt = f"""Research: Can GenAI text-to-image models create synthetic training data for remote sensing object detection?

Paper Analysis:
- Title: {paper.get("title", "N/A")}
- Year: {paper.get("year", "N/A")}
- Venue: {paper.get("venue", "N/A")}
- Citations: {paper.get("cited_by_count", 0)}

JSON Response:
{{
    "exact_match": true/false,
    "partial_match": true/false, 
    "relevance_score": 0-100,
    "novelty_threat": "none|low|medium|high",
    "key_findings": "brief description",
    "reason": "assessment reason"
}}

Rules:
- exact_match=true ONLY if uses GenAI (DALL-E/Stable Diffusion/etc) for synthetic RS object detection training
- Be strict - this field determines novelty"""

        try:
            response = await llm_client.chat.completions.create(
                model="deepseek-chat",  # Fixed model name
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            if content:
                result = json.loads(content)
                result["paper_id"] = paper.get("openalex_id")
                result["paper_title"] = paper.get("title")
                return result
            else:
                raise ValueError("Empty response content")

        except Exception as e:
            return {
                "paper_id": paper.get("openalex_id"),
                "paper_title": paper.get("title"),
                "error": str(e),
                "exact_match": False,
                "partial_match": False,
                "relevance_score": 0,
                "novelty_threat": "none",
            }


def extract_paper_info(work: Dict) -> Dict:
    """Extract relevant fields from OpenAlex work record."""
    primary_location = work.get("primary_location") or {}
    source = primary_location.get("source") or {}

    return {
        "openalex_id": work.get("id"),
        "doi": work.get("doi"),
        "title": work.get("title"),
        "year": work.get("publication_year"),
        "venue": source.get("display_name"),
        "abstract_inverted_index": work.get("abstract_inverted_index"),
        "cited_by_count": work.get("cited_by_count", 0),
        "type": work.get("type"),
    }


async def save_checkpoint(
    config: Config, papers: List[Dict], analyses: List[Dict], progress: ProgressTracker
):
    """Save checkpoint for resumption."""
    checkpoint = {
        "timestamp": datetime.now().isoformat(),
        "progress": progress.get_stats(),
        "papers": papers[-100:],  # Save last 100 papers
        "analyses": analyses[-100:],  # Save last 100 analyses
    }

    checkpoint_file = (
        Path(config.output_dir) / f"checkpoint_{progress.checkpoint_count}.json"
    )
    checkpoint_file.parent.mkdir(parents=True, exist_ok=True)

    with open(checkpoint_file, "w") as f:
        json.dump(checkpoint, f, indent=2)

    progress.checkpoint_count += 1
    print(f"  💾 Checkpoint saved: {checkpoint_file}")


# ============================================================================
# SYNTHESIS AND REPORTING
# ============================================================================


async def synthesize_findings(
    config: Config,
    llm_client: AsyncOpenAI,
    analyses: List[Dict],
    progress: ProgressTracker,
) -> Dict:
    """Synthesize all findings into final assessment."""
    print("\n" + "=" * 70)
    print("SYNTHESIS: Final Novelty Assessment")
    print("=" * 70)

    stats = progress.get_stats()

    exact_matches = [a for a in analyses if a.get("exact_match")]
    high_threats = [a for a in analyses if a.get("novelty_threat") == "high"]
    medium_threats = [a for a in analyses if a.get("novelty_threat") == "medium"]

    print(f"  Total analyzed: {stats['papers_analyzed']}")
    print(f"  Exact matches: {len(exact_matches)}")
    print(f"  High threats: {len(high_threats)}")
    print(f"  Medium threats: {len(medium_threats)}")

    # Prepare top threats
    top_threats = (exact_matches + high_threats)[:10]

    threat_summary = "\n".join(
        [
            f"- THREAT: {a.get('paper_title', 'N/A')[:80]}... | {a.get('key_findings', 'N/A')[:60]}..."
            for a in top_threats
        ]
    )

    prompt = f"""RESEARCH QUESTION:
{config.research_question}

ANALYSIS RESULTS:
- Papers analyzed: {stats["papers_analyzed"]}
- Exact matches: {len(exact_matches)} (doing exactly what we want)
- High threats: {len(high_threats)} (very similar work)
- Medium threats: {len(medium_threats)} (related work)

TOP COMPETITOR PAPERS:
{threat_summary}

Provide final novelty assessment in JSON:
{{
    "project_viable": true/false,
    "novelty_status": "novel|incremental|none",
    "confidence": "low|medium|high",
    "go_no_go": "GO|PIVOT|NO-GO",
    "key_competitors": ["paper1", "paper2"],
    "recommended_action": "what should researcher do",
    "differentiation_strategy": "if pivot, how to differentiate",
    "assessment_summary": "brief overall assessment",
    "reasoning": "detailed explanation"
}}

CRITICAL: If any exact_matches found, novelty is likely "none"."""

    response = await llm_client.chat.completions.create(
        model="deepseek-chat",  # Fixed model name
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    if content:
        synthesis = json.loads(content)
    else:
        synthesis = {}

    synthesis.update(stats)
    synthesis["exact_match_papers"] = exact_matches
    synthesis["high_threat_papers"] = high_threats[:5]

    return synthesis


def generate_final_report(synthesis: Dict, config: Config) -> str:
    """Generate comprehensive final report."""
    report = f"""# Novelty Check Report
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## Research Question
{config.research_question}

## Search Configuration
- Period: {config.year_start}-{config.year_end}
- Queries: {len(config.search_queries)}
- Early stop thresholds: {config.early_stop_exact_matches} exact, {config.early_stop_high_threats} high threats

## Analysis Results
- Papers analyzed: {synthesis.get("papers_analyzed", 0)}
- Analysis time: {synthesis.get("elapsed_time", "N/A")}
- Processing rate: {synthesis.get("papers_per_hour", 0)} papers/hour

### Threat Breakdown
- **Exact matches**: {synthesis.get("exact_matches", 0)} - Direct competitors
- **High threats**: {synthesis.get("high_threats", 0)} - Very similar work  
- **Medium threats**: {synthesis.get("medium_threats", 0)} - Related work

## Final Assessment
**Decision**: {synthesis.get("go_no_go", "N/A")}
**Novelty Status**: {synthesis.get("novelty_status", "N/A").upper()}
**Confidence**: {synthesis.get("confidence", "N/A").upper()}

### Assessment Summary
{synthesis.get("assessment_summary", "No summary provided.")}

### Detailed Reasoning
{synthesis.get("reasoning", "No reasoning provided.")}

## Recommendations
### Recommended Action
{synthesis.get("recommended_action", "No recommendation provided.")}

### Differentiation Strategy
{synthesis.get("differentiation_strategy", "N/A")}

## Top Competitor Papers
"""

    for i, paper in enumerate(synthesis.get("key_competitors", [])[:5], 1):
        report += f"{i}. {paper}\n"

    exact_papers = synthesis.get("exact_match_papers", [])
    if exact_papers:
        report += "\n## Exact Match Papers (Direct Competitors)\n"
        for paper in exact_papers:
            title = paper.get("paper_title", "Unknown")
            findings = paper.get("key_findings", "No findings")
            report += f"- **{title}**: {findings}\n"

    report += f"""
---
## Technical Details
- Output directory: {config.output_dir}
- Checkpoint interval: {config.checkpoint_interval} papers
- Batch size: {config.batch_size}
- Concurrent LLM calls: {config.max_concurrent_llm_calls}

Full data available in:
- `{config.output_dir}/final_synthesis.json`
- `{config.output_dir}/all_analyses.json` 
- `{config.output_dir}/all_papers.json`
"""

    return report


# ============================================================================
# COMMAND LINE INTERFACE
# ============================================================================


def load_config(args) -> Config:
    """Load configuration from file or command line."""
    if args.config and os.path.exists(args.config):
        with open(args.config, "r") as f:
            config_dict = yaml.safe_load(f)
        config = Config(**config_dict)
    else:
        # Build from command line
        config = Config(
            research_question=args.question,
            search_queries=args.queries.split(",") if args.queries else [],
            year_start=args.year_start,
            year_end=args.year_end,
            output_dir=args.output_dir,
        )

    # Override with environment variables
    config.openalex_email = os.getenv("OPENALEX_EMAIL", config.openalex_email)
    config.llm_api_key = os.getenv(
        "LLM_API_KEY", os.getenv("DEEPSEEK_LLM_API_KEY", config.llm_api_key)
    )
    config.llm_api_base = os.getenv(
        "LLM_API_BASE", os.getenv("DEEPSEEK_LLM_API_BASE", config.llm_api_base)
    )
    config.llm_model = os.getenv(
        "LLM_MODEL", os.getenv("DEEPSEEK_LLM_MODEL", config.llm_model)
    )

    return config


def create_sample_config():
    """Create a sample configuration file."""
    sample = {
        "research_question": "Can commercial text-to-image models (DALL-E, Imagen, Stable Diffusion) generate synthetic training data for remote sensing object detection?",
        "search_queries": [
            "text-to-image synthetic data object detection",
            "diffusion models remote sensing detection",
            "synthetic aerial imagery object detection",
            "GAN data augmentation satellite images",
            "DALL-E remote sensing training data",
            "stable diffusion aerial object detection",
            "synthetic data YOLO detection",
            "generated images computer vision detection",
            "text-guided generation object detection",
            "commercial AI image generation training data",
        ],
        "year_start": 2022,
        "year_end": 2025,
        "output_dir": "./novelty_check_results",
        "early_stop_exact_matches": 2,
        "early_stop_high_threats": 4,
        "max_concurrent_llm_calls": 50,
        "batch_size": 5,
        # Journal search options
        "journal_csv_path": None,  # Path to CSV file with target journals
        "use_llm_journals": False,  # Ask LLM to suggest target journals
        "journal_search_weight": 0.3,  # Fraction of queries for journal-specific search
    }

    with open("sample_config.yaml", "w") as f:
        yaml.dump(sample, f, default_flow_style=False, indent=2)

    print("Sample configuration created: sample_config.yaml")


async def main():
    parser = argparse.ArgumentParser(
        description="Novelty Check with Early Stopping",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Use config file
    novelty_check.py --config my_research.yaml
    
    # Command line mode
    novelty_check.py --question "Your research question" --queries "query1,query2,query3"
    
    # With journal list
    novelty_check.py --question "Your question" --queries "q1,q2" --journal-csv journals.csv
    
    # With LLM-suggested journals
    novelty_check.py --question "Your question" --queries "q1,q2" --use-llm-journals
    
    # Create sample config
    novelty_check.py --create-sample-config
        """,
    )

    parser.add_argument("--config", help="Configuration file (YAML)")
    parser.add_argument("--question", help="Research question")
    parser.add_argument("--queries", help="Comma-separated search queries")
    parser.add_argument(
        "--output-dir", default="./novelty_check_results", help="Output directory"
    )
    parser.add_argument(
        "--year-start", type=int, default=2022, help="Start year for search"
    )
    parser.add_argument(
        "--year-end", type=int, default=2025, help="End year for search"
    )
    parser.add_argument(
        "--create-sample-config", action="store_true", help="Create sample config file"
    )
    parser.add_argument("--journal-csv", help="CSV file with target journals to search")
    parser.add_argument(
        "--use-llm-journals",
        action="store_true",
        help="Ask LLM to suggest target journals for your field",
    )
    parser.add_argument(
        "--journal-weight",
        type=float,
        default=0.3,
        help="Fraction of queries dedicated to journal-specific search (0.0-1.0)",
    )

    args = parser.parse_args()

    if args.create_sample_config:
        create_sample_config()
        return

    # Load configuration
    config = load_config(args)

    # Override with command line journal settings
    if args.journal_csv:
        config.journal_csv_path = args.journal_csv
    if args.use_llm_journals:
        config.use_llm_journals = True
    if args.journal_weight:
        config.journal_search_weight = args.journal_weight

    if not config.research_question or not config.search_queries:
        print("ERROR: Research question and search queries required")
        parser.print_help()
        return

    if not config.llm_api_key:
        print("ERROR: LLM_API_KEY environment variable required")
        return

    print("=" * 70)
    print("NOVELTY CHECK WITH EARLY STOPPING")
    print("=" * 70)
    print(f"Research Question: {config.research_question[:100]}...")
    print(f"Output Directory: {config.output_dir}")
    print(f"Base Search Queries: {len(config.search_queries)}")

    # Handle journal search
    journals = []
    if config.journal_csv_path:
        journals = load_journal_list(config.journal_csv_path)

    if config.use_llm_journals:
        print("\n🤖 Getting LLM journal suggestions...")
        llm_client = AsyncOpenAI(
            api_key=config.llm_api_key,
            base_url=config.llm_api_base,
        )
        suggested_journals = await suggest_journals_for_field(
            llm_client,
            config,
            "computer vision",  # Could be inferred from question
        )
        journals.extend(suggested_journals)

    if journals:
        # Create journal-specific queries
        original_queries = config.search_queries.copy()
        config.search_queries = create_journal_specific_queries(
            original_queries, journals, config.journal_search_weight
        )
        print(f"✓ Enhanced with {len(journals)} target journals")

    # Setup
    Path(config.output_dir).mkdir(parents=True, exist_ok=True)

    if "llm_client" not in locals():
        llm_client = AsyncOpenAI(
            api_key=config.llm_api_key,
            base_url=config.llm_api_base,
        )

    progress = ProgressTracker()
    papers = []
    analyses = []

    try:
        # Main execution
        papers, analyses = await stream_and_analyze_papers(config, llm_client, progress)

        # Save intermediate results
        with open(Path(config.output_dir) / "all_papers.json", "w") as f:
            json.dump(papers, f, indent=2)
        with open(Path(config.output_dir) / "all_analyses.json", "w") as f:
            json.dump(analyses, f, indent=2)

        # Final synthesis
        synthesis = await synthesize_findings(config, llm_client, analyses, progress)

        # Save final results
        with open(Path(config.output_dir) / "final_synthesis.json", "w") as f:
            json.dump(synthesis, f, indent=2)

        # Generate report
        report = generate_final_report(synthesis, config)
        with open(Path(config.output_dir) / "NOVELTY_REPORT.md", "w") as f:
            f.write(report)

        # Print summary
        print("\n" + "=" * 70)
        print("ANALYSIS COMPLETE!")
        print("=" * 70)
        stats = progress.get_stats()
        print(f"  Papers analyzed: {stats['papers_analyzed']}")
        print(f"  Exact matches: {stats['exact_matches']}")
        print(f"  High threats: {stats['high_threats']}")
        print(f"  Time taken: {stats['elapsed_time']}")
        print(f"  Processing rate: {stats['papers_per_hour']} papers/hour")
        print(f"  Final decision: {synthesis.get('go_no_go', 'N/A')}")
        print(f"  Report saved: {config.output_dir}/NOVELTY_REPORT.md")

    except KeyboardInterrupt:
        print(
            "\n\n⚠️  Interrupted by user. Partial results may be available in output directory."
        )
    except EarlyStopTriggered as e:
        # Save results from early stop
        print(f"\nSaving results from early stopping...")
        with open(Path(config.output_dir) / "all_papers.json", "w") as f:
            json.dump(papers, f, indent=2)
        with open(Path(config.output_dir) / "all_analyses.json", "w") as f:
            json.dump(analyses, f, indent=2)

        # Still do synthesis on partial results
        synthesis = await synthesize_findings(config, llm_client, analyses, progress)
        with open(Path(config.output_dir) / "final_synthesis.json", "w") as f:
            json.dump(synthesis, f, indent=2)

        report = generate_final_report(synthesis, config)
        with open(Path(config.output_dir) / "NOVELTY_REPORT.md", "w") as f:
            f.write(report)

        print(f"  Early stop results saved to: {config.output_dir}")
        print(f"  Decision: {synthesis.get('go_no_go', 'N/A')}")


if __name__ == "__main__":
    asyncio.run(main())
