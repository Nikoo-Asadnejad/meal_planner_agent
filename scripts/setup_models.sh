#!/bin/bash
# Pull required Ollama models
# Run: bash scripts/setup_models.sh

set -e

echo "=== Pulling chat model: ${LLM_MODEL:-qwen3:8b} ==="
ollama pull "${LLM_MODEL:-qwen3:8b}"

echo "=== Pulling embedding model: ${EMBEDDING_MODEL:-qwen3-embedding} ==="
ollama pull "${EMBEDDING_MODEL:-qwen3-embedding}"

echo "=== Done ==="
