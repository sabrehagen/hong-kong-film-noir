#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Hong Kong Film Noir — Ongoing Round Pull Request Helper (Opus-R11+)
# =============================================================================
# Creates a branch from the current HEAD, stages an explicit allowlist of round
# files (never a blanket "add everything"), commits with the identity configured
# in git config, pushes to origin using isolated GH_TOKEN auth, opens a formatted
# PR with __OWNER__ auto-substituted, and optionally auto-merges into main.
#
# What gets committed is first staged into a throwaway index and checked there
# (scope, forbidden paths, 25 MB per blob). The branch, the real index and GitHub
# are touched only when every check has passed. Ignored files are never looked at.
#
# Usage:
#   ./scripts/create_round_pr.sh \
#     --round opus-r11 \
#     --title "Stage 15: Opus-R11 — ..." \
#     --body-file docs/prs/pr_15_opus_r11.md \
#     [--commit-msg "Opus-R11: ..."] \
#     [--stage-paths "CONTRACT.md assets/bootstrap.lock.json"]   # add to the allowlist (repeatable)
#     [--staged-only]                                            # commit the index exactly as it stands
#     [--dry-run]                                                # check and list, change nothing, no network
#     [--auto-merge]
# =============================================================================

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

export NO_COLOR=1
export GH_FORCE_TTY=false
unset CLICOLOR_FORCE || true

ROUND=""
TITLE=""
BODY_FILE=""
COMMIT_MSG=""
AUTO_MERGE=0
DRY_RUN=0
STAGED_ONLY=0
EXTRA_PATHS=()
MAX_BLOB_BYTES=$((25 * 1024 * 1024))
TARGET_GH_USER="${TARGET_GH_USER:-sabrehagen}"
REPO_NAME="${REPO_NAME:-hong-kong-film-noir}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --round) ROUND="$2"; shift 2 ;;
    --title) TITLE="$2"; shift 2 ;;
    --body-file) BODY_FILE="$2"; shift 2 ;;
    --commit-msg) COMMIT_MSG="$2"; shift 2 ;;
    --stage-paths) read -r -a _extra <<< "$2"; EXTRA_PATHS+=("${_extra[@]}"); shift 2 ;;
    --staged-only) STAGED_ONLY=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --auto-merge) AUTO_MERGE=1; shift ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

if [[ -z "$ROUND" || -z "$TITLE" || -z "$BODY_FILE" ]]; then
  echo "Usage: $0 --round <id> --title <title> --body-file <path> [--commit-msg <msg>] [--stage-paths \"<path> ...\"] [--staged-only] [--dry-run] [--auto-merge]" >&2
  exit 1
fi
if [[ ! -f "$BODY_FILE" ]]; then
  echo "ERROR: Body file not found: $BODY_FILE" >&2
  exit 1
fi

# Enforce AGENTS.md scorecard rule for hill-climbing round PRs (opus-r<N>)
if [[ "$ROUND" =~ ^opus-r([0-9]+)$ ]]; then
  RNUM="${BASH_REMATCH[1]}"
  SC_DARK="docs/diagrams/scorecard_r${RNUM}-dark.png"
  SC_LIGHT="docs/diagrams/scorecard_r${RNUM}-light.png"
  for sc in "$SC_DARK" "$SC_LIGHT"; do
    if [[ ! -f "$REPO_ROOT/$sc" ]]; then
      echo "ERROR: Missing required scorecard PNG: $sc (see AGENTS.md)" >&2
      exit 4
    fi
    if ! grep -q "$sc" "$BODY_FILE"; then
      echo "ERROR: PR body ($BODY_FILE) must embed $sc (see AGENTS.md)" >&2
      exit 4
    fi
    if ! grep -q "$sc" "$REPO_ROOT/README.md"; then
      echo "ERROR: README.md must be updated to embed $sc (see AGENTS.md)" >&2
      exit 4
    fi
  done
fi

