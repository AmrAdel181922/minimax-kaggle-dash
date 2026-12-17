#!/usr/bin/env bash
# Stop the running Kaggle notebook (the only way: Kaggle has no stop API). Works for runs pushed with the template that has the kill switch.
# usage: stop_run.sh [topic]   (default topic from ./.minimax_topic). The notebook polls every 15 s, so expect <= 20 s.
T="${1:-$(cat .minimax_topic 2>/dev/null)}"; [ -z "$T" ] && { echo "no topic"; exit 1; }
curl -s -d "STOP" "https://ntfy.sh/${T}-ctl" >/dev/null && echo "STOP sent; watch for STOPPED_BY_USER with scripts/monitor.sh"
