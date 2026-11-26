#!/usr/bin/env bash
# Run inside the Actions checkout. Only the dedicated data branch is updated.
set -euo pipefail

snapshot="${1:?Usage: bash publish.sh /path/to/gs_data.json}"
test -s "$snapshot"
branch="google-scholar-stats"
parent=""
remote_ref=$(git ls-remote --heads origin "refs/heads/$branch")
if [[ -n "$remote_ref" ]]; then
  git fetch --no-tags origin "refs/heads/$branch"
  parent=$(git rev-parse FETCH_HEAD)
fi

# A separate index builds a data-only tree without checking out or modifying main.
scratch=$(mktemp -d)
export GIT_INDEX_FILE="$scratch/index"
trap 'rm -f "$scratch/index" "$scratch/index.lock"; rmdir "$scratch"' EXIT
git read-tree --empty
blob=$(git hash-object -w "$snapshot")
git update-index --add --cacheinfo "100644,$blob,gs_data.json"
tree=$(git write-tree)
export GIT_AUTHOR_NAME="github-actions[bot]"
export GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME"
export GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
if [[ -n "$parent" ]]; then
  commit=$(git -c commit.gpgsign=false commit-tree "$tree" -p "$parent" -m "Update Google Scholar citation snapshot")
else
  commit=$(git -c commit.gpgsign=false commit-tree "$tree" -m "Initialize Google Scholar citation snapshot")
fi
# No force push: a conflicting writer fails safely and leaves the published data intact.
git push origin "$commit:refs/heads/$branch"
