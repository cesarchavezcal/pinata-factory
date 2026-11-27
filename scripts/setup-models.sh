#!/usr/bin/env bash
# `setup-models.sh` — Model configuration setup script for Grok Bot Agent Factory.
# Supports template presets (`--list-templates`, `--template <name>`), non-interactive
# CLI flags, and guided interactive model selection. Writes to models.yml at repo root.
#
# Usage:
#   ./scripts/setup-models.sh                     # Interactive or uses defaults if non-interactive
#   ./scripts/setup-models.sh --defaults          # Applies default template from models.templates.yml
#   ./scripts/setup-models.sh --list-templates    # Lists available templates and marks active preset
#   ./scripts/setup-models.sh --template <name>   # Applies a named preset from models.templates.yml
#   ./scripts/setup-models.sh --builder <model> --auditor <model> [--planner <m>] [--epic-planner <m>] [--subagents <m>] [--scorer <m>] [--briefer <m>] [--extra-review <m>]

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

ALLOWED_FILE="$ROOT_DIR/models.allowed.yml"
MODELS_FILE="$ROOT_DIR/models.yml"
TEMPLATES_FILE="$ROOT_DIR/models.templates.yml"

if [ ! -f "$ALLOWED_FILE" ]; then
  echo "Error: Allowed models file not found at $ALLOWED_FILE" >&2
  exit 1
fi

for arg in "$@"; do
  if [ "$arg" = "--from-orchestrator" ]; then
    if [ -f "$ROOT_DIR/scripts/sync_orchestrator_models.py" ]; then
      python3 "$ROOT_DIR/scripts/sync_orchestrator_models.py" --sync 2>/dev/null || true
    fi
    break
  fi
done

ALLOWED_MODELS=()
while IFS='' read -r line; do
  [ -n "$line" ] && ALLOWED_MODELS+=("$line")
done < <(python3 -c "
import sys, yaml
with open(sys.argv[1], encoding='utf-8') as f:
    data = yaml.safe_load(f)
models = data.get('models', []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
for m in models:
    if m:
        print(str(m).strip())
" "$ALLOWED_FILE")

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

if [ -f "$MODELS_FILE" ]; then
  DEFAULT_BUILDER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('builder', ''))" "$MODELS_FILE" 2>/dev/null || echo "")"
  DEFAULT_AUDITOR="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('auditor', ''))" "$MODELS_FILE" 2>/dev/null || echo "")"
  DEFAULT_PLANNER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('planner', ''))" "$MODELS_FILE" 2>/dev/null || echo "")"
  DEFAULT_EPIC_PLANNER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('epic_planner', ''))" "$MODELS_FILE" 2>/dev/null || echo "")"
  DEFAULT_SUBAGENTS="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('subagents', ''))" "$MODELS_FILE" 2>/dev/null || echo "")"
  DEFAULT_SCORER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('scorer', ''))" "$MODELS_FILE" 2>/dev/null || echo "")"
  DEFAULT_BRIEFER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('briefer', ''))" "$MODELS_FILE" 2>/dev/null || echo "")"
fi

if [ -z "$DEFAULT_BUILDER" ]; then
  for m in "${ALLOWED_MODELS[@]}"; do
    case "$m" in
      *hydrogen-high*|*neon-medium*) [ -z "$DEFAULT_BUILDER" ] && DEFAULT_BUILDER="$m" ;;
      *flash-high*|*neon-high*) [ -z "$DEFAULT_AUDITOR" ] && DEFAULT_AUDITOR="$m" ;;
      *flash-low*|*neon-low*)
        [ -z "$DEFAULT_SUBAGENTS" ] && DEFAULT_SUBAGENTS="$m"
        [ -z "$DEFAULT_BRIEFER" ] && DEFAULT_BRIEFER="$m"
        ;;
      *hydrogen-low*) [ -z "$DEFAULT_SCORER" ] && DEFAULT_SCORER="$m" ;;
    esac
  done
  [ -z "$DEFAULT_BUILDER" ] && DEFAULT_BUILDER="${ALLOWED_MODELS[0]}"
  [ -z "$DEFAULT_AUDITOR" ] && DEFAULT_AUDITOR="${ALLOWED_MODELS[1]:-${ALLOWED_MODELS[0]}}"
  [ -z "$DEFAULT_SUBAGENTS" ] && DEFAULT_SUBAGENTS="${ALLOWED_MODELS[0]}"
  [ -z "$DEFAULT_SCORER" ] && DEFAULT_SCORER="${ALLOWED_MODELS[0]}"
  [ -z "$DEFAULT_BRIEFER" ] && DEFAULT_BRIEFER="${ALLOWED_MODELS[0]}"
