#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Hong Kong Film Noir — Idempotent, Account-Guarded Historical PR Publisher
# =============================================================================
# Publishes the local historically-timestamped Git repository to GitHub as a
# public repository (`sabrehagen/hong-kong-film-noir`), replaying all 14
# chronological stages as real GitHub Pull Requests (preserving exact commit
# trees, historical author/committer dates, and Jackson Delahunt authorship)
# and auto-merging each PR sequentially into `main`.
#
# Auth:
#   Provide GH_TOKEN in the environment (or have DESKTOP_ENVIRONMENT_GITHUB_TOKEN
#   exported via ~/.zshenv). Never writes or prints any token.
#
# Usage:
#   ./scripts/publish_prs.sh               # defaults TARGET_GH_USER=sabrehagen
#   DRY_RUN=1 ./scripts/publish_prs.sh     # verify account & plan without writes
# =============================================================================

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

export NO_COLOR=1
export GH_FORCE_TTY=false
unset CLICOLOR_FORCE || true

REPO_NAME="${REPO_NAME:-hong-kong-film-noir}"
TARGET_GH_USER="${TARGET_GH_USER:-sabrehagen}"
DRY_RUN="${DRY_RUN:-0}"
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

# 2. Verify no file exceeds 25 MB before touching GitHub
OVERSIZED="$(find "$REPO_ROOT" -not -path '*/.git/*' -size +25M)"
if [[ -n "$OVERSIZED" ]]; then
  echo "ERROR: Files exceeding 25 MB found in repository:" >&2
  echo "$OVERSIZED" >&2
  exit 3
fi

if ! git rev-parse --verify refs/tags/stage-00-init >/dev/null 2>&1; then
  echo "ERROR: Missing stage-00-init tag." >&2
  exit 4
fi

if [[ "$DRY_RUN" == "1" ]]; then
  echo "[DRY RUN] Account guard PASSED (${AUTH_LOGIN} == ${TARGET_GH_USER})."
  echo "[DRY RUN] Zero files > 25 MB."
  python3 - "$MANIFEST" "$AUTH_LOGIN" "$REPO_NAME" <<'PYEOF'
import json, sys
stages = json.load(open(sys.argv[1]))
owner, repo = sys.argv[2], sys.argv[3]
print(f"[DRY RUN] Would create/verify public repo https://github.com/{owner}/{repo}")
print(f"[DRY RUN] Would push stage-00-init -> origin/main and sequentially replay {len(stages)} PRs:")
for s in stages:
    print(f"  PR #{s['pr_number']:02d} [{s['branch']}] ({s['prev_tag']}..{s['stage_tag']}): {s['title']}")
PYEOF
  exit 0
fi

# 3. Create public GitHub repo if it does not already exist
FULL_REPO="${AUTH_LOGIN}/${REPO_NAME}"
if ! gh repo view "$FULL_REPO" >/dev/null 2>&1; then
  echo "Creating public GitHub repository: ${FULL_REPO}..."
  gh repo create "$FULL_REPO" \
    --public \
    --description "Hong Kong Film Noir — 60s deterministic Blender 5.2.6 POV film built via multi-model hill climbing & calibrated 3-family blind judging"
else
  echo "Repository ${FULL_REPO} already exists — resuming idempotently."
fi

# Ensure origin remote points strictly to clean HTTPS URL (no embedded token!)
REMOTE_URL="https://github.com/${FULL_REPO}.git"
if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "$REMOTE_URL"
else
  git remote add origin "$REMOTE_URL"
fi

# 4. Initialize remote main with stage-00-init if main does not exist remotely yet
if ! git_auth ls-remote --exit-code --heads origin main >/dev/null 2>&1; then
  echo "Pushing initial base commit (stage-00-init) to origin/main..."
  git_auth push origin refs/tags/stage-00-init:refs/heads/main
  sleep 3
fi

# 5. Replay each stage sequentially using git commit-tree (zero conflicts, exact historical timestamps!)
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

python3 - "$MANIFEST" <<'PYEOF' > "$TMP_DIR/stages.tsv"
import json, sys
for s in json.load(open(sys.argv[1])):
    print("\t".join([
        str(s["pr_number"]),
        s["prev_tag"],
        s["stage_tag"],
        s["branch"],
        s["body_file"],
        s["title"],
    ]))
PYEOF

