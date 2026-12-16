#!/usr/bin/env bash
# Pull new commits from the original flap-sh repositories into this monorepo.
#
# Each upstream repo is cloned, its history rewritten into the package directory with
# git-filter-repo (the same transformation used for the initial import, so old commits keep
# identical hashes), and the result is merged into the current branch.
#
# Usage: scripts/sync-upstream.sh [package ...]
#   packages: vault-example pool-launch-example vault-component-template skills (default: all)
# Requires: git, git-filter-repo (pip install git-filter-repo)
set -euo pipefail

declare -A REPO=(
  [vault-example]=FlapVaultExample
  [pool-launch-example]=FlapPoolLaunchVaultExample
  [vault-component-template]=flap-vault-component-template
  [skills]=flap-skills
)
declare -A PREFIX=(
  [vault-example]=contracts/vault-example
  [pool-launch-example]=contracts/pool-launch-example
  [vault-component-template]=apps/vault-component-template
  [skills]=skills
)
BRANCH="${UPSTREAM_BRANCH:-main}"

command -v git-filter-repo >/dev/null || { echo "git-filter-repo not found (pip install git-filter-repo)" >&2; exit 1; }
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
  echo "Working tree has uncommitted changes; commit or stash first." >&2
  exit 1
fi

pkgs=("$@")
[[ ${#pkgs[@]} -eq 0 ]] && pkgs=(vault-example pool-launch-example vault-component-template skills)

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

for pkg in "${pkgs[@]}"; do
  repo="${REPO[$pkg]:-}"
  [[ -z "$repo" ]] && { echo "unknown package: $pkg" >&2; exit 1; }
  echo "==> $pkg  <-  flap-sh/$repo@$BRANCH"
  git clone --quiet --single-branch --branch "$BRANCH" "https://github.com/flap-sh/$repo.git" "$TMP/$pkg"
  (
    cd "$TMP/$pkg"
    git filter-repo --quiet --force --to-subdirectory-filter "${PREFIX[$pkg]}"
  )
  git fetch --quiet "$TMP/$pkg" "$BRANCH:refs/sync/$pkg"
  if git merge-base --is-ancestor "refs/sync/$pkg" HEAD; then
    echo "    already up to date"
  else
    git merge --no-edit -m "chore(sync): merge upstream flap-sh/$repo@$BRANCH into ${PREFIX[$pkg]}" "refs/sync/$pkg"
    # Upstream may have re-added a nested .gitmodules; it is not used by git outside the repo root.
    if [[ -f "${PREFIX[$pkg]}/.gitmodules" ]]; then
      echo "    note: ${PREFIX[$pkg]}/.gitmodules changed upstream – mirror new entries into the root .gitmodules"
      git rm --quiet "${PREFIX[$pkg]}/.gitmodules"
      git commit --quiet -m "chore(sync): drop nested .gitmodules in ${PREFIX[$pkg]}"
    fi
  fi
  git update-ref -d "refs/sync/$pkg"
done

echo "Done. Review with: git log --oneline --graph -n 20"