fi

ARG_BUILDER=""
ARG_AUDITOR=""
ARG_PLANNER=""
ARG_EPIC_PLANNER=""
ARG_SUBAGENTS=""
ARG_SCORER=""
ARG_BRIEFER=""
ARG_EXTRA_REVIEW=""
ARG_EXTRA_REVIEW_SET=0
SELECTED_TEMPLATE=""
LIST_TEMPLATES=0
USE_DEFAULTS=0
DETECT_PRESET=0

while [ $# -gt 0 ]; do
  case "$1" in
    --defaults)
      USE_DEFAULTS=1
      shift
      ;;
    --list-templates)
      LIST_TEMPLATES=1
      shift
      ;;
    --template)
      if [ $# -lt 2 ] || [ -z "${2:-}" ]; then
        echo "Error: --template requires a non-empty template name." >&2
        exit 1
      fi
      SELECTED_TEMPLATE="$2"
      shift 2
      ;;
    --detect)
      DETECT_PRESET=1
      shift
      ;;
    --builder)
      if [ $# -lt 2 ]; then
        echo "Error: --builder requires a model argument." >&2
        exit 1
      fi
      ARG_BUILDER="$2"
      shift 2
      ;;
    --auditor)
      if [ $# -lt 2 ]; then
        echo "Error: --auditor requires a model argument." >&2
        exit 1
      fi
      ARG_AUDITOR="$2"
      shift 2
      ;;
    --planner)
      if [ $# -lt 2 ]; then
        echo "Error: --planner requires a model argument." >&2
        exit 1
      fi
      ARG_PLANNER="$2"
      shift 2
      ;;
    --epic-planner|--epic_planner)
      if [ $# -lt 2 ]; then
        echo "Error: $1 requires a model argument." >&2
        exit 1
      fi
      ARG_EPIC_PLANNER="$2"
      shift 2
      ;;
    --subagents)
      if [ $# -lt 2 ]; then
        echo "Error: --subagents requires a model argument." >&2
        exit 1
      fi
      ARG_SUBAGENTS="$2"
      shift 2
      ;;
    --scorer)
      if [ $# -lt 2 ]; then
        echo "Error: --scorer requires a model argument." >&2
        exit 1
      fi
      ARG_SCORER="$2"
      shift 2
      ;;
    --briefer)
      if [ $# -lt 2 ]; then
        echo "Error: --briefer requires a model argument." >&2
        exit 1
      fi
      ARG_BRIEFER="$2"
      shift 2
      ;;
    --extra-review|--extra_review)
      if [ $# -lt 2 ]; then
        echo "Error: $1 requires a model argument (pass \"\" to clear)." >&2
        exit 1
      fi
      ARG_EXTRA_REVIEW="$2"
      ARG_EXTRA_REVIEW_SET=1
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
      echo "  --defaults                   Apply default template from models.templates.yml"
      echo "  --list-templates             List templates from models.templates.yml with active marker"
      echo "  --template <name>            Apply a named template from models.templates.yml"
      echo "  --detect                     Apply gemini, claude, codex, or hybrid from session directories"
      echo "  --from-orchestrator          Sync allowed models from orchestrator capabilities first"
      echo "  --builder <model>            Builder model"
      echo "  --auditor <model>            Auditor model (must differ from builder)"
      echo "  --planner <model>            Planner model (defaults to builder)"
      echo "  --epic-planner <model>       Epic planner model (defaults to builder)"
      echo "  --subagents <model>          Sub-agents model"
      echo "  --scorer <model>             Scorer model"
      echo "  --briefer <model>            Briefer model"
      echo "  --extra-review <model>       Optional non-gating extra_review model (\"\" to clear)"
      echo "  -h, --help                   Show this help"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

provider_session_present() {
  # Session directories only. Paid API key environment variables are ignored.
  # FACTORY_SESSION_ROOT overrides HOME for tests. Dotted and plain directory names both count.
  local provider="$1"
  local root="${FACTORY_SESSION_ROOT:-$HOME}"
  [ -d "${root}/.${provider}" ] || [ -d "${root}/${provider}" ]
}

if [ "$DETECT_PRESET" -eq 1 ] && [ -z "$SELECTED_TEMPLATE" ]; then
  detected=""
  for provider in gemini claude codex; do
    if provider_session_present "$provider"; then
      detected="${detected} ${provider}"
    fi
  done
  # shellcheck disable=SC2086
  set -- $detected
  detected_count=$#
  if [ "$detected_count" -eq 0 ]; then
    echo "No authenticated provider session detected. Stopping. Pass --template gemini|claude|codex|hybrid. No fallback applied." >&2
    exit 1
  elif [ "$detected_count" -ge 2 ]; then
    SELECTED_TEMPLATE="hybrid"
  else
    SELECTED_TEMPLATE="$1"
  fi
  echo "Detected provider preset: $SELECTED_TEMPLATE" >&2
fi

if [ "$LIST_TEMPLATES" -eq 1 ]; then
  if [ ! -f "$TEMPLATES_FILE" ]; then
    echo "Error: Templates registry not found at $TEMPLATES_FILE" >&2
    exit 1
  fi
  python3 -c "
import os, sys, yaml

templates_path, models_path = sys.argv[1], sys.argv[2]
with open(templates_path, encoding='utf-8') as f:
    tpl_data = yaml.safe_load(f) or {}

templates = tpl_data.get('templates') or {}
default_name = str(tpl_data.get('default_template') or '').strip()

current = {}
if os.path.isfile(models_path):
    with open(models_path, encoding='utf-8') as f:
        loaded = yaml.safe_load(f)
        if isinstance(loaded, dict):
            current = loaded

required_roles = ['builder', 'auditor', 'planner', 'epic_planner', 'subagents', 'scorer', 'briefer']
role_order = ['planner', 'epic_planner', 'builder', 'auditor', 'scorer', 'subagents', 'briefer', 'extra_review']

for name, spec in templates.items():
    roles = (spec or {}).get('roles') or {}
    desc = str((spec or {}).get('description') or '').strip()
    is_active = bool(current) and all(
        str(roles.get(r) or '').strip() == str(current.get(r) or '').strip()
        for r in required_roles
    ) and (
        str(roles.get('extra_review') or '').strip() == str(current.get('extra_review') or '').strip()
    )
    markers = []
    if name == default_name:
        markers.append('(default)')
    if is_active:
        markers.append('(active)')
    marker_suffix = (' ' + ' '.join(markers)) if markers else ''
    print(f'{name}{marker_suffix}')
    if desc:
        print(f'  description: {desc}')
    for role in role_order:
        val = str(roles.get(role) or '').strip()
        if val:
            print(f'  {role}: {val}')
" "$TEMPLATES_FILE" "$MODELS_FILE"
  exit 0
fi

CHOSEN_BUILDER=""
CHOSEN_AUDITOR=""
CHOSEN_PLANNER=""
CHOSEN_EPIC_PLANNER=""
CHOSEN_SUBAGENTS=""
CHOSEN_SCORER=""
CHOSEN_BRIEFER=""
CHOSEN_EXTRA_REVIEW=""
APPLIED_TEMPLATE=""

load_template_roles() {
  local target_tpl="$1"
  if [ ! -f "$TEMPLATES_FILE" ]; then
    echo "Error: Templates registry not found at $TEMPLATES_FILE" >&2
    exit 1
  fi
  local resolved_lines
  if ! resolved_lines="$(python3 -c "
import sys, yaml

templates_path, requested = sys.argv[1], sys.argv[2]
with open(templates_path, encoding='utf-8') as f:
    data = yaml.safe_load(f) or {}

templates = data.get('templates') or {}
if requested == '__DEFAULT__':
    requested = str(data.get('default_template') or '').strip()
if not requested or requested not in templates:
    available = ', '.join(templates.keys())
    sys.stderr.write(f'Error: Unknown template \"{requested}\". Available: {available}\n')
    sys.exit(1)

roles = (templates[requested] or {}).get('roles') or {}
print(requested)
for key in ['builder', 'auditor', 'planner', 'epic_planner', 'subagents', 'scorer', 'briefer', 'extra_review']:
    print(str(roles.get(key) or '').strip())
" "$TEMPLATES_FILE" "$target_tpl")"; then
    exit 1
  fi

  local parsed=()
  while IFS='' read -r line; do
    parsed+=("$line")
  done <<< "$resolved_lines"

  APPLIED_TEMPLATE="${parsed[0]:-}"
  CHOSEN_BUILDER="${parsed[1]:-}"
  CHOSEN_AUDITOR="${parsed[2]:-}"
  CHOSEN_PLANNER="${parsed[3]:-}"
  CHOSEN_EPIC_PLANNER="${parsed[4]:-}"
  CHOSEN_SUBAGENTS="${parsed[5]:-}"
  CHOSEN_SCORER="${parsed[6]:-}"
  CHOSEN_BRIEFER="${parsed[7]:-}"
  CHOSEN_EXTRA_REVIEW="${parsed[8]:-}"
}

apply_cli_overrides() {
  [ -n "$ARG_BUILDER" ] && CHOSEN_BUILDER="$ARG_BUILDER"
  [ -n "$ARG_AUDITOR" ] && CHOSEN_AUDITOR="$ARG_AUDITOR"
  [ -n "$ARG_PLANNER" ] && CHOSEN_PLANNER="$ARG_PLANNER"
  [ -n "$ARG_EPIC_PLANNER" ] && CHOSEN_EPIC_PLANNER="$ARG_EPIC_PLANNER"
  [ -n "$ARG_SUBAGENTS" ] && CHOSEN_SUBAGENTS="$ARG_SUBAGENTS"
  [ -n "$ARG_SCORER" ] && CHOSEN_SCORER="$ARG_SCORER"
  [ -n "$ARG_BRIEFER" ] && CHOSEN_BRIEFER="$ARG_BRIEFER"
  if [ "$ARG_EXTRA_REVIEW_SET" -eq 1 ]; then
    CHOSEN_EXTRA_REVIEW="$ARG_EXTRA_REVIEW"
  fi
}

if [ -n "$SELECTED_TEMPLATE" ]; then
  load_template_roles "$SELECTED_TEMPLATE"
  apply_cli_overrides
elif [ "$USE_DEFAULTS" -eq 1 ]; then
  if [ -f "$TEMPLATES_FILE" ]; then
    load_template_roles "__DEFAULT__"
    apply_cli_overrides
  else
    if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
      git checkout HEAD -- "$MODELS_FILE" 2>/dev/null || true
    fi
    CHOSEN_BUILDER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('builder', ''))" "$MODELS_FILE" 2>/dev/null || echo "$DEFAULT_BUILDER")"
    CHOSEN_AUDITOR="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('auditor', ''))" "$MODELS_FILE" 2>/dev/null || echo "$DEFAULT_AUDITOR")"
    CHOSEN_PLANNER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('planner', ''))" "$MODELS_FILE" 2>/dev/null || echo "$CHOSEN_BUILDER")"
    CHOSEN_EPIC_PLANNER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('epic_planner', ''))" "$MODELS_FILE" 2>/dev/null || echo "$CHOSEN_BUILDER")"
    CHOSEN_SUBAGENTS="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('subagents', ''))" "$MODELS_FILE" 2>/dev/null || echo "$DEFAULT_SUBAGENTS")"
    CHOSEN_SCORER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('scorer', ''))" "$MODELS_FILE" 2>/dev/null || echo "$DEFAULT_SCORER")"
    CHOSEN_BRIEFER="$(python3 -c "import sys, yaml; print((yaml.safe_load(open(sys.argv[1], encoding='utf-8')) or {}).get('briefer', ''))" "$MODELS_FILE" 2>/dev/null || echo "$DEFAULT_BRIEFER")"
    CHOSEN_EXTRA_REVIEW=""
    apply_cli_overrides
  fi
