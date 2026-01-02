"""
Qwen Image Generator - API Client (RECOMMENDED - No GPU Required!)

Best option for users without powerful GPU.
Together AI offers the best price: ~$0.006/image

Setup:
1. Get FREE API key from https://api.together.ai/signup ($5 free credit)
2. Create .env file with: TOGETHER_API_KEY=your_key
3. Run: python src/api_client.py

Pricing (Together AI - Best Value):
- Text to Image: $0.0058/MP (~172 images per $1)
- Image Editing: $0.0032/MP (~312 images per $1)
"""

import os
import sys
import json
import base64
import requests
from pathlib import Path
from typing import Optional, List, Union
from datetime import datetime
from PIL import Image
from io import BytesIO
from dotenv import load_dotenv

# Load .env file from project root
load_dotenv(Path(__file__).parent.parent / ".env")

# Usage tracking
USAGE_FILE = Path(__file__).parent.parent / "outputs" / ".usage_tracking.json"

PRICING = {
    "Qwen/Qwen-Image": 0.0058,
    "black-forest-labs/FLUX.1-schnell": 0.0027,
    "black-forest-labs/FLUX.1-kontext-dev": 0.025,
    "black-forest-labs/FLUX.1-kontext-pro": 0.04,
    "black-forest-labs/FLUX.1-kontext-max": 0.08,
}


def _load_usage():
    if USAGE_FILE.exists():
        with open(USAGE_FILE) as f:
            return json.load(f)
    return {"initial_credits": 5.0, "total_spent": 0.0, "generations": []}


def _save_usage(data):
    USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(USAGE_FILE, "w") as f:
        json.dump(data, f, indent=2)


def _track_generation(model: str, width: int, height: int):
    usage = _load_usage()
    mp = (width * height) / 1_000_000
    cost = mp * PRICING.get(model, 0.01)
    usage["total_spent"] += cost
    usage["generations"].append(
        {
            "model": model,
            "size": f"{width}x{height}",
            "cost": cost,
            "time": datetime.now().isoformat(),
        }
    )
    _save_usage(usage)
    return cost


def get_remaining_credits():
    """Get estimated remaining credits."""
    usage = _load_usage()
    return max(0, usage["initial_credits"] - usage["total_spent"])


# =============================================================================
# TOGETHER AI CLIENT (RECOMMENDED - Best Price!)
# =============================================================================


