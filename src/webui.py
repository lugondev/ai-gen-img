#!/usr/bin/env python3
"""
Qwen Image Generator - Gradio Web Interface (API Mode)

Run:
    python webui.py

This will start a local web server with a user-friendly interface
for image generation using Together AI API (no GPU required!).
"""

import os
import sys
from pathlib import Path

import gradio as gr

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from api_client import TogetherAIClient, get_remaining_credits

# Aspect ratios
ASPECT_RATIOS = {
    "1:1 (1024x1024)": (1024, 1024),
    "16:9 (1280x720)": (1280, 720),
    "9:16 (720x1280)": (720, 1280),
    "4:3 (1024x768)": (1024, 768),
    "3:4 (768x1024)": (768, 1024),
    "21:9 (1280x548)": (1280, 548),
    "9:21 (548x1280)": (548, 1280),
}

# Available edit models
EDIT_MODELS = {
    "FLUX.1 Kontext Dev (~$0.025)": "black-forest-labs/FLUX.1-kontext-dev",
    "FLUX.1 Kontext Pro (~$0.04)": "black-forest-labs/FLUX.1-kontext-pro",
    "FLUX.1 Kontext Max (~$0.08)": "black-forest-labs/FLUX.1-kontext-max",
}

# Global client cache
_client = None
_client_api_key = None


def get_client(api_key: str = None):
    """Get or create API client. Uses custom API key if provided."""
    global _client, _client_api_key

    # If custom API key provided and different from cached, create new client
    if api_key and api_key.strip():
        api_key = api_key.strip()
        if _client is None or _client_api_key != api_key:
            _client = TogetherAIClient(api_key=api_key)
            _client_api_key = api_key
        return _client

    # Use default client (from .env)
    if _client is None or _client_api_key is not None:
        _client = TogetherAIClient()
        _client_api_key = None

    return _client


def get_credits_info():
    """Get formatted credits info."""
    remaining = get_remaining_credits()
    return f"Remaining Credits: ${remaining:.4f} (~{int(remaining / 0.006)} images)"


def validate_api_key(api_key: str):
    """Validate API key by making a simple request."""
    if not api_key or not api_key.strip():
        return "No custom API key set. Using default from .env file."

    api_key = api_key.strip()

    # Basic format check
    if not api_key.startswith(("tgp_", "sk-")):
        return "Invalid API key format. Together AI keys start with 'tgp_'"

    try:
        # Try to create client with the key
        client = TogetherAIClient(api_key=api_key)

        # Update global client
        global _client, _client_api_key
        _client = client
        _client_api_key = api_key

        return f"API key set successfully! Key: {api_key[:15]}...{api_key[-5:]}"
    except Exception as e:
        return f"Error: {str(e)}"


def clear_custom_api_key():
    """Clear custom API key and use default from .env."""
    global _client, _client_api_key
    _client = None
    _client_api_key = None

    try:
        _client = TogetherAIClient()
        return "", "Cleared custom API key. Using default from .env file."
    except Exception as e:
        return "", f"Cleared custom key, but default key error: {str(e)}"


def generate_image(
    prompt: str,
    aspect_ratio: str,
    num_steps: int,
    seed: int,
    negative_prompt: str,
    custom_api_key: str,
):
    """Generate image from text prompt using API."""
    if not prompt.strip():
        return None, "Please enter a prompt", get_credits_info()

    try:
        client = get_client(custom_api_key)

        # Extract aspect ratio key
        ar_key = aspect_ratio.split(" ")[0] if " " in aspect_ratio else aspect_ratio

        images = client.text_to_image(
            prompt=prompt,
            negative_prompt=negative_prompt if negative_prompt.strip() else "",
            aspect_ratio=ar_key,
            steps=num_steps,
            seed=seed if seed > 0 else None,
            output_dir="outputs/webui",
        )

        status = f"Generated successfully! Seed: {seed if seed > 0 else 'random'}"
        return images[0], status, get_credits_info()

    except Exception as e:
        return None, f"Error: {str(e)}", get_credits_info()


def combine_images_only(
    img1,
    img2,
    img3,
    img4,
    layout: str,
    gap: int,
    background: str,
    custom_api_key: str,
):
    """Combine images without AI editing (free, no API call)."""
    images = [img for img in [img1, img2, img3, img4] if img is not None]

    if len(images) < 2:
        return None, "Please upload at least 2 images", get_credits_info()

    try:
        client = get_client(custom_api_key)

        combined = client.combine_images(
            images=images,
            layout=layout,
            gap=int(gap),
            background_color=background,
            output_dir="outputs/webui",
            save=True,
        )

        return (
            combined,
            f"Combined {len(images)} images (no API cost)",
            get_credits_info(),
        )

    except Exception as e:
        return None, f"Error: {str(e)}", get_credits_info()


