#!/usr/bin/env bash
# Tests for repo-setup.sh with a fake gh on PATH. Run: bash tests/test_repo_setup.sh
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/../repo-setup.sh"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/bin" "$WORK/fix"
cp "$HERE/fake-gh" "$WORK/bin/gh"
export PATH="$WORK/bin:$PATH" FAKE_FIXTURES="$WORK/fix" FAKE_LOG="$WORK/log"
FAIL=0
pass() { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; FAIL=1; }
fx() { cat > "$WORK/fix/$1.json"; }   # fx repos_o_r  <<< json

REPO=o/new-course
fx repos_o_new-course <<'J'
{"private":false,"visibility":"public","size":10,"permissions":{"admin":true},
 "allow_squash_merge":true,"allow_merge_commit":false,"allow_rebase_merge":false,"allow_auto_merge":false,
 "delete_branch_on_merge":true,"has_issues":true,"has_wiki":false,
 "security_and_analysis":{"secret_scanning":{"status":"enabled"},"secret_scanning_push_protection":{"status":"enabled"}}}
J
fx repos_o_new-course_private-vulnerability-reporting <<< '{"enabled":true}'
fx repos_o_new-course_immutable-releases <<< '{"enabled":false,"enforced_by_owner":false}'
fx repos_o_new-course_actions_permissions_workflow <<< '{"default_workflow_permissions":"read","can_approve_pull_request_reviews":false}'
fx repos_o_new-course_pages <<< '{"build_type":"workflow"}'
fx repos_o_new-course_environments_github-pages <<< '{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}'
fx repos_o_new-course_environments_github-pages_deployment-branch-policies <<< '{"branch_policies":[{"name":"main","type":"branch"}]}'
fx repos_o_new-course_rulesets <<< '[{"id":7,"name":"Protect main","target":"branch","enforcement":"active"}]'
fx repos_o_new-course_rulesets_7 <<'J'
{"id":7,"name":"Protect main","target":"branch","enforcement":"active","source":"o/new-course",
 "conditions":{"ref_name":{"exclude":[],"include":["~DEFAULT_BRANCH"]}},"bypass_actors":[],
 "rules":[{"type":"deletion"},{"type":"non_fast_forward"},{"type":"creation"},{"type":"required_linear_history"},
  {"type":"pull_request","parameters":{"required_approving_review_count":0,"dismiss_stale_reviews_on_push":false,
   "required_reviewers":[],"require_code_owner_review":false,"require_last_push_approval":false,
   "required_review_thread_resolution":true,"allowed_merge_methods":["squash"]}},
  {"type":"required_status_checks","parameters":{"strict_required_status_checks_policy":true,"do_not_enforce_on_create":false,
   "required_status_checks":[{"context":"course","integration_id":15368}]}}]}
J

# 1. matching settings: all OK, exit 0
out="$("$TOOL" check $REPO --type course 2>&1)"; rc=$?
[ $rc = 0 ] && ! grep -q '^DIFFERS\|^CANNOT' <<<"$out" && grep -q '^OK .*ruleset' <<<"$out" && pass "check: matching settings are OK, exit 0" || { fail "check: matching settings"; echo "$out"; }

# 2. a changed setting: DIFFERS with have and want, exit 1
sed -i 's/"allow_merge_commit":false/"allow_merge_commit":true/' "$WORK/fix/repos_o_new-course.json"
out="$("$TOOL" check $REPO --type course 2>&1)"; rc=$?
[ $rc = 1 ] && grep -q 'DIFFERS .*repo.allow_merge_commit .*have true / want false' <<<"$out" && pass "check: changed setting is DIFFERS, exit 1" || { fail "check: changed setting"; echo "$out"; }
sed -i 's/"allow_merge_commit":true/"allow_merge_commit":false/' "$WORK/fix/repos_o_new-course.json"

# 3. a changed ruleset part and --checks override
out="$("$TOOL" check $REPO --type course --checks course,runtime 2>&1)"; rc=$?
[ $rc = 1 ] && grep -q "DIFFERS .*required_status_checks .*want \[\"course\",\"runtime\"\]" <<<"$out" && pass "check: --checks override is compared" || { fail "check: --checks"; echo "$out"; }