class TogetherAIClient:
    """
    RECOMMENDED API client using Together AI.

    Best price for Qwen-Image: ~$0.006 per image!
    Free $5 credit when you sign up.

    Get API key at: https://api.together.ai/signup

    Usage:
        client = TogetherAIClient()

        # Text to Image
        images = client.text_to_image("A beautiful sunset over mountains")

        # Image Editing
        images = client.edit_image("input.jpg", "Add a rainbow in the sky")
    """

    BASE_URL = "https://api.together.xyz/v1/images/generations"

    # Supported aspect ratios
    ASPECT_RATIOS = {
        "1:1": (1024, 1024),
        "16:9": (1280, 720),
        "9:16": (720, 1280),
        "4:3": (1024, 768),
        "3:4": (768, 1024),
        "3:2": (1152, 768),
        "2:3": (768, 1152),
    }

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Together AI client.

        Args:
            api_key: Together API key. If not provided, uses default or
                     reads from TOGETHER_API_KEY environment variable.
        """
        self.api_key = api_key or os.getenv("TOGETHER_API_KEY")

        if not self.api_key:
            raise ValueError(
                "API key required. Set TOGETHER_API_KEY in .env file or environment variable.\n"
                "Get your FREE key at: https://api.together.ai/signup"
            )

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _image_to_base64(self, image: Union[str, Path, Image.Image]) -> str:
        """Convert image to base64 data URL."""
        if isinstance(image, (str, Path)):
            with open(image, "rb") as f:
                img_data = f.read()
            # Detect image type
            if str(image).lower().endswith(".png"):
                mime = "image/png"
            else:
                mime = "image/jpeg"
        else:
            # PIL Image
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            img_data = buffer.getvalue()
            mime = "image/png"

        b64 = base64.b64encode(img_data).decode("utf-8")
        return f"data:{mime};base64,{b64}"

    def _save_images(
        self, images: List[Image.Image], output_dir: str, prefix: str
    ) -> List[str]:
        """Save images to disk."""
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved = []

        for i, img in enumerate(images):
            filepath = os.path.join(output_dir, f"{prefix}_{timestamp}_{i}.png")
            img.save(filepath)
            saved.append(filepath)
            print(f"[TogetherAI] Saved: {filepath}")

        return saved

    def text_to_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        aspect_ratio: str = "1:1",
        width: Optional[int] = None,
        height: Optional[int] = None,
        steps: int = 28,
        seed: Optional[int] = None,
        num_images: int = 1,
        output_dir: str = "outputs/api",
        save: bool = True,
    ) -> List[Image.Image]:
        """
        Generate images from text prompt.

        Args:
            prompt: Text description of the image
            negative_prompt: What to avoid in the image
            aspect_ratio: Aspect ratio ("1:1", "16:9", "9:16", etc.)
            width: Custom width (overrides aspect_ratio)
            height: Custom height (overrides aspect_ratio)
            steps: Number of inference steps (default: 28)
            seed: Random seed for reproducibility
            num_images: Number of images to generate (1-4)
            output_dir: Directory to save images
            save: Whether to save images to disk

        Returns:
            List of PIL Images

        Cost: ~$0.006 per image (1MP)
        """
        # Get dimensions
        if width is None or height is None:
            width, height = self.ASPECT_RATIOS.get(aspect_ratio, (1024, 1024))

        print(f"[TogetherAI] Generating: {prompt[:60]}...")
        print(f"[TogetherAI] Size: {width}x{height}, Steps: {steps}")

        payload = {
            "model": "Qwen/Qwen-Image",
            "prompt": prompt,
            "width": width,
            "height": height,
            "steps": steps,
            "n": num_images,
            "response_format": "b64_json",
        }

        if negative_prompt:
            payload["negative_prompt"] = negative_prompt

        if seed is not None:
            payload["seed"] = seed

        response = requests.post(self.BASE_URL, headers=self.headers, json=payload)

        if response.status_code != 200:
            error_msg = response.json().get("error", {}).get("message", response.text)
            raise Exception(f"API Error ({response.status_code}): {error_msg}")

        result = response.json()

        images = []
        for item in result.get("data", []):
            img_data = base64.b64decode(item["b64_json"])
            img = Image.open(BytesIO(img_data))
            images.append(img)

        # Track usage
        cost = _track_generation("Qwen/Qwen-Image", width, height)
        remaining = get_remaining_credits()
        print(f"[TogetherAI] Generated {len(images)} image(s)")
        print(f"[TogetherAI] Cost: ${cost:.4f} | Remaining: ${remaining:.4f}")

        if save and images:
            self._save_images(images, output_dir, "t2i")

        return images

    def edit_image(
        self,
        image: Union[str, Path, Image.Image],
        prompt: str,
        model: str = "black-forest-labs/FLUX.1-kontext-dev",
        width: Optional[int] = None,
        height: Optional[int] = None,
        steps: int = 28,
        seed: Optional[int] = None,
        output_dir: str = "outputs/api",
        save: bool = True,
    ) -> List[Image.Image]:
        """
        Edit an image based on text prompt using FLUX Kontext.

        Args:
            image: Input image (path or PIL Image)
            prompt: Edit instruction
            model: Model to use for editing:
                - "black-forest-labs/FLUX.1-kontext-dev" (default, cheapest)
                - "black-forest-labs/FLUX.1-kontext-pro" (better quality)
                - "black-forest-labs/FLUX.1-kontext-max" (best quality)
            width: Output width (optional, defaults to input size)
            height: Output height (optional, defaults to input size)
            steps: Number of inference steps
            seed: Random seed for reproducibility
            output_dir: Directory to save images
            save: Whether to save images

        Returns:
            List of edited PIL Images

        Cost: ~$0.025-0.08 per image depending on model
        """
        print(f"[TogetherAI] Editing image with {model.split('/')[-1]}...")
        print(f"[TogetherAI] Prompt: {prompt[:60]}...")

        # Convert image to base64 URL
        image_url = self._image_to_base64(image)

        payload = {
            "model": model,
            "prompt": prompt,
            "image_url": image_url,
            "steps": steps,
            "n": 1,
            "response_format": "b64_json",
        }

        # Add output dimensions if specified
        if width is not None:
            payload["width"] = width
        if height is not None:
            payload["height"] = height

        if seed is not None:
            payload["seed"] = seed

        response = requests.post(self.BASE_URL, headers=self.headers, json=payload)

        if response.status_code != 200:
            error_msg = response.json().get("error", {}).get("message", response.text)
            raise Exception(f"API Error ({response.status_code}): {error_msg}")

        result = response.json()

        images = []
        for item in result.get("data", []):
            img_data = base64.b64decode(item["b64_json"])
            img = Image.open(BytesIO(img_data))
            images.append(img)

        # Track usage (estimate - kontext pricing varies)
        out_w = width or 1024
        out_h = height or 1024
        cost = _track_generation(model, out_w, out_h)
        remaining = get_remaining_credits()
        print(f"[TogetherAI] Generated {len(images)} image(s)")
        print(f"[TogetherAI] Est. Cost: ${cost:.4f} | Remaining: ${remaining:.4f}")

        if save and images:
            self._save_images(images, output_dir, "edit")

        return images

    def combine_images(
        self,
        images: List[Union[str, Path, Image.Image]],
        layout: str = "grid",
        gap: int = 10,
        background_color: str = "white",
        output_size: Optional[tuple] = None,
        output_dir: str = "outputs/api",
        save: bool = True,
    ) -> Image.Image:
        """
        Combine multiple images into one.

        Args:
            images: List of images (paths or PIL Images), 2-9 images
            layout: Layout style:
                - "grid": Auto grid (2x2, 3x3, etc.)
                - "horizontal": Side by side
                - "vertical": Stacked vertically
                - "2x2", "2x3", "3x2", "3x3": Specific grid
            gap: Gap between images in pixels
            background_color: Background color ("white", "black", "transparent")
            output_size: Optional (width, height) for final image
            output_dir: Directory to save output
            save: Whether to save the combined image

        Returns:
            Combined PIL Image
        """
        print(f"[Combine] Combining {len(images)} images with layout: {layout}")

        # Load all images
        pil_images = []
        for img in images:
            if isinstance(img, (str, Path)):
                pil_images.append(Image.open(img).convert("RGBA"))
            else:
                pil_images.append(img.convert("RGBA"))

        if len(pil_images) < 2:
            raise ValueError("Need at least 2 images to combine")

        if len(pil_images) > 9:
            raise ValueError("Maximum 9 images supported")

        # Determine grid dimensions
        n = len(pil_images)
        if layout == "horizontal":
            cols, rows = n, 1
        elif layout == "vertical":
            cols, rows = 1, n
        elif layout == "2x2":
            cols, rows = 2, 2
        elif layout == "2x3":
            cols, rows = 2, 3
        elif layout == "3x2":
            cols, rows = 3, 2
        elif layout == "3x3":
            cols, rows = 3, 3
        else:  # "grid" - auto
            import math

            cols = math.ceil(math.sqrt(n))
            rows = math.ceil(n / cols)

        # Calculate cell size (use largest image as reference)
        max_w = max(img.width for img in pil_images)
        max_h = max(img.height for img in pil_images)

        # Resize all images to same size
        cell_w, cell_h = max_w, max_h
        resized = []
        for img in pil_images:
            if img.size != (cell_w, cell_h):
                # Resize maintaining aspect ratio, then pad
                img.thumbnail((cell_w, cell_h), Image.Resampling.LANCZOS)
                # Create new image with padding
                padded = Image.new("RGBA", (cell_w, cell_h), background_color)
                offset_x = (cell_w - img.width) // 2
                offset_y = (cell_h - img.height) // 2
                padded.paste(img, (offset_x, offset_y))
                resized.append(padded)
            else:
                resized.append(img)

        # Calculate canvas size
        canvas_w = cols * cell_w + (cols - 1) * gap
        canvas_h = rows * cell_h + (rows - 1) * gap

        # Create canvas
        if background_color == "transparent":
            canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        else:
            canvas = Image.new("RGBA", (canvas_w, canvas_h), background_color)

        # Place images
        for idx, img in enumerate(resized):
            row = idx // cols
            col = idx % cols
            x = col * (cell_w + gap)
            y = row * (cell_h + gap)
            canvas.paste(img, (x, y))

        # Resize if output_size specified
        if output_size:
            canvas = canvas.resize(output_size, Image.Resampling.LANCZOS)

        # Convert to RGB for saving as PNG/JPG
        final = canvas.convert("RGB")

        print(f"[Combine] Created {final.width}x{final.height} combined image")

        if save:
            self._save_images([final], output_dir, "combine")

        return final

    # System prompt template for combine mode
    COMBINE_SYSTEM_PROMPT = """This image is a composite/collage of multiple reference images arranged in a grid or layout.