else
  apply_cli_overrides
fi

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

if [ -z "$CHOSEN_BUILDER" ] || [ -z "$CHOSEN_AUDITOR" ]; then
  if [ -t 0 ] || [ -p /dev/stdin ] || [ ! -t 0 ]; then
    if [ "$USE_DEFAULTS" -eq 0 ] && [ -z "$SELECTED_TEMPLATE" ] && [ -t 0 ]; then
      echo "============================================================" >&2
      echo "🤖 Grok Bot Agent Factory — Model Setup" >&2
      echo "============================================================" >&2
      [ -z "$CHOSEN_BUILDER" ] && CHOSEN_BUILDER="$(select_model "BUILDER" "$DEFAULT_BUILDER")"
      [ -z "$CHOSEN_AUDITOR" ] && CHOSEN_AUDITOR="$(select_model "AUDITOR" "$DEFAULT_AUDITOR" "$CHOSEN_BUILDER")"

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

if ! is_allowed "$CHOSEN_BUILDER"; then
  echo "Error: Builder model '$CHOSEN_BUILDER' is not in allowed models list." >&2
  exit 1
fi

if ! is_allowed "$CHOSEN_AUDITOR"; then
  echo "Error: Auditor model '$CHOSEN_AUDITOR' is not in allowed models list." >&2
  exit 1
