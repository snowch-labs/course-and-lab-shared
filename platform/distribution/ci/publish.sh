#!/usr/bin/env bash
# Only for the protected publication job after approval of the exact digest.
set -euo pipefail
: "${GH_TOKEN:?Map github.token in the release step only}"
: "${OUT:?Set OUT to the verified CI artifact directory}"
repo=snowch-labs/course-and-lab-shared
test "${GITHUB_ACTIONS:-}" = true
test "${GITHUB_REPOSITORY:-}" = "$repo"
test "${GITHUB_EVENT_NAME:-}" = workflow_dispatch
test "${GITHUB_REF:-}" = refs/heads/main
tag=v0.1.0-rc.2
rev=${GITHUB_SHA:?}
name=v64-c-dev-0.1.0-rc.2.tar
sha=d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a
ci=$(cd "$(dirname "$0")" && pwd)
python3 "$ci/gate.py"
cd "$OUT"
for f in "$name" SHA256SUMS; do test -f "$f"; test ! -L "$f"; done
printf '%s  %s\n' "$sha" "$name" | cmp - SHA256SUMS
sha256sum -c SHA256SUMS
check_tag_absent() {
  gh api "repos/$repo/git/matching-refs/tags/$tag" | jq -e --arg ref "refs/tags/$tag" 'all(.[]; .ref != $ref)' >/dev/null
}
check_tag_absent
gh api --paginate "repos/$repo/releases?per_page=100" |
  jq -se --arg tag "$tag" 'all(.[][]; .tag_name != $tag)' >/dev/null
id=$(gh api --method POST "repos/$repo/releases" -f tag_name="$tag" -f target_commitish="$rev" \
  -f name="Browser Linux v64 with C development tools · 0.1.0-rc.2" \
  -F draft=true -F prerelease=true -F "body=@$ci/release-notes.md" --jq .id)
[[ "$id" =~ ^[1-9][0-9]*$ ]]
path="repos/$repo/releases/$id"
check_draft() {
  check_tag_absent
  gh api "$path" | jq -e --rawfile notes "$ci/release-notes.md" --arg tag "$tag" --arg rev "$rev" --arg sha "$sha" \
    '.draft and .prerelease and .tag_name==$tag and .target_commitish==$rev and (.body | contains($sha)) and
    (.body | sub("\\s+$";"")) == ($notes | sub("\\s+$";""))' >/dev/null
}
check_draft
test "$(gh api "$path" --jq '.assets|length')" = 0
# Upload by the returned draft ID, never by a mutable tag lookup.
for file in "$name" SHA256SUMS; do
  curl --fail-with-body --silent --show-error --proto '=https' \
    -H "Authorization: Bearer $GH_TOKEN" -H 'Content-Type: application/octet-stream' \
    --request POST --upload-file "$file" "https://uploads.github.com/repos/$repo/releases/$id/assets?name=$file" >/dev/null
done
check_draft
sum=$(sha256sum SHA256SUMS | cut -d' ' -f1)
gh api "$path" | jq -e --arg file "$name" --arg sha "sha256:$sha" --arg sum "sha256:$sum" \
  '(.assets|length)==2 and all(.assets[]; .state=="uploaded") and
   any(.assets[]; .name==$file and .digest==$sha) and
   any(.assets[]; .name=="SHA256SUMS" and .digest==$sum)' >/dev/null
python3 "$ci/gate.py"
gh api --method PATCH "$path" -F draft=false -F prerelease=true -f make_latest=false --jq .html_url
test "$(gh api "repos/$repo/commits/$tag" --jq .sha)" = "$rev"
url="https://github.com/$repo/releases/download/$tag"
curl --proto '=https' -fsSL "$url/SHA256SUMS" | cmp - SHA256SUMS
test "$(curl --proto '=https' -fsSL "$url/$name" | sha256sum | cut -d' ' -f1)" = "$sha"