# 4. an unreadable endpoint is CANNOT READ, not DIFFERS
rm "$WORK/fix/repos_o_new-course_private-vulnerability-reporting.json"
sed -i 's/"permissions":{"admin":true}/"permissions":{"admin":false}/' "$WORK/fix/repos_o_new-course.json"
out="$("$TOOL" check $REPO --type course 2>&1)"
grep -q 'CANNOT READ .*private_vulnerability_reporting' <<<"$out" && pass "check: unreadable setting is CANNOT READ" || { fail "check: cannot read"; echo "$out"; }
sed -i 's/"permissions":{"admin":false}/"permissions":{"admin":true}/' "$WORK/fix/repos_o_new-course.json"
fx repos_o_new-course_private-vulnerability-reporting <<< '{"enabled":false}'

# 5. check makes no write call
: > "$WORK/log"; "$TOOL" check $REPO --type course >/dev/null 2>&1
! grep -v '^GET ' "$WORK/log" | grep -q . && pass "check: no write call" || { fail "check: wrote"; cat "$WORK/log"; }

# 6. apply --dry-run prints the calls and makes no write call (and needs no confirmation)
: > "$WORK/log"; out="$("$TOOL" apply $REPO --type course --dry-run 2>&1 </dev/null)"; rc=$?
if [ $rc = 0 ] && grep -q 'DRY-RUN  gh api -X PUT repos/o/new-course/private-vulnerability-reporting' <<<"$out" \
   && grep -q 'DRY-RUN  gh api -X PUT repos/o/new-course/rulesets/7' <<<"$out" && ! grep -v '^GET ' "$WORK/log" | grep -q .; then
  pass "apply --dry-run: prints calls, makes no write call"
else fail "apply --dry-run"; echo "$out"; cat "$WORK/log"; fi

# 7. apply without --yes needs the typed name
: > "$WORK/log"; out="$(echo wrong | "$TOOL" apply $REPO --type course 2>&1)"; rc=$?
[ $rc = 2 ] && ! grep -v '^GET ' "$WORK/log" | grep -q . && pass "apply: wrong confirmation changes nothing" || { fail "apply: confirmation"; echo "$out"; }

# 8. type mismatch with an existing ruleset is refused without --force
out="$("$TOOL" apply $REPO --type sandbox --dry-run 2>&1)"; rc=$?
[ $rc = 2 ] && grep -q 'looks like type' <<<"$out" && pass "apply: type mismatch refused" || { fail "apply: mismatch"; echo "$out"; }
"$TOOL" apply $REPO --type sandbox --dry-run --force >/dev/null 2>&1 && pass "apply: --force overrides the refusal" || fail "apply: --force"

# 8b. the shared type loads and uses its own tag rule
out="$("$TOOL" apply $REPO --type shared --dry-run 2>&1)"; rc=$?
[ $rc = 2 ] && grep -q "looks like type 'course', not 'shared'" <<<"$out" && pass "apply: shared type is refused on a course ruleset" || { fail "apply: shared mismatch"; echo "$out"; }
out="$("$TOOL" apply $REPO --type shared --checks course --dry-run 2>&1)"; rc=$?
[ $rc = 0 ] && grep -q 'refs/tags/v\*' <<<"$out" && pass "apply: shared type uses the v* tag rule" || { fail "apply: shared tag rule"; echo "$out"; }

# 9. empty repository: no ruleset call, a manual step instead
fx repos_o_new-course <<'J'
{"private":false,"visibility":"public","size":0,"permissions":{"admin":true},"has_wiki":true}
J
rm -f "$WORK/fix/repos_o_new-course_rulesets"*.json
out="$("$TOOL" apply $REPO --type course --dry-run 2>&1)"
! grep -q 'DRY-RUN.*rulesets' <<<"$out" && grep -q 'The repository is empty' <<<"$out" && pass "apply: empty repo defers rulesets to a manual step" || { fail "apply: empty repo"; echo "$out"; }

[ $FAIL = 0 ] && echo "All tests passed." || { echo "Some tests failed."; exit 1; }