fi

if [ "$(printf '%s' "$CHOSEN_BUILDER" | tr '[:upper:]' '[:lower:]')" = "$(printf '%s' "$CHOSEN_AUDITOR" | tr '[:upper:]' '[:lower:]')" ]; then
  echo "Error: Auditor model ('$CHOSEN_AUDITOR') must differ from builder model ('$CHOSEN_BUILDER')." >&2
  exit 1
fi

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

if [ -n "$CHOSEN_EXTRA_REVIEW" ]; then
  if ! is_allowed "$CHOSEN_EXTRA_REVIEW"; then
    echo "Error: Role 'extra_review' model '$CHOSEN_EXTRA_REVIEW' is not in allowed models list." >&2
    exit 1
  fi
  if [ "$(printf '%s' "$CHOSEN_EXTRA_REVIEW" | tr '[:upper:]' '[:lower:]')" = "$(printf '%s' "$CHOSEN_BUILDER" | tr '[:upper:]' '[:lower:]')" ]; then
    echo "Error: Role 'extra_review' ('$CHOSEN_EXTRA_REVIEW') must differ from builder model ('$CHOSEN_BUILDER')." >&2
    exit 1
  fi
fi

if ! PYTHONPATH="$ROOT_DIR" python3 - "$CHOSEN_BUILDER" "$CHOSEN_AUDITOR" "$CHOSEN_PLANNER" "$CHOSEN_EPIC_PLANNER" "$CHOSEN_SUBAGENTS" "$CHOSEN_SCORER" "$CHOSEN_BRIEFER" "$CHOSEN_EXTRA_REVIEW" <<'PY'
import sys
from scripts.model_policy import assert_configured_models_available

