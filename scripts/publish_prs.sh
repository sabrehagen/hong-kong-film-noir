#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Hong Kong Film Noir — Account-Guarded Stage PR Verifier / Publisher
# =============================================================================
# Checks that every chronological stage in docs/prs/manifest.json is merged on
# GitHub (`sabrehagen/hong-kong-film-noir`) and, only when asked, opens an
# ordinary Pull Request for a stage that is still missing.
#
# Commits are pushed exactly as they are in the local repository: this script
# never creates, rewrites or re-dates a commit, never sets an author or
# committer, never force-pushes, never merges and never resets a local branch.
# The former automatic history replay is retired. New rounds go through
# scripts/create_round_pr.sh.
#
# Auth:
#   Provide GH_TOKEN in the environment (or have DESKTOP_ENVIRONMENT_GITHUB_TOKEN
#   exported via ~/.zshenv). Never writes or prints any token.
#
# Usage:
#   ./scripts/publish_prs.sh               # verify only: account, blob sizes, which stages are merged (default)
#   DRY_RUN=0 ./scripts/publish_prs.sh     # also open a PR for each missing stage that is an ordinary descendant of main
# =============================================================================

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

export NO_COLOR=1
export GH_FORCE_TTY=false
unset CLICOLOR_FORCE || true

REPO_NAME="${REPO_NAME:-hong-kong-film-noir}"
TARGET_GH_USER="${TARGET_GH_USER:-sabrehagen}"
DRY_RUN="${DRY_RUN:-1}"
MANIFEST="${REPO_ROOT}/docs/prs/manifest.json"

# Ephemerally load DESKTOP_ENVIRONMENT_GITHUB_TOKEN if GH_TOKEN is not already set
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

echo "=== Hong Kong Film Noir GitHub PR Publisher ==="
echo "Repository root : $REPO_ROOT"
echo "Target repo     : ${TARGET_GH_USER}/${REPO_NAME}"
echo "Dry run         : $DRY_RUN"

if ! command -v gh >/dev/null 2>&1; then
  echo "ERROR: GitHub CLI (gh) is not installed." >&2
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 is required." >&2
  exit 1
fi
if [[ ! -f "$MANIFEST" ]]; then
  echo "ERROR: Missing PR manifest at $MANIFEST" >&2
  exit 1
fi

# 1. Strict Account Guardrail (blocks accidental publish to wrong GitHub account!)
AUTH_LOGIN="$(gh api user --jq .login 2>/dev/null || true)"
if [[ -z "$AUTH_LOGIN" ]]; then
  echo "ERROR: gh CLI is not authenticated. Export GH_TOKEN or run 'gh auth login'." >&2
  exit 1
fi

echo "Authenticated gh user: $AUTH_LOGIN"
if [[ "$AUTH_LOGIN" != "$TARGET_GH_USER" ]]; then
  echo "ABORTING: Authenticated GitHub CLI account is '${AUTH_LOGIN}', NOT expected '${TARGET_GH_USER}'!" >&2
  exit 2
fi

if [[ -z "${GH_TOKEN:-}" ]]; then
  echo "ERROR: GH_TOKEN must be exported for isolated git push authentication (never fallback to other keyring accounts)." >&2
  exit 2
fi

export AUTH_LOGIN

# Ephemeral git command wrapper using GH_TOKEN strictly in memory (never written to .git/config)
git_auth() {
  git \
    -c credential.helper= \
    -c 'credential.helper=!f() { test "$1" = get && printf "username=%s\npassword=%s\n" "$AUTH_LOGIN" "$GH_TOKEN"; }; f' \
    "$@"
}

FULL_REPO="${AUTH_LOGIN}/${REPO_NAME}"
MAX_BLOB_BYTES=$((25 * 1024 * 1024))
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# 2. Blobs over 25 MB, looked for only in what Git tracks (ignored renders, scans and caches are never pushed)
oversized() {                                                  # rev range or revs -> "bytes path" of every reachable blob that is too large
  git rev-list --objects "$@" | git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)' \
    | awk -v max="$MAX_BLOB_BYTES" '$1 == "missing" || $2 == "missing" || ($1 == "blob" && $2 + 0 > max) { $1 = ""; print }'
}

