# Source this file before running DocPilot: source /data/wangjiayang/docpilot/env.sh
export DOCPILOT_HOME=/data/wangjiayang/docpilot
export UV_CACHE_DIR=$DOCPILOT_HOME/cache/uv
export UV_DEFAULT_INDEX=https://mirrors.bfsu.edu.cn/pypi/web/simple
export XDG_CACHE_HOME=$DOCPILOT_HOME/cache
export HF_HOME=$DOCPILOT_HOME/cache/huggingface
export TORCH_HOME=$DOCPILOT_HOME/cache/torch
export TIKTOKEN_CACHE_DIR=$DOCPILOT_HOME/cache/tiktoken
export MINERU_TOOLS_CONFIG_JSON=$DOCPILOT_HOME/mineru.json
export TMPDIR=$DOCPILOT_HOME/tmp
export MINERU_DEVICE_MODE=cpu
export CUDA_VISIBLE_DEVICES=""
export MINERU_INTRA_OP_NUM_THREADS=16
export MINERU_INTER_OP_NUM_THREADS=2
export OMP_NUM_THREADS=16
source $DOCPILOT_HOME/venv/bin/activate 2>/dev/null || true
export MINERU_MODEL_SOURCE=local
