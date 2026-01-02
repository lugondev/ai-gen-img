#!/usr/bin/env python3
"""
Example usage of Qwen Image Generator

This script demonstrates how to use the generator for various tasks.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from generator import QwenImageGenerator, GenerationConfig, ASPECT_RATIOS


def example_text_to_image():
    """Example: Generate image from text prompt."""
    print("\n" + "=" * 60)
    print("Example: Text to Image Generation")
    print("=" * 60)

    # Initialize generator
    generator = QwenImageGenerator(mode="t2i")
    generator.load_model()

    # Generate image
    prompt = "A serene Japanese garden with cherry blossoms, a small wooden bridge over a koi pond, morning mist, ultra realistic photography"

    config = GenerationConfig(
        width=1664,
        height=928,  # 16:9 aspect ratio
        num_inference_steps=50,
        true_cfg_scale=4.0,
        seed=42,
        output_dir="outputs/examples",
    )

    print(f"Prompt: {prompt}")
    print("Generating...")

    images = generator.generate(prompt=prompt, config=config)

    print(f"Generated {len(images)} image(s)")
    print("Done!")


def example_image_editing():
    """Example: Edit an existing image."""
    print("\n" + "=" * 60)
    print("Example: Image Editing")
    print("=" * 60)

    # Initialize generator
    generator = QwenImageGenerator(mode="edit")
    generator.load_model()

    # You need to have an input image
    input_image = "inputs/sample.jpg"  # Change this to your image path

    # Edit prompt
    prompt = "Change the background to a beautiful sunset beach"

    config = GenerationConfig(
        num_inference_steps=40,
        true_cfg_scale=4.0,
        seed=42,
        output_dir="outputs/examples",
    )

    print(f"Input: {input_image}")
    print(f"Prompt: {prompt}")
    print("Processing...")

    # Check if input exists
    if not Path(input_image).exists():
        print(f"Warning: {input_image} not found. Please provide a valid image path.")
        print("Skipping this example.")
        return

    images = generator.edit(image=input_image, prompt=prompt, config=config)

    print(f"Generated {len(images)} image(s)")
    print("Done!")


def example_batch_generation():
    """Example: Generate multiple images with different prompts."""
    print("\n" + "=" * 60)
    print("Example: Batch Generation")
    print("=" * 60)

    generator = QwenImageGenerator(mode="t2i")
    generator.load_model()

    prompts = [
        ("A cozy coffee shop interior with warm lighting", "4:3"),
        ("A futuristic cyberpunk city at night", "16:9"),
        ("Portrait of an elegant woman, oil painting style", "3:4"),
    ]

    for i, (prompt, aspect_ratio) in enumerate(prompts):
        print(f"\n[{i + 1}/{len(prompts)}] {prompt}")

        width, height = ASPECT_RATIOS[aspect_ratio]
        config = GenerationConfig(
            width=width,
            height=height,
            num_inference_steps=50,
            true_cfg_scale=4.0,
            seed=42 + i,
            output_dir="outputs/batch",
        )

        images = generator.generate(prompt=prompt, config=config)
        print(f"  Saved {len(images)} image(s)")

    print("\nBatch generation complete!")


def main():
    """Run examples."""
    import argparse

    parser = argparse.ArgumentParser(description="Qwen Image Generator Examples")
    parser.add_argument(
        "--example",
        choices=["t2i", "edit", "batch", "all"],
        default="all",
        help="Which example to run",
    )

    args = parser.parse_args()

    if args.example in ["t2i", "all"]:
        example_text_to_image()

    if args.example in ["edit", "all"]:
        example_image_editing()

    if args.example in ["batch", "all"]:
        example_batch_generation()


if __name__ == "__main__":
    main()
