#!/usr/bin/env python3
"""
Quick Test Script for Novelty Check

Run this script to verify your setup before running the full novelty check.
"""

import os
import sys
import asyncio
from pathlib import Path

# Add lib directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "lib"))

from novelty_checker import Config, ProgressTracker, analyze_paper_optimized
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()


async def test_api_connection():
    """Test LLM API connection with a simple call."""
    print("🔗 Testing LLM API connection...")

    api_key = os.getenv("LLM_API_KEY") or os.getenv("DEEPSEEK_LLM_API_KEY")
    api_base = os.getenv("LLM_API_BASE") or os.getenv(
        "DEEPSEEK_LLM_API_BASE", "https://api.deepseek.com"
    )
    model = os.getenv("LLM_MODEL") or os.getenv("DEEPSEEK_LLM_MODEL", "deepseek-chat")

    if not api_key:
        print("❌ ERROR: LLM_API_KEY not set")
        return False

    try:
        client = AsyncOpenAI(api_key=api_key, base_url=api_base)

        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": "Respond with 'API connection successful'"}
            ],
            temperature=0.1,
            max_tokens=20,
        )

        result = response.choices[0].message.content
        print(f"✅ API test successful: {result}")
        return True

    except Exception as e:
        print(f"❌ API connection failed: {e}")
        return False


def test_openalex_access():
    """Test OpenAlex API access."""
    print("\n📚 Testing OpenAlex API access...")

    email = os.getenv("OPENALEX_EMAIL", "your-email@example.com")

    try:
        import requests

        url = "https://api.openalex.org/works"
        params = {
            "search": "machine learning",
            "filter": "publication_year:2023",
            "per-page": 5,
            "mailto": email,
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        data = response.json()
        results = data.get("results", [])

        print(f"✅ OpenAlex access successful: Found {len(results)} test papers")
        if results:
            print(f"   Example: {results[0].get('title', 'N/A')[:60]}...")
        return True

    except Exception as e:
        print(f"❌ OpenAlex access failed: {e}")
        return False


async def test_paper_analysis():
    """Test paper analysis with a sample paper."""
    print("\n🔍 Testing paper analysis...")

    sample_paper = {
        "openalex_id": "https://openalex.org/W123456789",
        "title": "Using DALL-E to generate synthetic training data for object detection",
        "year": 2024,
        "venue": "CVPR Conference",
        "cited_by_count": 15,
        "type": "journal-article",
    }

    api_key = os.getenv("LLM_API_KEY") or os.getenv("DEEPSEEK_LLM_API_KEY")
    api_base = os.getenv("LLM_API_BASE") or os.getenv(
        "DEEPSEEK_LLM_API_BASE", "https://api.deepseek.com"
    )

    client = AsyncOpenAI(api_key=api_key, base_url=api_base)

    try:
        result = await analyze_paper_optimized(
            client, sample_paper, asyncio.Semaphore(1)
        )

        print("✅ Paper analysis successful:")
        print(f"   Title: {result.get('paper_title', 'N/A')[:50]}...")
        print(f"   Exact match: {result.get('exact_match', 'N/A')}")
        print(f"   Threat level: {result.get('novelty_threat', 'N/A')}")
        print(f"   Relevance: {result.get('relevance_score', 'N/A')}")
        print(f"   Findings: {result.get('key_findings', 'N/A')[:60]}...")

        return True

    except Exception as e:
        print(f"❌ Paper analysis failed: {e}")
        return False


def test_config_loading():
    """Test sample config loading."""
    print("\n⚙️  Testing configuration loading...")

    config_file = Path(__file__).parent / "sample_config.yaml"

    if not config_file.exists():
        print("❌ sample_config.yaml not found")
        return False

    try:
        import yaml

        with open(config_file, "r") as f:
            config_dict = yaml.safe_load(f)

        config = Config(**config_dict)

        print("✅ Configuration loading successful:")
        print(f"   Research question: {config.research_question[:60]}...")
        print(f"   Search queries: {len(config.search_queries)}")
        print(f"   Year range: {config.year_start}-{config.year_end}")
        print(
            f"   Early stop thresholds: {config.early_stop_exact_matches} exact, {config.early_stop_high_threats} high"
        )

        return True

    except Exception as e:
        print(f"❌ Configuration loading failed: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("NOVELTY CHECK - SETUP VERIFICATION")
    print("=" * 60)

    tests = [
        ("Configuration Loading", test_config_loading),
        ("OpenAlex API Access", test_openalex_access),
        ("LLM API Connection", asyncio.run(test_api_connection())),
        ("Paper Analysis", asyncio.run(test_paper_analysis())),
    ]

    results = []

    for test_name, test_result in tests:
        if asyncio.iscoroutine(test_result):
            test_result = asyncio.run(test_result)

        results.append((test_name, test_result))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = 0
    total = len(results)

    for test_name, test_result in results:
        status = "✅ PASS" if test_result else "❌ FAIL"
        print(f"{test_name:<25} {status}")
        if test_result:
            passed += 1

    print(f"\nOverall: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 Setup looks good! You can run the full novelty check:")
        print("   python novelty_check.py --config sample_config.yaml")
        print("   python novelty_check.py --create-sample-config")
    else:
        print("\n⚠️  Fix the failing tests before running full analysis")
        print("\nCommon issues:")
        print("- Set LLM_API_KEY environment variable")
        print("- Set OPENALEX_EMAIL environment variable")
        print("- Check internet connection")
        print("- Verify API key permissions")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