exec 3< "$TMP_DIR/stages.tsv"
while IFS=$'\t' read -r -u 3 PR_NUM PREV_TAG STAGE_TAG BRANCH BODY_FILE TITLE; do
  echo ""
  echo "-------------------------------------------------------------------"
  echo "Processing PR #${PR_NUM}: ${TITLE}"
  echo "-------------------------------------------------------------------"

  # Idempotency check: skip if an already-merged PR has this exact title
  EXISTING_MERGED="$( (NO_COLOR=1 gh pr list --repo "$FULL_REPO" --state merged --json title,number --limit 100 < /dev/null 2>/dev/null || echo '[]') \
    | python3 -c "import json,re,sys; title=sys.argv[1]; raw=re.sub(r'\x1b\[[0-9;]*m','',sys.stdin.read()).strip(); prs=json.loads(raw) if raw else []; m=[p['number'] for p in prs if p['title']==title]; print(m[0] if m else '')" "$TITLE")"
  if [[ -n "$EXISTING_MERGED" ]]; then
    echo "PR #${EXISTING_MERGED} already merged for '${TITLE}' — skipping."
    continue
  fi

  # Fetch latest origin/main
  git_auth fetch origin main --quiet
  PARENT_SHA="$(git rev-parse origin/main)"

  # Replay commits in PREV_TAG..STAGE_TAG onto current origin/main preserving EXACT tree & historical timestamps
  mapfile -t COMMITS < <(git rev-list --reverse "${PREV_TAG}..${STAGE_TAG}")
  if [[ "${#COMMITS[@]}" -eq 0 ]]; then
    echo "WARNING: No commits in ${PREV_TAG}..${STAGE_TAG}, skipping."
    continue
  fi

  CUR_PARENT="$PARENT_SHA"
  for ORIG_SHA in "${COMMITS[@]}"; do
    TREE_SHA="$(git rev-parse "${ORIG_SHA}^{tree}")"
    A_NAME="$(git show -s --format='%an' "$ORIG_SHA")"
    A_EMAIL="$(git show -s --format='%ae' "$ORIG_SHA")"
    A_DATE="$(git show -s --format='%aI' "$ORIG_SHA")"
    C_NAME="$(git show -s --format='%cn' "$ORIG_SHA")"
    C_EMAIL="$(git show -s --format='%ce' "$ORIG_SHA")"
    C_DATE="$(git show -s --format='%cI' "$ORIG_SHA")"
    MSG_FILE="${TMP_DIR}/msg_${ORIG_SHA}.txt"
    git show -s --format='%B' "$ORIG_SHA" > "$MSG_FILE"

    CUR_PARENT="$(
      GIT_AUTHOR_NAME="$A_NAME" \
      GIT_AUTHOR_EMAIL="$A_EMAIL" \
      GIT_AUTHOR_DATE="$A_DATE" \
      GIT_COMMITTER_NAME="$C_NAME" \
      GIT_COMMITTER_EMAIL="$C_EMAIL" \
      GIT_COMMITTER_DATE="$C_DATE" \
      git commit-tree "$TREE_SHA" -p "$CUR_PARENT" -F "$MSG_FILE"
    )"
  done

  echo "Replayed ${#COMMITS[@]} historical commit(s) onto origin/main -> ${CUR_PARENT:0:8}"
  git_auth push --force origin "${CUR_PARENT}:refs/heads/${BRANCH}"

  # Prepare PR body with authenticated GitHub owner substituted for __OWNER__
  RENDERED_BODY="${TMP_DIR}/pr_${PR_NUM}_body.md"
  sed "s/__OWNER__/${AUTH_LOGIN}/g" "${REPO_ROOT}/${BODY_FILE}" > "$RENDERED_BODY"

  # Check if open PR already exists for this branch
  EXISTING_OPEN="$(NO_COLOR=1 gh pr list --repo "$FULL_REPO" --state open --head "$BRANCH" --json number --jq '.[0].number // empty' < /dev/null)"
  if [[ -n "$EXISTING_OPEN" ]]; then
    echo "Updating existing open PR #${EXISTING_OPEN}..."
    NO_COLOR=1 gh pr edit "$EXISTING_OPEN" --repo "$FULL_REPO" --title "$TITLE" --body-file "$RENDERED_BODY" < /dev/null
    PR_ID="$EXISTING_OPEN"
  else
    PR_URL="$(NO_COLOR=1 gh pr create --repo "$FULL_REPO" --base main --head "$BRANCH" --title "$TITLE" --body-file "$RENDERED_BODY" < /dev/null | tr -d '\r')"
    echo "Created PR: ${PR_URL}"
    PR_ID="${PR_URL##*/}"
  fi

  echo "Auto-merging PR #${PR_ID} (merge commit, deleting head branch)..."
  NO_COLOR=1 gh pr merge "$PR_ID" --repo "$FULL_REPO" --merge --delete-branch < /dev/null
  sleep 2
done
exec 3<&-

# 6. Sync local main to the merged remote main and delete local pr/* scratch branches if desired
git_auth fetch origin main --quiet
git checkout main --quiet
git reset --hard origin/main
git branch --set-upstream-to=origin/main main

echo ""
echo "==================================================================="
echo "SUCCESS! Published https://github.com/${FULL_REPO}"
echo "All 14 historical stages are now merged as Pull Requests on GitHub!"
echo "==================================================================="
