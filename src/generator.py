"""
Qwen Image Generator - Core Service Module

This module provides the core functionality for image generation and editing
using Qwen-Image models from Alibaba.

Supported models:
- Qwen-Image-2512: Text to Image generation
- Qwen-Image-Edit-2511: Image editing with input image + prompt
"""

import os
from pathlib import Path
from typing import Optional, Union, List, Literal
from dataclasses import dataclass
from datetime import datetime

import torch
from PIL import Image


@dataclass
class GenerationConfig:
    """Configuration for image generation."""

    # Image dimensions
    width: int = 1328
    height: int = 1328

    # Generation parameters
    num_inference_steps: int = 50
    guidance_scale: float = 1.0
    true_cfg_scale: float = 4.0

    # Reproducibility
    seed: Optional[int] = None

    # Output
    num_images: int = 1
    output_dir: str = "outputs"

    # Negative prompt
    negative_prompt: str = " "


# Predefined aspect ratios
ASPECT_RATIOS = {
    "1:1": (1328, 1328),
    "16:9": (1664, 928),
    "9:16": (928, 1664),
    "4:3": (1472, 1104),
    "3:4": (1104, 1472),
    "3:2": (1584, 1056),
    "2:3": (1056, 1584),
}


class QwenImageGenerator:
    """
    Qwen Image Generator for both Text-to-Image and Image Editing.

    Usage:
        # Text to Image
        generator = QwenImageGenerator(mode="t2i")
        images = generator.generate(prompt="A beautiful sunset")

        # Image Editing
        generator = QwenImageGenerator(mode="edit")
        images = generator.edit(image="input.jpg", prompt="Add a rainbow")
    """

    def __init__(
        self,
        mode: Literal["t2i", "edit"] = "edit",
        model_id: Optional[str] = None,
        device: Optional[str] = None,
        torch_dtype: Optional[torch.dtype] = None,
    ):
        """
        Initialize the Qwen Image Generator.

        Args:
            mode: "t2i" for text-to-image, "edit" for image editing
            model_id: Custom model ID (uses default if not provided)
            device: Device to run on ("cuda", "cpu", "mps")
            torch_dtype: Torch data type for model
        """
        self.mode = mode
        self.pipeline = None
        self._loaded = False

        # Set default model based on mode
        if model_id is None:
            self.model_id = (
                "Qwen/Qwen-Image-2512" if mode == "t2i" else "Qwen/Qwen-Image-Edit-2511"
            )
        else:
            self.model_id = model_id

        # Detect device
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
            elif torch.backends.mps.is_available():
                self.device = "mps"
            else:
                self.device = "cpu"
        else:
            self.device = device

        # Set dtype
        if torch_dtype is None:
            self.torch_dtype = (
                torch.bfloat16 if self.device in ["cuda", "mps"] else torch.float32
            )
        else:
            self.torch_dtype = torch_dtype

        print(f"[QwenImageGenerator] Mode: {mode}")
        print(f"[QwenImageGenerator] Model: {self.model_id}")
        print(f"[QwenImageGenerator] Device: {self.device}")
        print(f"[QwenImageGenerator] Dtype: {self.torch_dtype}")

    def load_model(self) -> None:
        """Load the model pipeline."""
        if self._loaded:
            print("[QwenImageGenerator] Model already loaded")
            return

        print(f"[QwenImageGenerator] Loading model: {self.model_id}")

        if self.mode == "t2i":
            from diffusers import QwenImagePipeline

            self.pipeline = QwenImagePipeline.from_pretrained(
                self.model_id,
                torch_dtype=self.torch_dtype,
            ).to(self.device)
        else:
            from diffusers import QwenImageEditPlusPipeline

            self.pipeline = QwenImageEditPlusPipeline.from_pretrained(
                self.model_id,
                torch_dtype=self.torch_dtype,
            ).to(self.device)

        self._loaded = True
        print("[QwenImageGenerator] Model loaded successfully!")

    def _get_generator(self, seed: Optional[int]) -> Optional[torch.Generator]:
        """Get a torch generator for reproducibility."""
        if seed is not None:
            return torch.Generator(device=self.device).manual_seed(seed)
        return None

    def _load_image(self, image: Union[str, Path, Image.Image]) -> Image.Image:
        """Load an image from path or return if already PIL Image."""
        if isinstance(image, Image.Image):
            return image
        return Image.open(image).convert("RGB")

    def _save_images(
        self, images: List[Image.Image], output_dir: str, prefix: str = "output"
    ) -> List[str]:
        """Save generated images to output directory."""
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_paths = []

        for idx, img in enumerate(images):
            filename = f"{prefix}_{timestamp}_{idx}.png"
            filepath = os.path.join(output_dir, filename)
            img.save(filepath)
            saved_paths.append(filepath)
            print(f"[QwenImageGenerator] Saved: {filepath}")

        return saved_paths

    def generate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        aspect_ratio: Optional[str] = None,
        save: bool = True,
    ) -> List[Image.Image]:
        """
        Generate images from text prompt (Text-to-Image mode).

        Args:
            prompt: Text description of the image to generate
            config: Generation configuration
            aspect_ratio: Aspect ratio key (e.g., "16:9", "1:1")
            save: Whether to save images to disk

        Returns:
            List of generated PIL Images
        """
        if self.mode != "t2i":
            raise ValueError("generate() is only available in 't2i' mode")

        if not self._loaded:
            self.load_model()

        config = config or GenerationConfig()

        # Apply aspect ratio if specified
        if aspect_ratio and aspect_ratio in ASPECT_RATIOS:
            config.width, config.height = ASPECT_RATIOS[aspect_ratio]

        # Enhance prompt for better quality
        enhanced_prompt = prompt
        if not any(x in prompt.lower() for x in ["4k", "hd", "quality"]):
            enhanced_prompt = f"{prompt}, Ultra HD, 4K, cinematic composition."

        print(f"[QwenImageGenerator] Generating with prompt: {prompt[:100]}...")

        with torch.inference_mode():
            output = self.pipeline(
                prompt=enhanced_prompt,
                negative_prompt=config.negative_prompt,
                width=config.width,
                height=config.height,
                num_inference_steps=config.num_inference_steps,
                true_cfg_scale=config.true_cfg_scale,
                num_images_per_prompt=config.num_images,
                generator=self._get_generator(config.seed),
            )

        images = output.images

        if save:
            self._save_images(images, config.output_dir, prefix="t2i")

        return images

    def edit(
        self,
        image: Union[str, Path, Image.Image, List],
        prompt: str,
        config: Optional[GenerationConfig] = None,
        save: bool = True,
    ) -> List[Image.Image]:
        """
        Edit an image based on text prompt (Image Editing mode).

        Args:
            image: Input image(s) - path, PIL Image, or list of images
            prompt: Text description of the edit to apply
            config: Generation configuration
            save: Whether to save images to disk

        Returns:
            List of edited PIL Images
        """
        if self.mode != "edit":
            raise ValueError("edit() is only available in 'edit' mode")

        if not self._loaded:
            self.load_model()

        config = config or GenerationConfig()

        # Load input image(s)
        if isinstance(image, list):
            input_images = [self._load_image(img) for img in image]
        else:
            input_images = [self._load_image(image)]

        print(f"[QwenImageGenerator] Editing with prompt: {prompt[:100]}...")
        print(f"[QwenImageGenerator] Input images: {len(input_images)}")

        with torch.inference_mode():
            output = self.pipeline(
                image=input_images,
                prompt=prompt,
                negative_prompt=config.negative_prompt,
                num_inference_steps=config.num_inference_steps,
                guidance_scale=config.guidance_scale,
                true_cfg_scale=config.true_cfg_scale,
                num_images_per_prompt=config.num_images,
                generator=self._get_generator(config.seed),
            )

        images = output.images

        if save:
            self._save_images(images, config.output_dir, prefix="edit")

        return images


def create_generator(
    mode: Literal["t2i", "edit"] = "edit",
    load_immediately: bool = False,
) -> QwenImageGenerator:
    """
    Factory function to create a QwenImageGenerator.

    Args:
        mode: "t2i" for text-to-image, "edit" for image editing
        load_immediately: Whether to load the model immediately

    Returns:
        Configured QwenImageGenerator instance
    """
    generator = QwenImageGenerator(mode=mode)
    if load_immediately:
        generator.load_model()
    return generator