def combine_and_blend(
    img1,
    img2,
    img3,
    img4,
    layout: str,
    gap: int,
    background: str,
    edit_prompt: str,
    steps: int,
    custom_api_key: str,
):
    """Combine images and apply AI blending."""
    images = [img for img in [img1, img2, img3, img4] if img is not None]

    if len(images) < 2:
        return None, "Please upload at least 2 images", get_credits_info()

    if not edit_prompt.strip():
        edit_prompt = "Blend the images seamlessly, harmonize colors and lighting"

    try:
        client = get_client(custom_api_key)

        edited = client.combine_and_edit(
            images=images,
            edit_prompt=edit_prompt,
            layout=layout,
            gap=int(gap),
            background_color=background,
            steps=int(steps),
            output_dir="outputs/webui",
            save=True,
        )

        return (
            edited[0],
            f"Combined {len(images)} images + AI blend (~$0.025)",
            get_credits_info(),
        )

    except Exception as e:
        return None, f"Error: {str(e)}", get_credits_info()


def edit_image(
    input_image,
    prompt: str,
    model_name: str,
    aspect_ratio: str,
    num_steps: int,
    seed: int,
    custom_api_key: str,
):
    """Edit an image based on prompt using API."""
    if input_image is None:
        return None, "Please upload an image", get_credits_info()

    if not prompt.strip():
        return None, "Please enter an edit prompt", get_credits_info()

    try:
        client = get_client(custom_api_key)
        model = EDIT_MODELS.get(model_name, "black-forest-labs/FLUX.1-kontext-dev")

        # Get output size from aspect ratio
        ar_key = aspect_ratio.split(" ")[0] if " " in aspect_ratio else aspect_ratio
        width, height = ASPECT_RATIOS.get(aspect_ratio, (1024, 1024))

        images = client.edit_image(
            image=input_image,
            prompt=prompt,
            model=model,
            steps=num_steps,
            seed=seed if seed > 0 else None,
            output_dir="outputs/webui",
            width=width,
            height=height,
        )

        status = (
            f"Edited successfully with {model.split('/')[-1]}! Size: {width}x{height}"
        )
        return images[0], status, get_credits_info()

    except Exception as e:
        return None, f"Error: {str(e)}", get_credits_info()


# Clear prompt helper functions
def clear_t2i_prompts():
    return "", ""


def clear_edit_prompt():
    return ""


def clear_combine_prompt():
    return ""