if ! git rev-parse --verify refs/tags/stage-00-init >/dev/null 2>&1; then
  echo "ERROR: Missing stage-00-init tag." >&2
  exit 4
fi

# 3. Which stages are already merged?
if ! gh repo view "$FULL_REPO" >/dev/null 2>&1; then
  echo "ERROR: ${FULL_REPO} does not exist or is not readable. Create it by hand first; this script does not." >&2
  exit 4
fi
NO_COLOR=1 gh pr list --repo "$FULL_REPO" --state all --json title,number,state --limit 1000 < /dev/null > "$TMP_DIR/prs.json"
python3 - "$MANIFEST" "$TMP_DIR/prs.json" <<'PYEOF' > "$TMP_DIR/stages.tsv"
import json, re, sys
stages = json.load(open(sys.argv[1]))
prs = json.loads(re.sub(r"\x1b\[[0-9;]*m", "", open(sys.argv[2]).read()) or "[]")
for s in stages:
    hit = {p["state"]: p["number"] for p in prs if p["title"] == s["title"]}
    state = next((k for k in ("MERGED", "OPEN") if k in hit), "MISSING")
    print("\t".join([state, str(hit.get(state, "-")), s["stage_tag"], s["branch"], s["body_file"], s["title"]]))
PYEOF

MISSING=0
while IFS=$'\t' read -r -u 3 STATE NUM STAGE_TAG BRANCH BODY_FILE TITLE; do
  printf '%-8s #%-4s %s\n' "$STATE" "$NUM" "$TITLE"
  [[ "$STATE" == "MISSING" ]] && MISSING=$((MISSING + 1))
done 3< "$TMP_DIR/stages.tsv"

if [[ "$MISSING" -eq 0 ]]; then
  echo "All stages are published. Nothing to do."
  exit 0
fi
if [[ "$DRY_RUN" != "0" ]]; then
  echo "[VERIFY ONLY] ${MISSING} stage(s) without a merged or open PR. DRY_RUN=0 opens ordinary PRs for them."
  exit 0
fi

# 4. Open an ordinary PR for the first missing stage, with its original commits. It is reviewed and merged by a person; then run this again for the next.
git_auth fetch "https://github.com/${FULL_REPO}.git" main --quiet
MAIN_SHA="$(git rev-parse FETCH_HEAD)"
while IFS=$'\t' read -r -u 3 STATE NUM STAGE_TAG BRANCH BODY_FILE TITLE; do
  [[ "$STATE" == "MISSING" ]] || continue
  STAGE_SHA="$(git rev-parse --verify "refs/tags/${STAGE_TAG}^{commit}")"
  if ! git merge-base --is-ancestor "$MAIN_SHA" "$STAGE_SHA"; then
    echo "ERROR: ${STAGE_TAG} does not descend from ${FULL_REPO}@main. Integrate it with an ordinary merge on a branch and scripts/create_round_pr.sh; its history is not replayed here." >&2
    exit 6
  fi
  BIG="$(oversized "${MAIN_SHA}..${STAGE_SHA}")"
  if [[ -n "$BIG" ]]; then
    echo "ERROR: ${STAGE_TAG} contains blobs over 25 MB (bytes path):" >&2
    echo "$BIG" >&2
    exit 3
  fi
  git_auth push "https://github.com/${FULL_REPO}.git" "${STAGE_SHA}:refs/heads/${BRANCH}"      # fast-forward or refused
  sed "s/__OWNER__/${AUTH_LOGIN}/g" "${REPO_ROOT}/${BODY_FILE}" > "$TMP_DIR/body.md"
  PR_URL="$(NO_COLOR=1 gh pr create --repo "$FULL_REPO" --base main --head "$BRANCH" --title "$TITLE" --body-file "$TMP_DIR/body.md" < /dev/null | tr -d '\r')"
  echo "Opened PR: ${PR_URL} (review and merge it, then run this again for the next stage)"
  exit 0
done 3< "$TMP_DIR/stages.tsv"
