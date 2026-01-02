# Qwen Image Generator Tool

A powerful image generation and editing tool using Qwen-Image models from Alibaba.

## Features

- **Text-to-Image (T2I)**: Generate images from text descriptions using Qwen-Image-2512
- **Image Editing**: Edit existing images with text instructions using Qwen-Image-Edit-2511
- **CLI Interface**: Command-line tool for batch processing
- **Web Interface**: User-friendly Gradio web UI
- **API Mode**: Use cloud APIs (no GPU required!)
- **Multiple Aspect Ratios**: Support for 1:1, 16:9, 9:16, 4:3, 3:4, etc.

## Options by Hardware

| Hardware | Option | Speed | Cost |
|----------|--------|-------|------|
| NVIDIA GPU 24GB+ | Local Model | Fast | Free (after setup) |
| Apple Silicon M1/M2/M3 | Local Model (MPS) | Medium | Free |
| No GPU | Cloud API | Fast | Pay per use |
| No GPU | Cloud GPU Rental | Fast | ~$0.3-1/hour |

## Requirements

### For Local Model (GPU)
- **GPU**: NVIDIA GPU with 24GB+ VRAM (recommended) or Apple Silicon
- **RAM**: 32GB+ system memory
- **Storage**: ~40GB for model weights
- Python 3.10+
- CUDA 11.8+ (for NVIDIA)

### For API Mode (No GPU needed!)
- Python 3.10+
- API key from DashScope or Together AI

## Installation

### 1. Clone and setup

```bash
cd ai-gen-img

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install diffusers from git (required for Qwen support)
pip install git+https://github.com/huggingface/diffusers
```

### 2. Verify installation

```bash
python src/cli.py check
```

## Usage

### CLI - Image Editing

Edit an existing image with a text prompt:

```bash
# Basic usage
python src/cli.py edit -i input.jpg -p "Add a sunset in the background"

# With options
python src/cli.py edit \
    --image photo.jpg \
    --prompt "Change the sky to a starry night" \
    --output-dir outputs \
    --steps 40 \
    --cfg-scale 4.0 \
    --seed 42
```

### CLI - Text to Image

Generate images from text descriptions:

```bash
# Basic usage
python src/cli.py t2i -p "A beautiful mountain landscape at sunset"

# With aspect ratio
python src/cli.py t2i \
    --prompt "A futuristic city with flying cars" \
    --aspect-ratio 16:9 \
    --steps 50 \
    --seed 42
```

### Web Interface

Start the Gradio web UI:

```bash
python src/webui.py
```

Then open http://localhost:7860 in your browser.

### Python API

```python
from src.generator import QwenImageGenerator, GenerationConfig

# Image Editing
generator = QwenImageGenerator(mode="edit")
generator.load_model()

images = generator.edit(
    image="input.jpg",
    prompt="Add a rainbow in the sky",
    config=GenerationConfig(
        num_inference_steps=40,
        true_cfg_scale=4.0,
        seed=42,
    )
)

# Text to Image
generator = QwenImageGenerator(mode="t2i")
generator.load_model()

images = generator.generate(
    prompt="A serene Japanese garden with cherry blossoms",
    aspect_ratio="16:9",
    config=GenerationConfig(
        num_inference_steps=50,
        true_cfg_scale=4.0,
    )
)
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `edit` | Edit an image using text prompt |
| `t2i` | Generate image from text |
| `info` | Show available models and options |
| `check` | Check system compatibility |

## Configuration Options

| Option | Default | Description |
|--------|---------|-------------|
| `--steps` | 40/50 | Number of inference steps |
| `--cfg-scale` | 4.0 | CFG scale for generation |
| `--seed` | random | Random seed for reproducibility |
| `--aspect-ratio` | 1:1 | Output aspect ratio (T2I only) |
| `--num-images` | 1 | Number of images to generate |
| `--output-dir` | outputs | Directory to save images |

## Aspect Ratios

| Ratio | Resolution |
|-------|------------|
| 1:1 | 1328x1328 |
| 16:9 | 1664x928 |
| 9:16 | 928x1664 |
| 4:3 | 1472x1104 |
| 3:4 | 1104x1472 |
| 3:2 | 1584x1056 |
| 2:3 | 1056x1584 |

## Models

| Model | Type | Description |
|-------|------|-------------|
| Qwen-Image-2512 | T2I | Latest text-to-image model with realistic humans and textures |
| Qwen-Image-Edit-2511 | Edit | Image editing with multiple image support |

## Tips

1. **Better prompts**: Be descriptive and specific in your prompts
2. **Negative prompts**: Use to avoid unwanted elements
3. **Steps**: More steps = better quality but slower (40-50 recommended)
4. **CFG Scale**: Higher = more prompt adherence (3-5 recommended)
5. **Seeds**: Use same seed for reproducible results

## License

This tool uses Qwen-Image models which are released under Apache 2.0 license.

## API Mode (No GPU Required!)

If you don't have a powerful GPU, use the API clients:

### Option 1: DashScope (Alibaba Cloud)

```bash
# Get API key at: https://dashscope.console.aliyun.com/
export DASHSCOPE_API_KEY=your_key
```

```python
from src.api_client import QwenImageAPIClient