def create_ui():
    """Create the Gradio interface."""

    # CSS styles with loading state
    custom_css = """
    .credits-box { 
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 10px 15px;
        border-radius: 8px;
        font-weight: bold;
        text-align: center;
    }
    .settings-note {
        font-size: 0.85em;
        color: #666;
    }
    .clear-btn {
        min-width: 80px !important;
    }
    /* Loading state - disable button */
    .generating button {
        opacity: 0.6;
        pointer-events: none;
    }
    """

    # JavaScript for localStorage cache
    local_storage_js = """
    async function() {
        // Save prompts to localStorage on change
        const saveToStorage = (key, value) => {
            localStorage.setItem('qwen_img_' + key, value);
        };
        
        // Load prompts from localStorage on page load
        const loadFromStorage = (key) => {
            return localStorage.getItem('qwen_img_' + key) || '';
        };
        
        // Wait for Gradio to load
        await new Promise(r => setTimeout(r, 1000));
        
        // Find textareas and load cached values
        const textareas = document.querySelectorAll('textarea');
        const cacheKeys = ['t2i_prompt', 't2i_negative', 'edit_prompt', 'combine_prompt'];
        
        textareas.forEach((ta, i) => {
            const key = cacheKeys[i] || 't2i_prompt_' + i;
            const cached = loadFromStorage(key);
            if (cached && !ta.value) {
                ta.value = cached;
                ta.dispatchEvent(new Event('input', { bubbles: true }));
            }
            
            // Save on change
            ta.addEventListener('input', () => {
                saveToStorage(key, ta.value);
            });
        });
        
        console.log('Prompt cache initialized');
    }
    """

    with gr.Blocks(title="Qwen Image Generator") as app:
        gr.Markdown(
            """
            # Qwen Image Generator (API Mode)
            
            Generate and edit images using Together AI API. No GPU required!
            """
        )

        # Credits display
        credits_display = gr.Textbox(
            value=get_credits_info(),
            label="Credits Status",
            interactive=False,
            elem_classes=["credits-box"],
        )

        with gr.Tabs():
            # ========== Text to Image Tab ==========
            with gr.TabItem("Text to Image"):
                with gr.Row():
                    with gr.Column(scale=1):
                        t2i_prompt = gr.Textbox(
                            label="Prompt",
                            placeholder="Describe the image you want to generate...",
                            lines=4,
                            elem_id="t2i_prompt",
                        )

                        with gr.Row():
                            t2i_clear_btn = gr.Button(
                                "Clear", size="sm", elem_classes=["clear-btn"]
                            )

                        t2i_negative = gr.Textbox(
                            label="Negative Prompt (optional)",
                            placeholder="What to avoid in the image...",
                            lines=2,
                            elem_id="t2i_negative",
                        )

                        t2i_aspect = gr.Dropdown(
                            label="Aspect Ratio / Size",
                            choices=list(ASPECT_RATIOS.keys()),
                            value="1:1 (1024x1024)",
                        )

                        t2i_steps = gr.Slider(
                            label="Steps",
                            minimum=10,
                            maximum=50,
                            value=28,
                            step=1,
                        )

                        t2i_seed = gr.Number(
                            label="Seed (0 for random)",
                            value=0,
                            precision=0,
                        )

                        t2i_generate_btn = gr.Button(
                            "Generate Image (~$0.006)",
                            variant="primary",
                            size="lg",
                            elem_id="t2i_generate_btn",
                        )

                    with gr.Column(scale=1):
                        t2i_output = gr.Image(label="Generated Image", type="pil")
                        t2i_status = gr.Textbox(label="Status", interactive=False)

                gr.Examples(
                    examples=[
                        [
                            "A serene Japanese garden with cherry blossoms and a koi pond, anime style",
                            "1:1 (1024x1024)",
                            28,
                        ],
                        [
                            "A futuristic cyberpunk city at night with neon lights and flying cars",
                            "16:9 (1280x720)",
                            28,
                        ],
                        [
                            "A cozy coffee shop interior with warm lighting and rain outside",
                            "4:3 (1024x768)",
                            28,
                        ],
                        [
                            "Portrait of a young woman with flowers in her hair, oil painting",
                            "3:4 (768x1024)",
                            28,
                        ],
                    ],
                    inputs=[t2i_prompt, t2i_aspect, t2i_steps],
                    label="Example Prompts",
                )

            # ========== Image Editing Tab ==========
            with gr.TabItem("Image Editing"):
                gr.Markdown(
                    "## Image Editing with FLUX Kontext\nUpload an image and describe how you want to edit it."
                )

                with gr.Row():
                    with gr.Column(scale=1):
                        edit_input = gr.Image(label="Input Image", type="pil")

                        edit_prompt = gr.Textbox(
                            label="Edit Prompt",
                            placeholder="Describe how you want to edit the image...",
                            lines=4,
                            elem_id="edit_prompt",
                        )

                        with gr.Row():
                            edit_clear_btn = gr.Button(
                                "Clear", size="sm", elem_classes=["clear-btn"]
                            )

                        edit_model = gr.Dropdown(
                            label="Model",
                            choices=list(EDIT_MODELS.keys()),
                            value="FLUX.1 Kontext Dev (~$0.025)",
                        )

                        edit_aspect = gr.Dropdown(
                            label="Output Size",
                            choices=list(ASPECT_RATIOS.keys()),
                            value="1:1 (1024x1024)",
                        )

                        edit_steps = gr.Slider(
                            label="Steps",
                            minimum=10,
                            maximum=50,
                            value=28,
                            step=1,
                        )

                        edit_seed = gr.Number(
                            label="Seed (0 for random)",
                            value=0,
                            precision=0,
                        )

                        edit_btn = gr.Button(
                            "Edit Image",
                            variant="primary",
                            size="lg",
                            elem_id="edit_btn",
                        )

                    with gr.Column(scale=1):
                        edit_output = gr.Image(label="Edited Image", type="pil")
                        edit_status = gr.Textbox(label="Status", interactive=False)

                gr.Examples(
                    examples=[
                        ["Change the background to a sunset beach"],
                        ["Make it look like a watercolor painting"],
                        ["Add snow falling in the scene"],
                        ["Change the time of day to night"],
                    ],
                    inputs=[edit_prompt],
                    label="Example Edit Prompts",
                )

            # ========== Image Combine Tab ==========
            with gr.TabItem("Combine Images"):
                gr.Markdown(
                    "## Combine Multiple Images\nUpload 2-4 images to combine them into one."
                )

                with gr.Row():
                    with gr.Column(scale=1):
                        with gr.Row():
                            combine_img1 = gr.Image(
                                label="Image 1", type="pil", height=150
                            )
                            combine_img2 = gr.Image(
                                label="Image 2", type="pil", height=150
                            )
                        with gr.Row():
                            combine_img3 = gr.Image(
                                label="Image 3 (optional)", type="pil", height=150
                            )
                            combine_img4 = gr.Image(
                                label="Image 4 (optional)", type="pil", height=150
                            )

                        combine_layout = gr.Dropdown(
                            label="Layout",
                            choices=[
                                "grid",
                                "horizontal",
                                "vertical",
                                "2x2",
                                "2x1",
                                "1x2",
                            ],
                            value="grid",
                        )

                        combine_gap = gr.Slider(
                            label="Gap (pixels)",
                            minimum=0,
                            maximum=50,
                            value=10,
                            step=5,
                        )

                        combine_bg = gr.Dropdown(
                            label="Background Color",
                            choices=["white", "black", "transparent"],
                            value="white",
                        )

                        with gr.Accordion("AI Blend (optional)", open=False):
                            combine_edit_prompt = gr.Textbox(
                                label="Edit Prompt",
                                placeholder="Enter prompt to AI blend (or leave empty)...",
                                lines=2,
                                elem_id="combine_prompt",
                            )
                            with gr.Row():
                                combine_clear_btn = gr.Button(
                                    "Clear", size="sm", elem_classes=["clear-btn"]
                                )
                            combine_steps = gr.Slider(
                                label="Steps",
                                minimum=10,
                                maximum=50,
                                value=28,
                                step=1,
                            )

                        with gr.Row():
                            combine_btn = gr.Button(
                                "Combine Only (Free)",
                                variant="secondary",
                                elem_id="combine_btn",
                            )
                            combine_edit_btn = gr.Button(
                                "Combine + AI Blend (~$0.025)",
                                variant="primary",
                                elem_id="combine_edit_btn",
                            )

                    with gr.Column(scale=1):
                        combine_output = gr.Image(label="Combined Image", type="pil")
                        combine_status = gr.Textbox(label="Status", interactive=False)

            # ========== Settings Tab ==========
            with gr.TabItem("Settings"):
                gr.Markdown("## API Settings\nConfigure your Together AI API key.")

                with gr.Row():
                    with gr.Column(scale=2):
                        settings_api_key = gr.Textbox(
                            label="Custom API Key",
                            placeholder="Enter your Together AI API key (tgp_...)",
                            type="password",
                        )
                        gr.Markdown(
                            '<p class="settings-note">Get FREE API key: <a href="https://api.together.ai/signup" target="_blank">api.together.ai/signup</a></p>',
                            elem_classes=["settings-note"],
                        )

                    with gr.Column(scale=1):
                        settings_save_btn = gr.Button("Set API Key", variant="primary")
                        settings_clear_btn = gr.Button(
                            "Clear & Use Default", variant="secondary"
                        )

                settings_status = gr.Textbox(
                    label="Status",
                    value="Using default API key from .env file",
                    interactive=False,
                )

                gr.Markdown(
                    """
                    ---
                    ### Pricing Reference
                    | Model | Price |
                    |-------|-------|
                    | Qwen-Image (Text-to-Image) | ~$0.006/image |
                    | FLUX.1 Kontext Dev (Edit) | ~$0.025/image |
                    | FLUX.1 Kontext Pro (Edit) | ~$0.04/image |
                    | FLUX.1 Kontext Max (Edit) | ~$0.08/image |
                    | Combine Only | FREE |
                    """
                )

                settings_save_btn.click(
                    fn=validate_api_key,
                    inputs=[settings_api_key],
                    outputs=[settings_status],
                )
                settings_clear_btn.click(
                    fn=clear_custom_api_key,
                    inputs=[],
                    outputs=[settings_api_key, settings_status],
                )

        # ========== Event Handlers ==========

        # ========== Event Handlers with Loading State ==========

        # Helper functions for button states
        def disable_btn():
            return gr.update(interactive=False, value="Processing...")

        def enable_t2i_btn():
            return gr.update(interactive=True, value="Generate Image (~$0.006)")

        def enable_edit_btn():
            return gr.update(interactive=True, value="Edit Image")

        def enable_combine_btn():
            return gr.update(interactive=True, value="Combine Only (Free)")

        def enable_combine_edit_btn():
            return gr.update(interactive=True, value="Combine + AI Blend (~$0.025)")

        # Clear buttons
        t2i_clear_btn.click(fn=clear_t2i_prompts, outputs=[t2i_prompt, t2i_negative])
        edit_clear_btn.click(fn=clear_edit_prompt, outputs=[edit_prompt])
        combine_clear_btn.click(fn=clear_combine_prompt, outputs=[combine_edit_prompt])

        # Text to Image - with loading state
        t2i_generate_btn.click(
            fn=disable_btn,
            outputs=[t2i_generate_btn],
        ).then(
            fn=generate_image,
            inputs=[
                t2i_prompt,
                t2i_aspect,
                t2i_steps,
                t2i_seed,
                t2i_negative,
                settings_api_key,
            ],
            outputs=[t2i_output, t2i_status, credits_display],
        ).then(
            fn=enable_t2i_btn,
            outputs=[t2i_generate_btn],
        )

        # Edit Image - with loading state
        edit_btn.click(
            fn=disable_btn,
            outputs=[edit_btn],
        ).then(
            fn=edit_image,
            inputs=[
                edit_input,
                edit_prompt,
                edit_model,
                edit_aspect,
                edit_steps,
                edit_seed,
                settings_api_key,
            ],
            outputs=[edit_output, edit_status, credits_display],
        ).then(
            fn=enable_edit_btn,
            outputs=[edit_btn],
        )

        # Combine Only - with loading state
        combine_btn.click(
            fn=disable_btn,
            outputs=[combine_btn],
        ).then(
            fn=combine_images_only,
            inputs=[
                combine_img1,
                combine_img2,
                combine_img3,
                combine_img4,
                combine_layout,
                combine_gap,
                combine_bg,
                settings_api_key,
            ],
            outputs=[combine_output, combine_status, credits_display],
        ).then(
            fn=enable_combine_btn,
            outputs=[combine_btn],
        )

        # Combine + AI Blend - with loading state
        combine_edit_btn.click(
            fn=disable_btn,
            outputs=[combine_edit_btn],
        ).then(
            fn=combine_and_blend,
            inputs=[
                combine_img1,
                combine_img2,
                combine_img3,
                combine_img4,
                combine_layout,
                combine_gap,
                combine_bg,
                combine_edit_prompt,
                combine_steps,
                settings_api_key,
            ],
            outputs=[combine_output, combine_status, credits_display],
        ).then(
            fn=enable_combine_edit_btn,
            outputs=[combine_edit_btn],
        )

        edit_btn.click(
            fn=edit_image,
            inputs=[
                edit_input,
                edit_prompt,
                edit_model,
                edit_aspect,
                edit_steps,
                edit_seed,
                settings_api_key,
            ],
            outputs=[edit_output, edit_status, credits_display],
        )

        combine_btn.click(
            fn=combine_images_only,
            inputs=[
                combine_img1,
                combine_img2,
                combine_img3,
                combine_img4,
                combine_layout,
                combine_gap,
                combine_bg,
                settings_api_key,
            ],
            outputs=[combine_output, combine_status, credits_display],
        )

        combine_edit_btn.click(
            fn=combine_and_blend,
            inputs=[
                combine_img1,
                combine_img2,
                combine_img3,
                combine_img4,
                combine_layout,
                combine_gap,
                combine_bg,
                combine_edit_prompt,
                combine_steps,
                settings_api_key,
            ],
            outputs=[combine_output, combine_status, credits_display],
        )

        # Footer
        gr.Markdown(
            """
            ---
            **Pricing:** Text-to-Image ~$0.006 | Image Edit ~$0.025-0.08 | Combine FREE
            
            [Check balance](https://api.together.ai/settings/billing)
            """
        )

    return app, custom_css, local_storage_js


def main():
    """Launch the web interface."""
    app, custom_css, local_storage_js = create_ui()

    os.makedirs("outputs/webui", exist_ok=True)

    print("=" * 50)
    print("  Qwen Image Generator - Web UI (API Mode)")
    print("=" * 50)
    print(f"\n{get_credits_info()}")
    print("\nStarting server at http://localhost:7860")
    print("=" * 50)

    # Enable queue for proper loading states
    app.queue()

    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True,
        theme=gr.themes.Soft(),
        css=custom_css,
        js=local_storage_js,
    )


if __name__ == "__main__":
    main()
