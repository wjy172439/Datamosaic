#!/usr/bin/env bash
# Usage: ./run_bestbuy.sh [--max-samples 1] [--num-workers 2]
set -euo pipefail
source /data/wangjiayang/docpilot/env.sh
cd "/home/wangjiayang/新项目/DataMosaic/module/DocPilot"
python -c "
from app.config import load_config
c = load_config('$DOCPILOT_HOME/configs/docpilot.yaml').llm
missing = [k for k in ('model', 'base_url', 'api_key') if not getattr(c, k)]
if missing:
    raise SystemExit('请先在 $DOCPILOT_HOME/configs/docpilot.yaml 中填写: ' + ', '.join(missing))
"
exec python -W ignore -m app \
  --config "$DOCPILOT_HOME/configs/docpilot.yaml" \
  --question-file /home/wangjiayang/新项目/DataMosaic/examples/analyze/MMLongBench-Doc/BESTBUY_2023_10K/qa.jsonl \
  "$@"
