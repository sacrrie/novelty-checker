#!/usr/bin/env python3
"""
Demo Novelty Check - Quick Example

Demonstrates the novelty check tool with a simple, testable research question.
"""

import subprocess
import sys
import tempfile
import yaml
from pathlib import Path


def create_demo_config():
    """Create a demo configuration for testing."""

    demo_config = {
        "research_question": "Can reinforcement learning improve chess AI performance beyond AlphaZero?",
        "search_queries": [
            "reinforcement learning chess AI",
            "AlphaZero improvements chess",
            "deep RL chess engines",
            "neural network chess programming",
            "self-play reinforcement learning chess",
            "Monte Carlo tree learning chess",
            "deep Q-learning chess",
            "policy gradient chess AI",
        ],
        "year_start": 2018,
        "year_end": 2025,
        "output_dir": "./demo_results",
        "early_stop_exact_matches": 1,  # Conservative for demo
        "early_stop_high_threats": 2,
        "max_concurrent_llm_calls": 20,  # Lower for demo
        "max_papers_per_query": 1000,  # Lower for demo
        "batch_size": 3,
        "checkpoint_interval": 50,
    }

    # Write to temp file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(demo_config, f, default_flow_style=False, indent=2)
        return f.name


def run_demo():
    """Run the demo novelty check."""

    print("=" * 70)
    print("NOVELTY CHECK - DEMO RUN")
    print("=" * 70)
    print(
        "Research Question: Can reinforcement learning improve chess AI performance beyond AlphaZero?"
    )
    print("This demo searches for recent work on RL-based chess engines.")
    print("Note: Using reduced parameters for quick demonstration.")
    print()

    # Create demo config
    config_file = create_demo_config()
    print(f"Created demo config: {config_file}")

    # Get the script directory
    current_dir = Path(__file__).parent
    project_root = current_dir.parent
    novelty_check_script = project_root / "scripts" / "novelty_check.py"

    if not novelty_check_script.exists():
        print(f"ERROR: novelty_check.py not found at {novelty_check_script}")
        return False

    try:
        # Run the novelty check
        cmd = [sys.executable, str(novelty_check_script), "--config", config_file]

        print("Running novelty check...")
        print("Command:", " ".join(cmd))
        print()

        result = subprocess.run(cmd, capture_output=False, text=True)

        return result.returncode == 0

    except KeyboardInterrupt:
        print("\nDemo interrupted by user")
        return False

    except Exception as e:
        print(f"ERROR running demo: {e}")
        return False

    finally:
        # Clean up temp file
        try:
            import os

            os.unlink(config_file)
        except:
            pass


def show_demo_summary():
    """Show expected demo behavior and interpretation."""

    print("\n" + "=" * 70)
    print("DEMO INTERPRETATION GUIDE")
    print("=" * 70)
    print("""
EXPECTED OUTCOMES:
================

1. GO Decision:
   - Means there's still room for RL improvements in chess
   - Look for specific angles not covered by existing work
   - Consider recent advances (2023-2024 papers)

2. PIVOT Decision:
   - Basic RL chess is done, but specific improvements possible
   - Examples: different architectures, training methods, evaluation
   - Narrow the research question to find novelty

3. NO-GO Decision:
   - Multiple exact matches found
   - Field may be saturated for this specific question
   - Consider different domain or problem formulation

WHAT TO LOOK FOR:
=================

- Exact matches: Papers doing exactly what you propose
- High threats: Very similar approaches  
- Medium threats: Related work with some overlap
- Processing speed: Should see ~20-50 papers/minute

SAMPLE COMMANDS FOR YOUR RESEARCH:
==================================

# Medical imaging
python novelty_check.py --question "Can diffusion models generate synthetic medical images for training?" --queries "diffusion models medical imaging,synthetic medical data generation"

# NLP  
python novelty_check.py --question "Can transformer architectures improve few-shot text classification?" --queries "transformer few-shot learning,text classification transformers"

# Robotics
python novelty_check.py --question "Can federated learning enable multi-robot coordination?" --queries "federated learning robotics,multi-agent coordination privacy"

# Use config files for complex research questions
python novelty_check.py --config my_research_config.yaml
""")


def main():
    """Main demo function."""

    print("🚀 Starting Novelty Check Demo...")
    print()

    # Check environment
    import os

    if not os.getenv("LLM_API_KEY"):
        print("⚠️  WARNING: LLM_API_KEY not set")
        print("   Set it with: export LLM_API_KEY='your-key'")
        print("   Demo will fail without API access")
        print()

    if not os.getenv("OPENALEX_EMAIL"):
        print("⚠️  WARNING: OPENALEX_EMAIL not set")
        print("   Set it with: export OPENALEX_EMAIL='your-email'")
        print("   OpenAlex may rate-limit without email")
        print()

    try:
        success = run_demo()

        if success:
            print("\n✅ Demo completed successfully!")
            print("   Check the output directory for detailed results.")
        else:
            print("\n❌ Demo failed")
            print("   Check the error messages above.")

        show_demo_summary()

    except Exception as e:
        print(f"Demo error: {e}")

    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
