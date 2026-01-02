#!/usr/bin/env python3
"""
Together AI Usage Tracker & Credit Monitor

Together AI doesn't have a public API for checking credits,
so we track usage locally and estimate remaining credits.

Usage:
    python check_credits.py              # Show status
    python check_credits.py --test       # Test API and generate sample image
    python check_credits.py --reset      # Reset usage tracking
"""

import os
import json
import argparse
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
load_dotenv(Path(__file__).parent / ".env")

# Pricing (per megapixel)
PRICING = {
    "Qwen/Qwen-Image": 0.0058,  # ~172 images per $1
    "Qwen/Qwen-Image-Edit": 0.0032,  # ~312 images per $1
    "FLUX.1-schnell": 0.0027,  # ~370 images per $1 (cheapest)
    "FLUX.1-dev": 0.025,
    "FLUX.1-pro": 0.05,
}

# Usage tracking file
USAGE_FILE = Path(__file__).parent / "outputs" / ".usage_tracking.json"


def load_usage():
    """Load usage tracking data."""
    if USAGE_FILE.exists():
        with open(USAGE_FILE) as f:
            return json.load(f)
    return {
        "initial_credits": 5.0,  # Together AI free tier
        "total_spent": 0.0,
        "generations": [],
        "created_at": datetime.now().isoformat(),
    }


def save_usage(data):
    """Save usage tracking data."""
    USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(USAGE_FILE, "w") as f:
        json.dump(data, f, indent=2)


def track_generation(model: str, width: int, height: int, steps: int = 28):
    """Track a generation and update usage."""
    usage = load_usage()

    # Calculate megapixels
    megapixels = (width * height) / 1_000_000

    # Get price per MP
    price_per_mp = PRICING.get(model, 0.01)

    # Calculate cost
    cost = megapixels * price_per_mp

    # Update usage
    usage["total_spent"] += cost
    usage["generations"].append(
        {
            "model": model,
            "width": width,
            "height": height,
            "megapixels": megapixels,
            "cost": cost,
            "timestamp": datetime.now().isoformat(),
        }
    )

    save_usage(usage)
    return cost


def get_status():
    """Get current usage status."""
    usage = load_usage()

    remaining = usage["initial_credits"] - usage["total_spent"]

    return {
        "initial_credits": usage["initial_credits"],
        "total_spent": usage["total_spent"],
        "remaining_credits": max(0, remaining),
        "total_generations": len(usage["generations"]),
        "created_at": usage.get("created_at", "Unknown"),
    }


def print_status():
    """Print formatted status."""
    status = get_status()

    print("=" * 50)
    print("  Together AI Credit Tracker")
    print("=" * 50)
    print()
    print(f"  Initial Credits:     ${status['initial_credits']:.2f}")
    print(f"  Total Spent:         ${status['total_spent']:.4f}")
    print(f"  Remaining Credits:   ${status['remaining_credits']:.4f}")
    print(f"  Total Generations:   {status['total_generations']}")
    print()

    # Estimate remaining images
    remaining = status["remaining_credits"]
    print("  Estimated Remaining Images:")
    print(f"    - Qwen-Image:      ~{int(remaining / 0.0058)} images (1MP)")
    print(f"    - Qwen-Image-Edit: ~{int(remaining / 0.0032)} images (1MP)")
    print(f"    - FLUX.1-schnell:  ~{int(remaining / 0.0027)} images (1MP)")
    print()

    # Progress bar
    pct = (status["total_spent"] / status["initial_credits"]) * 100
    bar_len = 30
    filled = int(bar_len * pct / 100)
    bar = "█" * filled + "░" * (bar_len - filled)
    print(f"  Usage: [{bar}] {pct:.1f}%")
    print()

    if remaining < 0.5:
        print("  ⚠️  Warning: Credits running low!")
    elif remaining < 1.0:
        print("  ⚡ Credits getting low, consider topping up")
    else:
        print("  ✅ Credits OK")

    print()
    print("=" * 50)
    print("  Check balance at: https://api.together.ai/settings/billing")
    print("=" * 50)


def test_api():
    """Test API with a cheap image generation."""
    import requests

    api_key = os.getenv("TOGETHER_API_KEY")

    if not api_key:
        print("\n❌ API key not found!")
        print("   Set TOGETHER_API_KEY in .env file or environment variable.")
        print("   Get your FREE key at: https://api.together.ai/signup")
        return False

    print("\nTesting Together AI API...")
    print(f"API Key: {api_key[:20]}...{api_key[-10:]}")

    # Use the cheapest model for testing
    payload = {
        "model": "black-forest-labs/FLUX.1-schnell",
        "prompt": "A simple test image of a blue circle",
        "width": 512,
        "height": 512,
        "steps": 4,
        "n": 1,
        "response_format": "url",
    }

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        response = requests.post(
            "https://api.together.xyz/v1/images/generations",
            headers=headers,
            json=payload,
            timeout=60,
        )

        if response.status_code == 200:
            result = response.json()
            print("\n✅ API Test PASSED!")
            print(f"   Model: {payload['model']}")
            print(f"   Size: {payload['width']}x{payload['height']}")

            if "data" in result and result["data"]:
                print(f"   Image URL: {result['data'][0].get('url', 'N/A')}")

                # Track this generation
                cost = track_generation(
                    model=payload["model"],
                    width=payload["width"],
                    height=payload["height"],
                )
                print(f"   Cost: ${cost:.6f}")

            return True
        else:
            error = response.json().get("error", {}).get("message", response.text)
            print(f"\n❌ API Test FAILED: {error}")
            return False

    except Exception as e:
        print(f"\n❌ API Test FAILED: {e}")
        return False


def reset_usage():
    """Reset usage tracking."""
    if USAGE_FILE.exists():
        USAGE_FILE.unlink()
    print("Usage tracking reset!")


def main():
    parser = argparse.ArgumentParser(description="Together AI Credit Tracker")
    parser.add_argument("--test", action="store_true", help="Test API connection")
    parser.add_argument("--reset", action="store_true", help="Reset usage tracking")
    parser.add_argument("--set-credits", type=float, help="Set initial credits amount")

    args = parser.parse_args()

    if args.reset:
        reset_usage()
        return

    if args.set_credits:
        usage = load_usage()
        usage["initial_credits"] = args.set_credits
        save_usage(usage)
        print(f"Initial credits set to ${args.set_credits:.2f}")
        return

    if args.test:
        test_api()
        print()

    print_status()


if __name__ == "__main__":
    main()