client = QwenImageAPIClient()

# Text to Image
images = client.text_to_image("A beautiful sunset over mountains")

# Image Editing
images = client.edit_image("input.jpg", "Add a rainbow")
```

### Option 2: Together AI

```bash
# Get API key at: https://together.ai/
export TOGETHER_API_KEY=your_key
```

```python
from src.api_client import TogetherAIClient

client = TogetherAIClient()
images = client.generate("A futuristic city at night")
```

### Cloud GPU Rental Options

| Service | GPU | Price | Link |
|---------|-----|-------|------|
| Google Colab Pro | T4/A100 | ~$10/month | colab.google |
| RunPod | RTX 4090 | ~$0.4/hour | runpod.io |
| Vast.ai | RTX 3090/4090 | ~$0.3/hour | vast.ai |
| Lambda Labs | A100 | ~$1.1/hour | lambdalabs.com |

## Deployment

### Quick Deploy with Script

```bash
# Check prerequisites
./deploy.sh check

# Run locally with Docker
./deploy.sh run

# Build and push to GitHub Container Registry
./deploy.sh push

# Deploy to Coolify (auto builds and pushes)
./deploy.sh deploy
```

### Deploy to Coolify (Step by Step)

#### Prerequisites

1. **Docker** with buildx support
2. **GitHub CLI** (`gh`) - for pushing to ghcr.io
3. **Coolify CLI** - for deployment

```bash
# Install GitHub CLI (macOS)
brew install gh

# Install Coolify CLI
go install github.com/coollabsio/coolify-cli@latest

# Or download from releases
# https://github.com/coollabsio/coolify-cli/releases
```

#### Step 1: Configure Coolify CLI

```bash
# Create context for your Coolify instance
coolify context create \
  --name myserver \
  --fqdn https://your-coolify.example.com \
  --token YOUR_API_TOKEN \
  --default

# Verify connection
coolify server list
```

#### Step 2: Build and Push Docker Image

```bash
# Login to GitHub Container Registry
gh auth login
gh auth refresh -h github.com -s write:packages

# Build and push for linux/amd64
gh auth token | docker login ghcr.io -u YOUR_GITHUB_USERNAME --password-stdin

docker buildx build \
  --platform linux/amd64 \
  --target api-mode \
  -t ghcr.io/YOUR_GITHUB_USERNAME/ai-gen-img:latest \
  --push .

# Make package public (required for Coolify to pull)
# Go to: https://github.com/users/YOUR_USERNAME/packages/container/package/ai-gen-img/settings
# Change visibility to Public
```

#### Step 3: Deploy to Coolify

```bash
# Get server and project UUIDs
coolify server list
coolify project list

# Create application
coolify app create dockerimage \
  --server-uuid YOUR_SERVER_UUID \
  --project-uuid YOUR_PROJECT_UUID \
  --environment-name production \
  --name "ai-gen-img" \
  --docker-registry-image-name "ghcr.io/YOUR_GITHUB_USERNAME/ai-gen-img" \
  --docker-registry-image-tag "latest" \
  --ports-exposes 7860 \
  --instant-deploy

# Get app UUID and URL
coolify app list
```

#### Step 4: Set Environment Variables

```bash
# Set Together AI API key
coolify app env create APP_UUID --key TOGETHER_API_KEY --value "your_api_key"

# Restart to apply
coolify app restart APP_UUID
```

### Docker Compose (Local)

```bash
# Run with docker-compose
docker-compose up api

# Or run directly
docker run -p 7860:7860 \
  -e TOGETHER_API_KEY=your_key \
  ghcr.io/lugondev/ai-gen-img:latest
```

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `TOGETHER_API_KEY` | No* | Together AI API key for image generation |
| `DASHSCOPE_API_KEY` | No* | Alternative: Alibaba DashScope API key |
| `GRADIO_SERVER_NAME` | No | Server bind address (default: 0.0.0.0) |

*Users can also enter API key directly in the WebUI Settings tab.

### Updating Deployment

```bash
# Rebuild and push new image
./deploy.sh push

# Restart app on Coolify
coolify app restart APP_UUID

# Or use deploy script
./deploy.sh deploy
```

## Credits

- [Qwen-Image](https://github.com/QwenLM/Qwen-Image) by Alibaba QwenLM team
- [Hugging Face Diffusers](https://github.com/huggingface/diffusers)
