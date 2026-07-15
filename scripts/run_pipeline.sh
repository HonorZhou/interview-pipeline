#!/usr/bin/env bash
# run_pipeline.sh — Quick one-command pipeline runner
#
# Usage:
#   ./scripts/run_pipeline.sh interview.mkv 巢匠 "ROS开发工程师" 2026-06-18
#   ./scripts/run_pipeline.sh interview.mkv 巢匠 "ROS开发工程师" 2026-06-18 --model large-v3
#
# Prerequisites:
#   pip install interview-pipeline
#   pip install nvidia-cublas-cu12  # for GPU on Windows

set -euo pipefail

VIDEO="$1"
COMPANY="$2"
ROLE="$3"
DATE="$4"
MODEL="${5:-medium}"

echo "=== Interview Pipeline ==="
echo "  Video:   $VIDEO"
echo "  Company: $COMPANY"
echo "  Role:    $ROLE"
echo "  Date:    $DATE"
echo "  Model:   $MODEL"
echo ""

# Run the full pipeline
interview-pipeline process "$VIDEO" \
  --company "$COMPANY" \
  --role "$ROLE" \
  --date "$DATE" \
  --model "$MODEL" \
  --device auto

echo ""
echo "Done! Check your Obsidian vault."