# --- What may be committed ---------------------------------------------------
# Files named one by one, and folders whose new files are wanted as a whole.
ALLOWED_PATHS=(
  .gitignore README.md AGENTS.md CLAUDE.md .github docs scripts web
  fidelity/pairs.json fidelity/locks.md fidelity/locks.json fidelity/lock_pins.json
  fidelity/simulation_baseline.json fidelity/ledger.jsonl
  audio/build_noir_audio.py
)
# opus_build/: every tracked file, and of the new ones only sources in these folders.
OPUS_SOURCE_DIRS=(opus_build/checks opus_build/core opus_build/modules opus_build/post opus_build/render)
OPUS_SOURCE_RE='\.(py|sh|json|md)$'
# Never committed, whoever asks: generation staging, texture stores, caches, scene binaries, float images, secrets, personal voice sources, generated web builds.
FORBIDDEN_RE='(^|/)(\.gen_[^/]*|\.tx_store|\.tx|__pycache__|\.cache|node_modules)(/|$)|\.(blend[0-9]*|exr|tx|vdb|npz|pyc|pyo|tmp|lock|log|pem|key|token)$|(^|/)\.env([./]|$)|(^|/)(credentials[^/]*\.json|settings\.local\.json)$|^audio/(voice_[^/]*|auditions_[^/]*|\.cache)(/|$)|^opus_build/(publish|stills)/|^opus_build/assets/(cloth|vdb_steam|cc0_[^/]*)/|^web/(public/media|dist)(/|$)'

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

