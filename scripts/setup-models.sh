#!/usr/bin/env bash
# `setup-models.sh` — Model configuration setup script for Grok Bot Agent Factory.
# Prompts for builder and auditor models (must differ), defaulting planner, epic_planner,
# and subagents to builder unless explicitly changed. Writes to models.yml at repo root.
#
# Usage:
#   ./scripts/setup-models.sh                     # Interactive or uses defaults if non-interactive
#   ./scripts/setup-models.sh --defaults          # Writes default models without prompting
#   ./scripts/setup-models.sh --builder <model> --auditor <model> [--planner <m>] [--epic-planner <m>] [--subagents <m>]

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

ALLOWED_FILE="$ROOT_DIR/models.allowed.yml"
MODELS_FILE="$ROOT_DIR/models.yml"

if [ ! -f "$ALLOWED_FILE" ]; then
  echo "Error: Allowed models file not found at $ALLOWED_FILE" >&2
  exit 1
fi

# If --from-orchestrator was passed in args, sync before reading allowed models
for arg in "$@"; do
  if [ "$arg" = "--from-orchestrator" ]; then
    if [ -f "$ROOT_DIR/scripts/sync_orchestrator_models.py" ]; then
      python3 "$ROOT_DIR/scripts/sync_orchestrator_models.py" --sync 2>/dev/null || true
    fi
    break
  fi
done

# Load allowed models into bash array using python3
ALLOWED_MODELS=()
while IFS='' read -r line; do
  [ -n "$line" ] && ALLOWED_MODELS+=("$line")
done < <(python3 -c "
import yaml
with open('$ALLOWED_FILE') as f:
    data = yaml.safe_load(f)
models = data.get('models', []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
for m in models:
    if m:
        print(str(m).strip())
")

if [ "${#ALLOWED_MODELS[@]}" -eq 0 ]; then
  echo "Error: No allowed models defined in $ALLOWED_FILE" >&2
  exit 1
fi

is_allowed() {
  local target="$1"
  for m in "${ALLOWED_MODELS[@]}"; do
    if [ "$m" = "$target" ]; then
      return 0
    fi
  done
  return 1
}

DEFAULT_BUILDER=""
DEFAULT_AUDITOR=""
DEFAULT_PLANNER=""
DEFAULT_EPIC_PLANNER=""
DEFAULT_SUBAGENTS=""
DEFAULT_SCORER=""
DEFAULT_BRIEFER=""

# If models.yml already exists, read existing values for defaults
if [ -f "$MODELS_FILE" ]; then
  DEFAULT_BUILDER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('builder', ''))" 2>/dev/null || echo "")"
  DEFAULT_AUDITOR="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('auditor', ''))" 2>/dev/null || echo "")"
  DEFAULT_PLANNER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('planner', ''))" 2>/dev/null || echo "")"
  DEFAULT_EPIC_PLANNER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('epic_planner', ''))" 2>/dev/null || echo "")"
  DEFAULT_SUBAGENTS="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('subagents', ''))" 2>/dev/null || echo "")"
  DEFAULT_SCORER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('scorer', ''))" 2>/dev/null || echo "")"
  DEFAULT_BRIEFER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('briefer', ''))" 2>/dev/null || echo "")"
fi

# Fallback defaults from allowed models list if models.yml is missing
if [ -z "$DEFAULT_BUILDER" ] && [ "${#ALLOWED_MODELS[@]}" -ge 2 ]; then
  DEFAULT_BUILDER="${ALLOWED_MODELS[2]}"
  DEFAULT_AUDITOR="${ALLOWED_MODELS[${#ALLOWED_MODELS[@]}-1]}"
  DEFAULT_SUBAGENTS="${ALLOWED_MODELS[3]}"
  DEFAULT_SCORER="${ALLOWED_MODELS[0]}"
  DEFAULT_BRIEFER="${ALLOWED_MODELS[3]}"
fi

CHOSEN_BUILDER=""
CHOSEN_AUDITOR=""
CHOSEN_PLANNER=""
CHOSEN_EPIC_PLANNER=""
CHOSEN_SUBAGENTS=""
CHOSEN_SCORER=""
CHOSEN_BRIEFER=""
USE_DEFAULTS=0

