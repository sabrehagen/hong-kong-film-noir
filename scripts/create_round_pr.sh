#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Hong Kong Film Noir — Ongoing Round Pull Request Helper (Opus-R11+)
# =============================================================================
# Creates a branch from current main, stages round changes (code, docs/rounds/,
# docs/prs/, updated README.md), commits with Jackson Delahunt authorship,
# pushes to origin using isolated GH_TOKEN auth, opens a formatted PR with
# __OWNER__ auto-substituted, and optionally auto-merges into main.
#
# Usage:
#   ./scripts/create_round_pr.sh \
#     --round opus-r11 \
#     --title "Stage 15: Opus-R11 — ..." \
#     --body-file docs/prs/pr_15_opus_r11.md \
#     [--commit-msg "Opus-R11: ..."] \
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
TARGET_GH_USER="${TARGET_GH_USER:-sabrehagen}"
REPO_NAME="${REPO_NAME:-hong-kong-film-noir}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --round) ROUND="$2"; shift 2 ;;
    --title) TITLE="$2"; shift 2 ;;
    --body-file) BODY_FILE="$2"; shift 2 ;;
    --commit-msg) COMMIT_MSG="$2"; shift 2 ;;
    --auto-merge) AUTO_MERGE=1; shift ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

if [[ -z "$ROUND" || -z "$TITLE" || -z "$BODY_FILE" ]]; then
  echo "Usage: $0 --round <id> --title <title> --body-file <path> [--commit-msg <msg>] [--auto-merge]" >&2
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

OVERSIZED="$(find "$REPO_ROOT" -not -path '*/.git/*' -size +25M)"
if [[ -n "$OVERSIZED" ]]; then
  echo "ERROR: Files exceeding 25 MB found — aborting:" >&2
  echo "$OVERSIZED" >&2
  exit 3
fi

FULL_REPO="${AUTH_LOGIN}/${REPO_NAME}"
BRANCH="pr/${ROUND}"
COMMIT_MSG="${COMMIT_MSG:-$TITLE}"

git checkout -B "$BRANCH"
git add -A
if ! git diff --cached --quiet; then
  git commit -m "$COMMIT_MSG"
fi

git_auth push -u origin "$BRANCH"

TMP_BODY="$(mktemp)"
trap 'rm -f "$TMP_BODY"' EXIT
sed "s/__OWNER__/${AUTH_LOGIN}/g" "$BODY_FILE" > "$TMP_BODY"

PR_URL="$(gh pr create --repo "$FULL_REPO" --base main --head "$BRANCH" --title "$TITLE" --body-file "$TMP_BODY")"
echo "Opened PR: $PR_URL"

if [[ "$AUTO_MERGE" == "1" ]]; then
  PR_ID="${PR_URL##*/}"
  gh pr merge "$PR_ID" --repo "$FULL_REPO" --merge --delete-branch
  git checkout main
  git_auth pull --ff-only origin main
  echo "Auto-merged PR #${PR_ID} into main!"
fi