roles = {
    "builder": sys.argv[1],
    "auditor": sys.argv[2],
    "planner": sys.argv[3],
    "epic_planner": sys.argv[4],
    "subagents": sys.argv[5],
    "scorer": sys.argv[6],
    "briefer": sys.argv[7],
}
if sys.argv[8].strip():
    roles["extra_review"] = sys.argv[8]
try:
    assert_configured_models_available(roles)
except ValueError as exc:
    sys.stderr.write(str(exc) + "\n")
    sys.exit(1)
PY
then
  exit 1
fi

{
  echo "# Model configuration for Grok Bot Agent Factory"
  echo "# Run ./scripts/setup-models.sh to change these models."
  if [ -n "$APPLIED_TEMPLATE" ]; then
    echo "# Template: $APPLIED_TEMPLATE"
  fi
  echo "builder: $CHOSEN_BUILDER"
  echo "auditor: $CHOSEN_AUDITOR"
  echo "planner: $CHOSEN_PLANNER"
  echo "epic_planner: $CHOSEN_EPIC_PLANNER"
  echo "subagents: $CHOSEN_SUBAGENTS"
  echo "scorer: $CHOSEN_SCORER"
  echo "briefer: $CHOSEN_BRIEFER"
  if [ -n "$CHOSEN_EXTRA_REVIEW" ]; then
    echo "extra_review: $CHOSEN_EXTRA_REVIEW"
  fi
} > "$MODELS_FILE"

python3 -c "
import json, os, sys
root, builder, auditor, planner, extra_review = sys.argv[1:6]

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
    if extra_review:
        models['extraReview'] = {
            'pool': 'AGY_FAST',
            'providerInstanceId': 'antigravity',
            'model': extra_review,
            'role': 'advisory-review',
        }
    else:
        models.pop('extraReview', None)
    with open(cfg_path, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2)
        f.write('\n')

sys.path.insert(0, root)
from scripts.validate_models import sync_agent_models
sync_agent_models(root, os.path.join(root, 'models.yml'))
" "$ROOT_DIR" "$CHOSEN_BUILDER" "$CHOSEN_AUDITOR" "$CHOSEN_PLANNER" "$CHOSEN_EXTRA_REVIEW"

python3 "$ROOT_DIR/scripts/validate_models.py"

echo "✓ Successfully configured models in models.yml"