Your task is to use these reference images as inspiration and context to generate a NEW cohesive single image.

Instructions:
- Analyze all the reference images in the composite
- Extract the key visual elements, styles, subjects, and themes from each reference
- Create a new unified image that incorporates or blends these elements based on the user's prompt
- The output should be a single coherent image, NOT a collage or grid

User's prompt: {user_prompt}

Generate a new image that fulfills the user's request while drawing inspiration from all the reference images shown."""

    def combine_and_edit(
        self,
        images: List[Union[str, Path, Image.Image]],
        edit_prompt: str,
        layout: str = "grid",
        gap: int = 0,
        background_color: str = "white",
        steps: int = 28,
        seed: Optional[int] = None,
        output_dir: str = "outputs/api",
        save: bool = True,
        use_system_prompt: bool = True,
    ) -> List[Image.Image]:
        """
        Combine multiple images and then use AI to generate a new image based on them.

        Since Together AI doesn't support multiple image inputs, this method:
        1. Combines all input images into a single composite image
        2. Uses a system prompt to instruct the AI that this is a reference composite
        3. Generates a new cohesive image based on the references + user prompt

        Args:
            images: List of images to use as references (2-9 images)
            edit_prompt: User's prompt describing what to generate
            layout: Layout style for combining references:
                - "grid": Auto grid (2x2, 3x3, etc.)
                - "horizontal": Side by side
                - "vertical": Stacked vertically
                - "2x2", "2x3", "3x2", "3x3": Specific grid
            gap: Gap between images in pixels (default: 0 for seamless)
            background_color: Background color ("white", "black", "transparent")
            steps: Number of inference steps for generation
            seed: Random seed for reproducibility
            output_dir: Directory to save output
            save: Whether to save images
            use_system_prompt: Whether to use the system prompt template (default: True)

        Returns:
            List containing the generated image

        Example:
            # Combine style reference + subject reference to generate new image
            images = ["style_ref.jpg", "subject_ref.jpg"]
            result = client.combine_and_edit(
                images=images,
                edit_prompt="Create a portrait in this artistic style"
            )
        """
        # First combine all reference images
        combined = self.combine_images(
            images=images,
            layout=layout,
            gap=gap,
            background_color=background_color,
            output_dir=output_dir,
            save=False,  # Don't save intermediate
        )

        # Build the final prompt
        if use_system_prompt:
            final_prompt = self.COMBINE_SYSTEM_PROMPT.format(user_prompt=edit_prompt)
        else:
            final_prompt = edit_prompt

        print(f"[Combine+Generate] Reference images: {len(images)}")
        print(f"[Combine+Generate] User prompt: {edit_prompt[:60]}...")

        # Use edit_image to generate based on the combined reference
        result = self.edit_image(
            image=combined,
            prompt=final_prompt,
            steps=steps,
            seed=seed,
            output_dir=output_dir,
            save=save,
        )

        return result


