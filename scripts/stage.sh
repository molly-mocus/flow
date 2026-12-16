#!/usr/bin/env bash
# Stage only a tested release tag. Production promotion is always separate.
set -euo pipefail
cd "$(dirname "$0")/.."
tag=${1:?Usage: scripts/stage.sh v1.2.3}
[[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
repo=molly-mocus/flow
sha=$(gh api "repos/$repo/commits/$tag" --jq .sha)
[[ "$sha" == "$(gh api repos/$repo/commits/main --jq .sha)" ]]
run=$(gh run list -R "$repo" --workflow check.yml --event push --commit "$sha" --branch "$tag" --limit 1 --json databaseId,conclusion --jq '.[0]|select(.conclusion=="success")|.databaseId')
[[ $run =~ ^[0-9]+$ ]] || { echo "Missing successful tag check"; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# This static site has no build step. retrieve only tested files.
mkdir "$tmp/site"
for file in index.html vercel.json rx-worker.js flow.png pill.png meal.png manifest.webmanifest; do
  gh api "repos/$repo/contents/$file?ref=$sha" -H 'Accept: application/vnd.github.raw+json' > "$tmp/site/$file"
  git show "$sha:$file" | cmp - "$tmp/site/$file"
done
cd "$tmp/site"
sha256sum index.html vercel.json rx-worker.js flow.png pill.png meal.png manifest.webmanifest
if [[ ${2:-} == --verify-only ]]; then exit 0; fi
export VERCEL_ORG_ID=team_iPbVgi4JpjS2hVUyCjxjpTC3
export VERCEL_PROJECT_ID=prj_WAlefPfUwayVkqQnLvP1COspIVm1
vercel deploy --yes --scope molly-mocus-projects --meta "flowCommit=$sha" --meta "flowVersion=$tag"