in_scope() {                                                   # is this path inside the allowlist (or --stage-paths)?
  local p="$1" a
  for a in "${ALLOWED_PATHS[@]}" opus_build "${EXTRA_PATHS[@]}"; do
    a="${a%/}"
    [[ "$p" == "$a" || "$p" == "$a"/* ]] && return 0
  done
  return 1
}

stage_scope() {                                                # stage the allowlist into whatever index GIT_INDEX_FILE names
  local p f known=()
  for p in "${ALLOWED_PATHS[@]}"; do
    if [[ -e "$p" ]]; then git add -- "$p"
    elif [[ -n "$(git ls-files -- "$p")" ]]; then git add -u -- "$p"; fi      # deleted on purpose
  done
  git add -u -- opus_build
  for p in "${OPUS_SOURCE_DIRS[@]}"; do [[ -d "$p" ]] && known+=("$p"); done
  while IFS= read -r -d '' f; do
    if [[ "$f" =~ $OPUS_SOURCE_RE && ! "$f" =~ $FORBIDDEN_RE ]]; then git add -- "$f"; fi
  done < <(git ls-files --others --exclude-standard -z -- "${known[@]}")
  for p in "${EXTRA_PATHS[@]}"; do
    if [[ ! -e "$p" && -z "$(git ls-files -- "$p")" ]]; then echo "ERROR: --stage-paths: no such file: $p" >&2; return 5; fi
    git add -- "$p"                                            # refuses ignored files, as it should
  done
}

check_index() {                                                # policy over the index only: the tracked and staged blobs that would be pushed, never the working tree
  local p bad=0 meta path
  while IFS= read -r -d '' p; do
    if [[ "$STAGED_ONLY" == "0" ]] && ! in_scope "$p"; then echo "ERROR: staged outside the allowlist: $p (unstage it, or name it with --stage-paths)" >&2; bad=5; fi
  done < <(git diff --cached --name-only --no-renames --diff-filter=d -z)
  while IFS= read -r -d '' p; do
    meta="${p%%$'\t'*}"; path="${p#*$'\t'}"
    if [[ "$path" =~ $FORBIDDEN_RE ]]; then echo "ERROR: forbidden path tracked or staged: $path" >&2; bad=5; fi
    [[ "$meta" == 160000* ]] && continue
    printf '%s %s\n' "$(cut -d' ' -f2 <<< "$meta")" "$path"
  done < <(git ls-files -s -z) > "$TMP_DIR/blobs"
  git cat-file --batch-check='%(objectsize) %(rest)' < "$TMP_DIR/blobs" \
    | awk -v max="$MAX_BLOB_BYTES" '$1 !~ /^[0-9]+$/ || $1 + 0 > max' > "$TMP_DIR/oversized"
  if [[ -s "$TMP_DIR/oversized" ]]; then
    echo "ERROR: tracked or staged blobs over 25 MB (bytes path) — aborting:" >&2
    cat "$TMP_DIR/oversized" >&2
    bad=3
  fi
  return "$bad"
}

# Rehearse in a copy of the index, with new blobs going to a throwaway object store
GIT_DIR_ABS="$(git rev-parse --absolute-git-dir)"
OBJECTS_ABS="$(cd "$(git rev-parse --git-path objects)" && pwd)"
mkdir -p "$TMP_DIR/objects"
[[ -f "$GIT_DIR_ABS/index" ]] && cp "$GIT_DIR_ABS/index" "$TMP_DIR/index"
(
  export GIT_INDEX_FILE="$TMP_DIR/index" GIT_OBJECT_DIRECTORY="$TMP_DIR/objects" GIT_ALTERNATE_OBJECT_DIRECTORIES="$OBJECTS_ABS"
  [[ "$STAGED_ONLY" == "1" ]] || stage_scope
  check_index
  git -c core.quotePath=false diff --cached --stat=160 > "$TMP_DIR/stat"
  git -c core.quotePath=false status --porcelain | grep -E '^( [MDT]|\?\?)' > "$TMP_DIR/left_out" || true
)
echo "=== To be committed on pr/${ROUND} ==="
if [[ -s "$TMP_DIR/stat" ]]; then cat "$TMP_DIR/stat"; else echo "(nothing: the index matches HEAD)"; fi
if [[ -s "$TMP_DIR/left_out" ]]; then
  echo "=== Changed but NOT included (outside the allowlist; add with --stage-paths) ==="
  cat "$TMP_DIR/left_out"
fi
if [[ "$DRY_RUN" == "1" ]]; then
  echo "[DRY RUN] scope, forbidden paths and blob sizes OK. No branch, index, commit, push or PR was touched."
  exit 0
fi

if [[ -z "${GH_TOKEN:-}" && -f "${HOME}/.zshenv" ]]; then
  set +u
  # shellcheck disable=SC1091
  source "${HOME}/.zshenv" >/dev/null 2>&1 || true
  set -u
  if [[ -n "${DESKTOP_ENVIRONMENT_GITHUB_TOKEN:-}" ]]; then
    export GH_TOKEN="$DESKTOP_ENVIRONMENT_GITHUB_TOKEN"
    export GITHUB_TOKEN="$DESKTOP_ENVIRONMENT_GITHUB_TOKEN"
  fi
fi

AUTH_LOGIN="$(gh api user --jq .login 2>/dev/null || true)"
if [[ "$AUTH_LOGIN" != "$TARGET_GH_USER" ]]; then
  echo "ABORTING: Authenticated gh user is '${AUTH_LOGIN:-none}', expected '${TARGET_GH_USER}'." >&2
  exit 2
fi
if [[ -z "${GH_TOKEN:-}" ]]; then
  echo "ABORTING: GH_TOKEN must be set for isolated git authentication." >&2
  exit 2
fi
export AUTH_LOGIN

git_auth() {
  git \
    -c credential.helper= \
    -c 'credential.helper=!f() { test "$1" = get && printf "username=%s\npassword=%s\n" "$AUTH_LOGIN" "$GH_TOKEN"; }; f' \
    "$@"
}

FULL_REPO="${AUTH_LOGIN}/${REPO_NAME}"
BRANCH="pr/${ROUND}"
COMMIT_MSG="${COMMIT_MSG:-$TITLE}"

git checkout -B "$BRANCH"
[[ "$STAGED_ONLY" == "1" ]] || stage_scope
check_index                                                    # once more on the real index: this is what gets pushed
if ! git diff --cached --quiet; then
  git commit -m "$COMMIT_MSG"
fi

git_auth push -u origin "$BRANCH"

TMP_BODY="$TMP_DIR/body.md"
sed "s/__OWNER__/${AUTH_LOGIN}/g" "$BODY_FILE" > "$TMP_BODY"

PR_URL="$(gh pr create --repo "$FULL_REPO" --base main --head "$BRANCH" --title "$TITLE" --body-file "$TMP_BODY")"
echo "Opened PR: $PR_URL"

if [[ "$AUTO_MERGE" == "1" ]]; then
  PR_ID="${PR_URL##*/}"
  GIT_DIR_REAL="$(cd "$(git rev-parse --git-dir)" && pwd -P)"
  GIT_COMMON_REAL="$(cd "$(git rev-parse --git-common-dir)" && pwd -P)"
  MAIN_IN_WORKTREE=0
  if git worktree list --porcelain | grep -qx 'branch refs/heads/main'; then
    MAIN_IN_WORKTREE=1
  fi
  if [[ "$GIT_DIR_REAL" != "$GIT_COMMON_REAL" || "$MAIN_IN_WORKTREE" == "1" ]]; then
    # Linked worktree (or `main` checked out in another worktree): merge with a true
    # merge commit on GitHub without checking out or locking local `main`.
    gh pr merge "$PR_ID" --repo "$FULL_REPO" --merge
    git_auth push origin --delete "$BRANCH" >/dev/null 2>&1 || true
    git_auth fetch origin main
    git checkout --detach origin/main
    git branch -D "$BRANCH" >/dev/null 2>&1 || true
    if [[ "$MAIN_IN_WORKTREE" == "0" ]]; then
      git_auth fetch origin main:main >/dev/null 2>&1 || true
    fi
  else
    gh pr merge "$PR_ID" --repo "$FULL_REPO" --merge --delete-branch
    git checkout main
    git_auth pull --ff-only origin main
  fi
  echo "Auto-merged PR #${PR_ID} into main!"
fi