# =============================================================================
# DASHSCOPE CLIENT (Alternative - Alibaba Cloud)
# =============================================================================


class DashScopeClient:
    """
    Alternative API client using Alibaba DashScope.

    Useful if Together AI is not available in your region.

    Get API key at: https://dashscope.console.aliyun.com/
    """

    T2I_URL = (
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis"
    )
    EDIT_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/image2image/image-synthesis"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY")

        if not self.api_key:
            raise ValueError(
                "API key required. Set DASHSCOPE_API_KEY environment variable.\n"
                "Get your key at: https://dashscope.console.aliyun.com/"
            )

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        }

    def text_to_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        size: str = "1024*1024",
        n: int = 1,
        output_dir: str = "outputs/api",
        save: bool = True,
    ) -> List[Image.Image]:
        """Generate images from text prompt."""
        print(f"[DashScope] Generating: {prompt[:50]}...")

        payload = {
            "model": "wanx-v1",
            "input": {"prompt": prompt, "negative_prompt": negative_prompt},
            "parameters": {"size": size, "n": n},
        }

        response = requests.post(self.T2I_URL, headers=self.headers, json=payload)
        response.raise_for_status()

        result = response.json()

        if "output" not in result:
            raise Exception(f"API Error: {result}")

        images = []
        os.makedirs(output_dir, exist_ok=True)

        for item in result["output"]["results"]:
            img_response = requests.get(item["url"])
            img = Image.open(BytesIO(img_response.content))
            images.append(img)

            if save:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filepath = os.path.join(output_dir, f"dashscope_{timestamp}.png")
                img.save(filepath)
                print(f"[DashScope] Saved: {filepath}")

        return images


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================


