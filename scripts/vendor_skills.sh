#!/usr/bin/env bash
# Re-create the vendored skills from the pinned upstream commit and check them
# against skills.lock.json.
#
#   bash scripts/vendor_skills.sh          # verify only (default, no changes)
#   bash scripts/vendor_skills.sh --update # re-copy from the pinned commit, apply
#                                          # patches/*.patch (English translation), verify
#
# The skills are vendored (committed) rather than installed at session time, so
# that all participants run byte-identical code, even without network access.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK="$REPO_ROOT/skills.lock.json"
UPSTREAM_URL="$(python3 -c "import json;print(json.load(open('$LOCK'))['upstream']['url'])")"
UPSTREAM_COMMIT="$(python3 -c "import json;print(json.load(open('$LOCK'))['upstream']['commit'])")"

if [[ "${1:-}" == "--update" ]]; then
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  git -C "$TMP" init -q
  git -C "$TMP" remote add origin "$UPSTREAM_URL"
  git -C "$TMP" fetch -q --depth 1 origin "$UPSTREAM_COMMIT"
  git -C "$TMP" checkout -q FETCH_HEAD
  # Stage the upstream skills in the repository layout, then apply our local
  # patches (the English translation) before copying them into place.
  STAGE="$TMP/stage"
  mkdir -p "$STAGE/.github/skills"
  for s in protein-structure protein-interactions pymol-structure-visualization; do
    cp -r "$TMP/skills/$s" "$STAGE/.github/skills/$s"
  done
  git -C "$STAGE" init -q
  for p in "$REPO_ROOT"/patches/*.patch; do
    [[ -e "$p" ]] || continue
    git -C "$STAGE" apply --whitespace=nowarn "$p"
    echo "Applied $(basename "$p")"
  done
  for s in protein-structure protein-interactions pymol-structure-visualization; do
    rm -rf "$REPO_ROOT/.github/skills/$s"
    cp -r "$STAGE/.github/skills/$s" "$REPO_ROOT/.github/skills/$s"
  done
  rm -rf "$REPO_ROOT/packages/bioagent_core"
  cp -r "$TMP/packages/bioagent_core" "$REPO_ROOT/packages/bioagent_core"
  cp "$TMP/LICENSE" "$REPO_ROOT/.github/skills/LICENSE-bioinformatics-agent-skills"
  cp "$TMP/LICENSE" "$REPO_ROOT/packages/LICENSE-bioinformatics-agent-skills"
  find "$REPO_ROOT/.github/skills" "$REPO_ROOT/packages" -name "__pycache__" -prune -exec rm -rf {} +
  echo "Copied skills from $UPSTREAM_URL @ $UPSTREAM_COMMIT"
fi

python3 "$REPO_ROOT/scripts/hash_tree.py" --check "$LOCK"
