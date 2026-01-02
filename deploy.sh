#!/bin/bash
# =============================================================================
# AI Gen Image - Deploy Script
# Supports: Docker local, GitHub Container Registry, Coolify
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Config
IMAGE_NAME="ai-gen-img"
REGISTRY="ghcr.io"
DOCKERFILE_TARGET="api-mode"
PORT=7860

# Functions
print_header() {
    echo -e "${BLUE}=============================================${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}=============================================${NC}"
}

print_success() {
    echo -e "${GREEN}[OK]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

# Get GitHub username
get_github_user() {
    if command -v gh &> /dev/null; then
        gh api user --jq '.login' 2>/dev/null || echo ""
    else
        echo ""
    fi
}

# Check prerequisites
check_prerequisites() {
    print_header "Checking Prerequisites"
    
    local missing=0
    
    if command -v docker &> /dev/null; then
        print_success "Docker installed"
    else
        print_error "Docker not found. Please install Docker first."
        missing=1
    fi
    
    if command -v gh &> /dev/null; then
        print_success "GitHub CLI installed"
    else
        print_warning "GitHub CLI (gh) not found. Install for auto-login to ghcr.io"
    fi
    
    if command -v coolify &> /dev/null; then
        print_success "Coolify CLI installed"
    else
        print_warning "Coolify CLI not found. Install for Coolify deployment"
    fi
    
    if [ $missing -eq 1 ]; then
        exit 1
    fi
}

# Build Docker image
build_image() {
    local platform=${1:-"linux/amd64"}
    local tag=${2:-"latest"}
    
    print_header "Building Docker Image"
    print_info "Platform: $platform"
    print_info "Tag: $tag"
    
    docker buildx build \
        --platform "$platform" \
        --target "$DOCKERFILE_TARGET" \
        -t "$IMAGE_NAME:$tag" \
        .
    
    print_success "Image built: $IMAGE_NAME:$tag"
}

# Push to GitHub Container Registry
push_to_ghcr() {
    local tag=${1:-"latest"}
    local github_user=$(get_github_user)
    
    if [ -z "$github_user" ]; then
        print_error "Could not get GitHub username. Please run: gh auth login"
        exit 1
    fi
    
    print_header "Pushing to GitHub Container Registry"
    print_info "Registry: $REGISTRY/$github_user/$IMAGE_NAME:$tag"
    
    # Login to ghcr.io
    print_info "Logging in to ghcr.io..."
    gh auth token | docker login ghcr.io -u "$github_user" --password-stdin
    
    # Build and push
    print_info "Building and pushing..."
    docker buildx build \
        --platform linux/amd64 \
        --target "$DOCKERFILE_TARGET" \
        -t "$REGISTRY/$github_user/$IMAGE_NAME:$tag" \
        --push \
        .
    
    print_success "Pushed to: $REGISTRY/$github_user/$IMAGE_NAME:$tag"
    
    # Make package public
    print_info "Making package public..."
    gh api -X PATCH "/user/packages/container/$IMAGE_NAME" -f visibility=public 2>/dev/null || true
    
    echo ""
    echo -e "${GREEN}Image URL:${NC} $REGISTRY/$github_user/$IMAGE_NAME:$tag"
}

# Deploy to Coolify
deploy_to_coolify() {
    local tag=${1:-"latest"}
    local github_user=$(get_github_user)
    
    if ! command -v coolify &> /dev/null; then
        print_error "Coolify CLI not found. Install: go install github.com/coollabsio/coolify-cli@latest"
        exit 1
    fi
    
    print_header "Deploying to Coolify"
    
    # Get server UUID
    print_info "Getting server info..."
    local server_uuid=$(coolify server list --format json 2>/dev/null | jq -r '.[0].uuid' 2>/dev/null)
    
    if [ -z "$server_uuid" ] || [ "$server_uuid" = "null" ]; then
        print_error "No Coolify server found. Please configure: coolify context create"
        exit 1
    fi
    print_success "Server: $server_uuid"
    
    # Get or create project
    print_info "Getting project info..."
    local project_uuid=$(coolify project list --format json 2>/dev/null | jq -r '.[0].uuid' 2>/dev/null)
    
    if [ -z "$project_uuid" ] || [ "$project_uuid" = "null" ]; then
        print_error "No Coolify project found. Please create one in Coolify dashboard."
        exit 1
    fi
    print_success "Project: $project_uuid"
    
    # Check if app exists
    local existing_app=$(coolify app list --format json 2>/dev/null | jq -r ".[] | select(.name==\"$IMAGE_NAME\") | .uuid" 2>/dev/null)
    
    if [ -n "$existing_app" ] && [ "$existing_app" != "null" ]; then
        print_info "App exists, restarting..."
        coolify app restart "$existing_app"
        
        sleep 5
        local app_info=$(coolify app get "$existing_app" --format json 2>/dev/null)
        local fqdn=$(echo "$app_info" | jq -r '.fqdn' 2>/dev/null)
        
        print_success "App restarted!"
        echo ""
        echo -e "${GREEN}App URL:${NC} $fqdn"
    else
        print_info "Creating new app..."
        
        local image_url="$REGISTRY/$github_user/$IMAGE_NAME:$tag"
        
        coolify app create dockerimage \
            --server-uuid "$server_uuid" \
            --project-uuid "$project_uuid" \
            --environment-name production \
            --name "$IMAGE_NAME" \
            --docker-registry-image-name "$REGISTRY/$github_user/$IMAGE_NAME" \
            --docker-registry-image-tag "$tag" \
            --ports-exposes "$PORT" \
            --instant-deploy
        
        sleep 10
        
        local new_app=$(coolify app list --format json 2>/dev/null | jq -r ".[] | select(.name==\"$IMAGE_NAME\") | .uuid" 2>/dev/null)
        local app_info=$(coolify app get "$new_app" --format json 2>/dev/null)
        local fqdn=$(echo "$app_info" | jq -r '.fqdn' 2>/dev/null)
        
        print_success "App created!"
        echo ""
        echo -e "${GREEN}App URL:${NC} $fqdn"
        echo ""
        print_warning "Don't forget to set TOGETHER_API_KEY:"
        echo "  coolify app env create $new_app --key TOGETHER_API_KEY --value 'your_api_key'"
        echo "  coolify app restart $new_app"
    fi
}

# Run locally
run_local() {
    local tag=${1:-"latest"}
    
    print_header "Running Locally"
    
    # Check if TOGETHER_API_KEY is set
    if [ -z "$TOGETHER_API_KEY" ]; then
        print_warning "TOGETHER_API_KEY not set. Users will need to enter it in the UI."
    fi
    
    # Build if needed
    if ! docker images | grep -q "$IMAGE_NAME.*$tag"; then
        print_info "Building image..."
        build_image "linux/amd64" "$tag"
    fi
    
    print_info "Starting container on port $PORT..."
    
    docker run --rm -it \
        -p "$PORT:$PORT" \
        -e TOGETHER_API_KEY="${TOGETHER_API_KEY:-}" \
        -v "$(pwd)/outputs:/app/outputs" \
        "$IMAGE_NAME:$tag"
}

# Show help
show_help() {
    echo "AI Gen Image - Deploy Script"
    echo ""
    echo "Usage: $0 <command> [options]"
    echo ""
    echo "Commands:"
    echo "  build [tag]       Build Docker image locally"
    echo "  push [tag]        Build and push to GitHub Container Registry"
    echo "  deploy [tag]      Deploy to Coolify (auto push if needed)"
    echo "  run [tag]         Run locally with Docker"
    echo "  check             Check prerequisites"
    echo "  help              Show this help"
    echo ""
    echo "Examples:"
    echo "  $0 build                    # Build with tag 'latest'"
    echo "  $0 build v1.0.0             # Build with tag 'v1.0.0'"
    echo "  $0 push                     # Push to ghcr.io"
    echo "  $0 deploy                   # Deploy to Coolify"
    echo "  $0 run                      # Run locally"
    echo ""
    echo "Environment Variables:"
    echo "  TOGETHER_API_KEY    Together AI API key (optional for local run)"
    echo ""
    echo "Prerequisites:"
    echo "  - Docker with buildx"
    echo "  - GitHub CLI (gh) for pushing to ghcr.io"
    echo "  - Coolify CLI for Coolify deployment"
}

# Main
main() {
    local command=${1:-"help"}
    local tag=${2:-"latest"}
    
    case "$command" in
        build)
            check_prerequisites
            build_image "linux/amd64" "$tag"
            ;;
        push)
            check_prerequisites
            push_to_ghcr "$tag"
            ;;
        deploy)
            check_prerequisites
            push_to_ghcr "$tag"
            deploy_to_coolify "$tag"
            ;;
        run)
            check_prerequisites
            run_local "$tag"
            ;;
        check)
            check_prerequisites
            print_success "All checks passed!"
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            print_error "Unknown command: $command"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

main "$@"