def create_client(
    provider: str = "together",
) -> Union[TogetherAIClient, DashScopeClient]:
    """
    Create an API client.

    Args:
        provider: "together" (recommended) or "dashscope"

    Returns:
        API client instance
    """
    if provider == "together":
        return TogetherAIClient()
    elif provider == "dashscope":
        return DashScopeClient()
    else:
        raise ValueError(f"Unknown provider: {provider}. Use 'together' or 'dashscope'")


def quick_generate(prompt: str, save: bool = True) -> Image.Image:
    """
    Quick function to generate a single image.

    Args:
        prompt: Image description
        save: Whether to save the image

    Returns:
        Generated PIL Image
    """
    client = TogetherAIClient()
    images = client.text_to_image(prompt, save=save)
    return images[0] if images else None


def quick_edit(image_path: str, prompt: str, save: bool = True) -> Image.Image:
    """
    Quick function to edit an image.

    Args:
        image_path: Path to input image
        prompt: Edit instruction
        save: Whether to save the image

    Returns:
        Edited PIL Image
    """
    client = TogetherAIClient()
    images = client.edit_image(image_path, prompt, save=save)
    return images[0] if images else None


# =============================================================================
# CLI & EXAMPLES
# =============================================================================


def main():
    """Example usage and CLI."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Qwen Image Generator - API Client",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Text to Image
  python api_client.py t2i "A beautiful sunset over mountains"
  
  # Image Editing
  python api_client.py edit input.jpg "Add a rainbow in the sky"
  
  # With options
  python api_client.py t2i "A futuristic city" --aspect-ratio 16:9 --steps 40
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command")

    # Text to Image
    t2i_parser = subparsers.add_parser("t2i", help="Text to Image generation")
    t2i_parser.add_argument("prompt", help="Image description")
    t2i_parser.add_argument(
        "--aspect-ratio",
        "-ar",
        default="1:1",
        choices=["1:1", "16:9", "9:16", "4:3", "3:4"],
    )
    t2i_parser.add_argument("--steps", type=int, default=28)
    t2i_parser.add_argument("--seed", type=int, default=None)
    t2i_parser.add_argument("--output-dir", "-o", default="outputs/api")

    # Image Edit
    edit_parser = subparsers.add_parser("edit", help="Edit an image")
    edit_parser.add_argument("image", help="Path to input image")
    edit_parser.add_argument("prompt", help="Edit instruction")
    edit_parser.add_argument("--steps", type=int, default=28)
    edit_parser.add_argument("--seed", type=int, default=None)
    edit_parser.add_argument("--output-dir", "-o", default="outputs/api")

    # Demo
    demo_parser = subparsers.add_parser("demo", help="Run demo")

    args = parser.parse_args()

    if args.command == "t2i":
        client = TogetherAIClient()
        images = client.text_to_image(
            prompt=args.prompt,
            aspect_ratio=args.aspect_ratio,
            steps=args.steps,
            seed=args.seed,
            output_dir=args.output_dir,
        )
        print(f"\nGenerated {len(images)} image(s)!")

    elif args.command == "edit":
        client = TogetherAIClient()
        images = client.edit_image(
            image=args.image,
            prompt=args.prompt,
            steps=args.steps,
            seed=args.seed,
            output_dir=args.output_dir,
        )
        print(f"\nEdited {len(images)} image(s)!")

    elif args.command == "demo":
        print("=" * 60)
        print("Qwen Image Generator - API Demo")
        print("=" * 60)
        print("\nThis demo requires TOGETHER_API_KEY environment variable.")
        print("Get your FREE key at: https://api.together.ai/signup\n")

        try:
            client = TogetherAIClient()
            print("API Key: OK")
            print("\nGenerating test image...")

            images = client.text_to_image(
                prompt="A serene Japanese garden with cherry blossoms and a koi pond",
                aspect_ratio="16:9",
                steps=28,
            )

            print(f"\nSuccess! Generated {len(images)} image(s)")
            print("Check outputs/api/ folder for results.")

        except ValueError as e:
            print(f"Error: {e}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