# Parse command-line arguments
while [ $# -gt 0 ]; do
  case "$1" in
    --defaults)
      USE_DEFAULTS=1
      shift
      ;;
    --builder)
      CHOSEN_BUILDER="${2:-}"
      shift 2
      ;;
    --auditor)
      CHOSEN_AUDITOR="${2:-}"
      shift 2
      ;;
    --planner)
      CHOSEN_PLANNER="${2:-}"
      shift 2
      ;;
    --epic-planner|--epic_planner)
      CHOSEN_EPIC_PLANNER="${2:-}"
      shift 2
      ;;
    --subagents)
      CHOSEN_SUBAGENTS="${2:-}"
      shift 2
      ;;
    --scorer)
      CHOSEN_SCORER="${2:-}"
      shift 2
      ;;
    --briefer)
      CHOSEN_BRIEFER="${2:-}"
      shift 2
      ;;
    --from-orchestrator)
      if [ -f "$ROOT_DIR/scripts/sync_orchestrator_models.py" ]; then
        python3 "$ROOT_DIR/scripts/sync_orchestrator_models.py" --sync 2>/dev/null || true
      fi
      shift
      ;;
    -h|--help)
      echo "Usage: ./scripts/setup-models.sh [options]"
      echo ""
      echo "Options:"
      echo "  --defaults                   Apply template defaults from models.yml"
      echo "  --from-orchestrator          Sync allowed models from orchestrator capabilities first"
      echo "  --builder <model>            Builder model"
      echo "  --auditor <model>            Auditor model (must differ from builder)"
      echo "  --planner <model>            Planner model (defaults to builder)"
      echo "  --epic-planner <model>       Epic planner model (defaults to builder)"
      echo "  --subagents <model>          Sub-agents model"
      echo "  --scorer <model>             Scorer model"
      echo "  --briefer <model>            Briefer model"
      echo "  -h, --help                   Show this help"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

if [ "$USE_DEFAULTS" -eq 1 ]; then
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    git checkout HEAD -- "$MODELS_FILE" 2>/dev/null || true
  fi
  CHOSEN_BUILDER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('builder', ''))" 2>/dev/null || echo "$DEFAULT_BUILDER")"
  CHOSEN_AUDITOR="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('auditor', ''))" 2>/dev/null || echo "$DEFAULT_AUDITOR")"
  CHOSEN_PLANNER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('planner', ''))" 2>/dev/null || echo "$CHOSEN_BUILDER")"
  CHOSEN_EPIC_PLANNER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('epic_planner', ''))" 2>/dev/null || echo "$CHOSEN_BUILDER")"
  CHOSEN_SUBAGENTS="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('subagents', ''))" 2>/dev/null || echo "$DEFAULT_SUBAGENTS")"
  CHOSEN_SCORER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('scorer', ''))" 2>/dev/null || echo "$DEFAULT_SCORER")"
  CHOSEN_BRIEFER="$(python3 -c "import yaml; print(yaml.safe_load(open('$MODELS_FILE')).get('briefer', ''))" 2>/dev/null || echo "$DEFAULT_BRIEFER")"
fi

