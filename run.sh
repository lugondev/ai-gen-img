#!/bin/bash

# Qwen Image Generator - Run Script
# Usage: ./run.sh [webui|check|help]

cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

case "${1:-webui}" in
    webui|web|ui)
        echo "Starting WebUI at http://localhost:7860"
        python src/webui.py
        ;;
    check|credits)
        python check_credits.py
        ;;
    test)
        python check_credits.py --test
        ;;
    help|--help|-h)
        echo "Qwen Image Generator"
        echo ""
        echo "Usage: ./run.sh [command]"
        echo ""
        echo "Commands:"
        echo "  webui   - Start web interface (default)"
        echo "  check   - Check remaining credits"
        echo "  test    - Test API connection"
        echo "  help    - Show this help"
        ;;
    *)
        echo "Unknown command: $1"
        echo "Run './run.sh help' for usage"
        exit 1
        ;;
esac
