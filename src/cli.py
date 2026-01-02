#!/usr/bin/env python3
"""
Qwen Image Generator - Command Line Interface

Usage:
    # Image Editing (input image + prompt)
    python cli.py edit --image input.jpg --prompt "Add a sunset in background"

    # Text to Image
    python cli.py t2i --prompt "A beautiful landscape with mountains"

    # With options
    python cli.py edit --image input.jpg --prompt "..." --aspect-ratio 16:9 --seed 42
"""

import os
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from generator import QwenImageGenerator, GenerationConfig, ASPECT_RATIOS

console = Console()


def print_banner():
    """Print welcome banner."""
    banner = """
╔═══════════════════════════════════════════════════════╗
║          Qwen Image Generator Tool                    ║
║      Text-to-Image & Image Editing                    ║
╚═══════════════════════════════════════════════════════╝
    """
    console.print(Panel(banner, style="bold blue"))


def print_config(config: dict):
    """Print generation configuration."""
    table = Table(title="Generation Config", show_header=True)
    table.add_column("Parameter", style="cyan")
    table.add_column("Value", style="green")

    for key, value in config.items():
        table.add_row(str(key), str(value))

    console.print(table)


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Qwen Image Generator - Generate and edit images with AI."""
    pass


@cli.command()
@click.option(
    "--image",
    "-i",
    required=True,
    type=click.Path(exists=True),
    help="Path to input image",
)
@click.option("--prompt", "-p", required=True, help="Edit prompt/instruction")
@click.option("--output-dir", "-o", default="outputs", help="Output directory")
@click.option("--steps", default=40, help="Number of inference steps")
@click.option("--cfg-scale", default=4.0, help="CFG scale (true_cfg_scale)")
@click.option("--seed", default=None, type=int, help="Random seed for reproducibility")
@click.option("--num-images", "-n", default=1, help="Number of images to generate")
@click.option("--no-save", is_flag=True, help="Don't save images to disk")
def edit(image, prompt, output_dir, steps, cfg_scale, seed, num_images, no_save):
    """
    Edit an image using Qwen-Image-Edit.

    Example:
        python cli.py edit -i photo.jpg -p "Change the sky to sunset colors"
    """
    print_banner()

    console.print(f"\n[bold green]Mode:[/] Image Editing")
    console.print(f"[bold green]Input:[/] {image}")
    console.print(f"[bold green]Prompt:[/] {prompt}")

    # Create config
    config = GenerationConfig(
        num_inference_steps=steps,
        true_cfg_scale=cfg_scale,
        seed=seed,
        num_images=num_images,
        output_dir=output_dir,
    )

    print_config(
        {
            "Steps": steps,
            "CFG Scale": cfg_scale,
            "Seed": seed or "random",
            "Num Images": num_images,
            "Output Dir": output_dir,
        }
    )

    # Initialize generator
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Loading model...", total=None)
        generator = QwenImageGenerator(mode="edit")
        generator.load_model()
        progress.update(task, description="Model loaded!")

    # Generate
    console.print("\n[bold yellow]Generating...[/]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Processing image...", total=None)
        images = generator.edit(
            image=image,
            prompt=prompt,
            config=config,
            save=not no_save,
        )
        progress.update(task, description="Done!")

    console.print(f"\n[bold green]Generated {len(images)} image(s)![/]")

    if not no_save:
        console.print(f"[bold blue]Saved to: {output_dir}/[/]")


@cli.command()
@click.option("--prompt", "-p", required=True, help="Image description prompt")
@click.option("--output-dir", "-o", default="outputs", help="Output directory")
@click.option(
    "--aspect-ratio",
    "-ar",
    default="1:1",
    type=click.Choice(list(ASPECT_RATIOS.keys())),
    help="Aspect ratio for generated image",
)
@click.option("--steps", default=50, help="Number of inference steps")
@click.option("--cfg-scale", default=4.0, help="CFG scale (true_cfg_scale)")
@click.option("--seed", default=None, type=int, help="Random seed for reproducibility")
@click.option("--num-images", "-n", default=1, help="Number of images to generate")
@click.option("--negative-prompt", "-np", default=" ", help="Negative prompt")
@click.option("--no-save", is_flag=True, help="Don't save images to disk")
def t2i(
    prompt,
    output_dir,
    aspect_ratio,
    steps,
    cfg_scale,
    seed,
    num_images,
    negative_prompt,
    no_save,
):
    """
    Generate image from text prompt using Qwen-Image.

    Example:
        python cli.py t2i -p "A futuristic city at night" -ar 16:9
    """
    print_banner()

    width, height = ASPECT_RATIOS[aspect_ratio]

    console.print(f"\n[bold green]Mode:[/] Text to Image")
    console.print(f"[bold green]Prompt:[/] {prompt}")

    # Create config
    config = GenerationConfig(
        width=width,
        height=height,
        num_inference_steps=steps,
        true_cfg_scale=cfg_scale,
        seed=seed,
        num_images=num_images,
        output_dir=output_dir,
        negative_prompt=negative_prompt,
    )

    print_config(
        {
            "Aspect Ratio": aspect_ratio,
            "Resolution": f"{width}x{height}",
            "Steps": steps,
            "CFG Scale": cfg_scale,
            "Seed": seed or "random",
            "Num Images": num_images,
            "Output Dir": output_dir,
        }
    )

    # Initialize generator
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Loading model...", total=None)
        generator = QwenImageGenerator(mode="t2i")
        generator.load_model()
        progress.update(task, description="Model loaded!")

    # Generate
    console.print("\n[bold yellow]Generating...[/]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Creating image...", total=None)
        images = generator.generate(
            prompt=prompt,
            config=config,
            save=not no_save,
        )
        progress.update(task, description="Done!")

    console.print(f"\n[bold green]Generated {len(images)} image(s)![/]")

    if not no_save:
        console.print(f"[bold blue]Saved to: {output_dir}/[/]")


@cli.command()
def info():
    """Show information about available models and options."""
    print_banner()

    console.print("\n[bold cyan]Available Models:[/]")
    console.print("  - Qwen-Image-2512: Text to Image generation")
    console.print("  - Qwen-Image-Edit-2511: Image editing with input image + prompt")

    console.print("\n[bold cyan]Available Aspect Ratios:[/]")
    table = Table(show_header=True)
    table.add_column("Ratio", style="cyan")
    table.add_column("Resolution", style="green")

    for ratio, (w, h) in ASPECT_RATIOS.items():
        table.add_row(ratio, f"{w}x{h}")

    console.print(table)

    console.print("\n[bold cyan]Hardware Requirements:[/]")
    console.print("  - GPU: NVIDIA GPU with 24GB+ VRAM recommended")
    console.print("  - RAM: 32GB+ system memory")
    console.print("  - Storage: ~40GB for model weights")


@cli.command()
def check():
    """Check system compatibility and dependencies."""
    print_banner()

    console.print("\n[bold cyan]Checking dependencies...[/]")

    checks = {}

    # Check Python
    import platform

    checks["Python"] = f"{platform.python_version()}"

    # Check PyTorch
    try:
        import torch

        checks["PyTorch"] = f"{torch.__version__}"
        checks["CUDA Available"] = str(torch.cuda.is_available())
        if torch.cuda.is_available():
            checks["CUDA Version"] = torch.version.cuda or "N/A"
            checks["GPU"] = torch.cuda.get_device_name(0)
        checks["MPS Available"] = str(torch.backends.mps.is_available())
    except ImportError:
        checks["PyTorch"] = "NOT INSTALLED"

    # Check Transformers
    try:
        import transformers

        checks["Transformers"] = transformers.__version__
    except ImportError:
        checks["Transformers"] = "NOT INSTALLED"

    # Check Diffusers
    try:
        import diffusers

        checks["Diffusers"] = diffusers.__version__
    except ImportError:
        checks["Diffusers"] = "NOT INSTALLED"

    # Check PIL
    try:
        import PIL

        checks["Pillow"] = PIL.__version__
    except ImportError:
        checks["Pillow"] = "NOT INSTALLED"

    # Print results
    table = Table(title="System Check", show_header=True)
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")

    for key, value in checks.items():
        style = "red" if "NOT INSTALLED" in str(value) else "green"
        table.add_row(key, f"[{style}]{value}[/{style}]")

    console.print(table)


if __name__ == "__main__":
    cli()