# Interactive selection helper: all output to stderr except chosen model string
select_model() {
  local prompt_label="$1"
  local current_default="$2"
  local exclude_model="${3:-}"
  local chosen=""

  while true; do
    echo "" >&2
    echo "Select $prompt_label model:" >&2
    local i=1
    for m in "${ALLOWED_MODELS[@]}"; do
      local note=""
      if [ "$m" = "$current_default" ]; then
        note=" (current/default)"
      fi
      if [ -n "$exclude_model" ] && [ "$m" = "$exclude_model" ]; then
        note=" (disallowed: matches builder)"
      fi
      echo "  [$i] $m$note" >&2
      i=$((i + 1))
    done

    printf "Enter choice [1-%d] or model name (default: %s): " "${#ALLOWED_MODELS[@]}" "$current_default" >&2
    local input=""
    read -r input || input=""
    input="$(echo "$input" | xargs)"

    if [ -z "$input" ]; then
      chosen="$current_default"
    elif [[ "$input" =~ ^[0-9]+$ ]] && [ "$input" -ge 1 ] && [ "$input" -le "${#ALLOWED_MODELS[@]}" ]; then
      local idx=$((input - 1))
      chosen="${ALLOWED_MODELS[$idx]}"
    elif is_allowed "$input"; then
      chosen="$input"
    else
      echo "❌ Invalid choice: '$input'. Please choose from the allowed list." >&2
      continue
    fi

    if [ -n "$exclude_model" ] && [ "$chosen" = "$exclude_model" ]; then
      echo "❌ Auditor cannot be the same as builder ($chosen). Auditor must differ from builder." >&2
      continue
    fi

    echo "$chosen"
    return 0
  done
}

# Interactive prompts when on TTY or stdin is available and builder/auditor not provided via flags
if [ -z "$CHOSEN_BUILDER" ] || [ -z "$CHOSEN_AUDITOR" ]; then
  if [ -t 0 ] || [ -p /dev/stdin ] || [ ! -t 0 ]; then
    # If stdin has input available
    if [ "$USE_DEFAULTS" -eq 0 ] && [ -t 0 ]; then
      echo "============================================================" >&2
      echo "🤖 Grok Bot Agent Factory — Model Setup" >&2
      echo "============================================================" >&2
      [ -z "$CHOSEN_BUILDER" ] && CHOSEN_BUILDER="$(select_model "BUILDER" "$DEFAULT_BUILDER")"
      [ -z "$CHOSEN_AUDITOR" ] && CHOSEN_AUDITOR="$(select_model "AUDITOR" "$DEFAULT_AUDITOR" "$CHOSEN_BUILDER")"

      # Prompt for secondary roles or default to builder
      printf "\nUse '%s' for planner, epic_planner, and subagents? [Y/n]: " "$CHOSEN_BUILDER" >&2
      read -r USE_BUILDER_FOR_ALL || USE_BUILDER_FOR_ALL=""
      if [[ "$USE_BUILDER_FOR_ALL" =~ ^[Nn]$ ]]; then
        [ -z "$CHOSEN_PLANNER" ] && CHOSEN_PLANNER="$(select_model "PLANNER" "$CHOSEN_BUILDER")"
        [ -z "$CHOSEN_EPIC_PLANNER" ] && CHOSEN_EPIC_PLANNER="$(select_model "EPIC_PLANNER" "$CHOSEN_BUILDER")"
        [ -z "$CHOSEN_SUBAGENTS" ] && CHOSEN_SUBAGENTS="$(select_model "SUBAGENTS" "$CHOSEN_BUILDER")"
      fi
    else
      [ -z "$CHOSEN_BUILDER" ] && CHOSEN_BUILDER="$DEFAULT_BUILDER"
      [ -z "$CHOSEN_AUDITOR" ] && CHOSEN_AUDITOR="$DEFAULT_AUDITOR"
    fi
  else
    [ -z "$CHOSEN_BUILDER" ] && CHOSEN_BUILDER="$DEFAULT_BUILDER"
    [ -z "$CHOSEN_AUDITOR" ] && CHOSEN_AUDITOR="$DEFAULT_AUDITOR"
  fi
fi

# Validate builder and auditor
if ! is_allowed "$CHOSEN_BUILDER"; then
  echo "Error: Builder model '$CHOSEN_BUILDER' is not in allowed models list." >&2
  exit 1
fi

if ! is_allowed "$CHOSEN_AUDITOR"; then
  echo "Error: Auditor model '$CHOSEN_AUDITOR' is not in allowed models list." >&2
  exit 1
fi

if [ "$CHOSEN_BUILDER" = "$CHOSEN_AUDITOR" ]; then
  echo "Error: Auditor model ('$CHOSEN_AUDITOR') must differ from builder model ('$CHOSEN_BUILDER')." >&2
  exit 1
fi

# Planner, epic_planner, and subagents default to builder unless set
if [ -z "$CHOSEN_PLANNER" ]; then
  CHOSEN_PLANNER="$CHOSEN_BUILDER"
fi
if [ -z "$CHOSEN_EPIC_PLANNER" ]; then
  CHOSEN_EPIC_PLANNER="$CHOSEN_BUILDER"
fi
if [ -z "$CHOSEN_SUBAGENTS" ]; then
  CHOSEN_SUBAGENTS="$DEFAULT_SUBAGENTS"
fi
if [ -z "$CHOSEN_SCORER" ]; then
  CHOSEN_SCORER="$DEFAULT_SCORER"
fi
if [ -z "$CHOSEN_BRIEFER" ]; then
  CHOSEN_BRIEFER="$DEFAULT_BRIEFER"
fi

for role_pair in "planner:$CHOSEN_PLANNER" "epic_planner:$CHOSEN_EPIC_PLANNER" "subagents:$CHOSEN_SUBAGENTS" "scorer:$CHOSEN_SCORER" "briefer:$CHOSEN_BRIEFER"; do
  r="${role_pair%%:*}"
  m="${role_pair##*:}"
  if ! is_allowed "$m"; then
    echo "Error: Role '$r' model '$m' is not in allowed models list." >&2
    exit 1
  fi
done

# Write models.yml
cat > "$MODELS_FILE" <<EOF
# Model configuration for Grok Bot Agent Factory
# Run ./scripts/setup-models.sh to change these models.
builder: $CHOSEN_BUILDER
auditor: $CHOSEN_AUDITOR
planner: $CHOSEN_PLANNER
epic_planner: $CHOSEN_EPIC_PLANNER
subagents: $CHOSEN_SUBAGENTS
scorer: $CHOSEN_SCORER
briefer: $CHOSEN_BRIEFER
EOF

# Synchronize .factory/config.json and .cursor/agents/* from models.yml (#213)
python3 -c "
import json, os, re
root = '$ROOT_DIR'
builder = '$CHOSEN_BUILDER'
auditor = '$CHOSEN_AUDITOR'
planner = '$CHOSEN_PLANNER'
subagents = '$CHOSEN_SUBAGENTS'

# 1. Update .factory/config.json
cfg_path = os.path.join(root, '.factory', 'config.json')
if os.path.exists(cfg_path):
    with open(cfg_path, 'r', encoding='utf-8') as f:
        cfg = json.load(f)
    cfg.setdefault('intake', {})['maxConcurrency'] = 1
    cfg.setdefault('builder', {})['maxConcurrency'] = 1
    cfg.setdefault('gates', {})['maxRetries'] = 1
    models = cfg.setdefault('models', {})
    models.setdefault('rework', {})['maxRetries'] = 1
    models.setdefault('builderStandard', {})['model'] = builder
    models.setdefault('builderComplex', {})['model'] = builder
    models.setdefault('rework', {})['model'] = builder
    models.setdefault('verifier', {})['model'] = builder
    models.setdefault('interrogator', {})['model'] = auditor
    models.setdefault('planner', {})['model'] = planner
    with open(cfg_path, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2)
        f.write('\n')

# 2. Update .cursor/agents/*
agents_dir = os.path.join(root, '.cursor', 'agents')
if os.path.exists(agents_dir):
    def update_agent_file(fname, model_val):
        fpath = os.path.join(agents_dir, fname)
        if not os.path.exists(fpath):
            return
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        content = re.sub(r'(^model:\s*).*$', r'\g<1>' + model_val, content, flags=re.MULTILINE)
        content = re.sub(r'up to 2 attempts', '1 attempt', content)
        content = re.sub(r'max 2 attempts', '1 attempt', content)
        content = re.sub(r'max 2 retries', '1 attempt', content)
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(content)

    update_agent_file('builder.md', builder)
    update_agent_file('interrogator.md', auditor)
    update_agent_file('routine-maker.md', builder)
"

# Validate written configuration
python3 "$ROOT_DIR/scripts/validate_models.py"

echo "✓ Successfully configured models in models.yml"
