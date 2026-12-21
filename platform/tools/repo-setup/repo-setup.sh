#!/usr/bin/env bash
# Check or apply the standard settings of a course, runtime or sandbox repository.
# Needs only bash, gh (signed in with `gh auth login`) and jq. See README.md.
set -u

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GH_ACTIONS_APP_ID=15368   # integration id of GitHub Actions, as read from the live repos

usage() {
  cat <<'EOF'
Usage: repo-setup.sh check|apply <owner/repo> --type course|runtime|shared|sandbox [options]
  check              Read the settings and compare them. Changes nothing.
  apply              Set the settings, then run check.
Options:
  --type T           Required. One of the json files next to this script.
  --checks a,b       Required status checks. Replaces the default for the type.
  --dry-run          apply: print each API call without making it.
  --yes              apply: do not ask for the repository name.
  --force            apply: run even if the repo seems to be a different type.
Exit status: 0 all OK, 1 something DIFFERS, 2 usage error, 3 only CANNOT READ.
EOF
}

die() { echo "error: $*" >&2; exit 2; }

CMD="${1:-}"; REPO="${2:-}"
[ "$CMD" = check ] || [ "$CMD" = apply ] || { usage >&2; exit 2; }
[[ "$REPO" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || die "second argument must be owner/repo"
shift 2
TYPE=""; CHECKS_OVERRIDE=""; HAVE_CHECKS=0; DRY=0; YES=0; FORCE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --type) TYPE="${2:-}"; shift 2 ;;
    --checks) CHECKS_OVERRIDE="${2:-}"; HAVE_CHECKS=1; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --yes) YES=1; shift ;;
    --force) FORCE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done
[ -n "$TYPE" ] || die "--type is required"
[[ "$TYPE" =~ ^[a-z0-9-]+$ ]] && [ -f "$HERE/$TYPE.json" ] || die "unknown type '$TYPE' (no $HERE/$TYPE.json)"
[ "$CMD" = apply ] || [ "$DRY$YES$FORCE" = 000 ] || die "--dry-run, --yes and --force only apply to apply"
command -v gh >/dev/null || die "gh not found"
command -v jq >/dev/null || die "jq not found"

SPEC="$HERE/$TYPE.json"
NAME="${REPO#*/}"
BASE="repos/$REPO"
if [ "$HAVE_CHECKS" = 1 ]; then
  CHECKS_JSON="$(jq -cn --arg s "$CHECKS_OVERRIDE" '$s | split(",") | map(select(length>0))')"
else
  CHECKS_JSON="$(jq -c '.default_checks' "$SPEC")"
fi

# ---- reading ----------------------------------------------------------------
declare -A CACHE_OUT CACHE_RC
read_api() {  # read_api path -> sets OUT, RC (0 ok, 404 absent, 403 forbidden, 1 other)
  local p="$1" err out rc
  if [ -n "${CACHE_RC[$p]+x}" ]; then OUT="${CACHE_OUT[$p]}"; RC="${CACHE_RC[$p]}"; return; fi
  err="$(mktemp)"; out="$(gh api "$p" 2>"$err")"; rc=$?
  if [ $rc -eq 0 ]; then RC=0; OUT="$out"
  else
    OUT="$out $(cat "$err")"
    if grep -q -i "not permitted through this proxy\|HTTP 403\|must have admin\|Resource not accessible" <<<"$OUT"; then RC=403
    elif grep -q "HTTP 404\|Not Found" <<<"$OUT"; then RC=404
    else RC=1; fi
  fi
  rm -f "$err"; CACHE_OUT[$p]="$OUT"; CACHE_RC[$p]="$RC"
}

# ---- output -----------------------------------------------------------------
N_OK=0; N_DIFF=0; N_UNREAD=0
declare -a MANUAL=()
link() { echo "https://github.com/$REPO/settings/$1"; }
ok()      { N_OK=$((N_OK+1)); printf 'OK            %-44s %s\n' "$1" "$(short "$2")"; }
differs() { N_DIFF=$((N_DIFF+1)); printf 'DIFFERS       %-44s have %s / want %s\n' "$1" "$(short "$2")" "$(short "$3")"; }
unread()  { N_UNREAD=$((N_UNREAD+1)); printf 'CANNOT READ   %-44s needs admin or an endpoint this session may not call\n' "$1"; }
short() { local s="$1"; [ ${#s} -gt 110 ] && s="${s:0:107}..."; printf '%s' "$s"; }
cmp_json() {  # cmp_json label have want
  if [ "$(jq -cS . <<<"$2")" = "$(jq -cS . <<<"$3")" ]; then ok "$1" "$(jq -c . <<<"$3")"
  else differs "$1" "$(jq -c . <<<"$2")" "$(jq -c . <<<"$3")"; fi
}

# ---- desired rulesets -------------------------------------------------------
want_ruleset() {  # want_ruleset file -> json on stdout
  jq --arg repo "$NAME" --argjson checks "$CHECKS_JSON" --argjson app "$GH_ACTIONS_APP_ID" '
    walk(if type=="string" then gsub("\\{repo\\}"; $repo) else . end)
    | .rules |= map(
        if .type=="required_status_checks"
        then .parameters.required_status_checks = ($checks | map({context: ., integration_id: $app}))
        else . end)
    | if ($checks|length)==0 then .rules |= map(select(.type != "required_status_checks")) else . end
  ' "$HERE/rulesets/$1"
}

# Keep only the keys of the wanted shape, so server-added fields do not count.
JQ_NORM='
def shape($d):
  if ($d|type)=="object" and type=="object" then
    . as $h | reduce ($d|keys_unsorted[]) as $k ({}; .[$k] = ($h[$k] | shape($d[$k])))
  elif ($d|type)=="array" and type=="array" and ($d|length)>0 and ($d[0]|type)=="object" then map(shape($d[0]))
  else . end;
def rules_shape($d):
  sort_by(.type) | map(. as $r | ([$d[]|select(.type==$r.type)][0]) as $dr | if $dr==null then $r else shape($dr) end);
def canon: walk(if type=="array" then sort_by(tojson) else . end);
def view($d): {target, enforcement, bypass_actors,
  conditions: (.conditions | shape($d.conditions)),
  rules: (.rules | rules_shape($d.rules))} | canon;
'

# One line per differing part of a ruleset, so the owner can see what to change.
JQ_FLAT='
def flat: {target, enforcement, bypass: (.bypass_actors|length), refs: .conditions.ref_name.include}
  + ([.rules[] as $r | ({("rule " + $r.type): true}
      + (($r.parameters // {}) | to_entries | map({key: ("rule " + $r.type + " " + .key),
          value: (if (.value|type)=="array" then [.value[] | if type=="object" then .context else . end] else .value end)}) | from_entries))] | add // {});
'
ruleset_cmp() {  # ruleset_cmp label have_view want_view
  if [ "$(jq -cS . <<<"$2")" = "$(jq -cS . <<<"$3")" ]; then ok "$1" "matches"; return; fi
  local k
  while IFS= read -r k; do
    differs "$1: $k" "$(jq -c --arg k "$k" "$JQ_FLAT flat | if has(\$k) then .[\$k] else \"absent\" end" <<<"$2")" "$(jq -c --arg k "$k" "$JQ_FLAT flat | if has(\$k) then .[\$k] else \"absent\" end" <<<"$3")"
  done < <(jq -rn --argjson h "$2" --argjson w "$3" "$JQ_FLAT (\$h|flat) as \$a | (\$w|flat) as \$b | (\$a + \$b | keys[]) as \$k | select(\$a[\$k] != \$b[\$k]) | \$k")
}

# ---- checks -----------------------------------------------------------------
REPO_JSON=""; IS_ADMIN=0; IS_EMPTY=0
load_repo() {
  read_api "$BASE"
  [ "$RC" = 0 ] || { echo "error: cannot read $REPO ($(short "$OUT"))" >&2; exit 2; }
  REPO_JSON="$OUT"
  [ "$(jq -r '.permissions.admin // false' <<<"$REPO_JSON")" = true ] && IS_ADMIN=1
  [ "$(jq -r '.size // 0' <<<"$REPO_JSON")" = 0 ] && {
    read_api "$BASE/commits?per_page=1"
    [ "$RC" != 0 ] && IS_EMPTY=1
  }
  return 0
}

run_check() {
  echo "Checking $REPO as type '$TYPE'. Required checks: $(jq -r 'join(", ")' <<<"$CHECKS_JSON")"
  [ $IS_ADMIN = 1 ] || echo "note: your account is not an admin of $REPO, so admin-only settings cannot be read."
  [ $IS_EMPTY = 1 ] && echo "note: the repository has no commits, so no default branch exists yet."

  # repo settings and visibility
  local k want have
  while IFS= read -r k; do
    want="$(jq -c --arg k "$k" '.repo[$k]' "$SPEC")"; have="$(jq -c --arg k "$k" '.[$k]' <<<"$REPO_JSON")"
    cmp_json "repo.$k" "$have" "$want"
  done < <(jq -r '.repo | keys[]' "$SPEC")
  cmp_json "repo.visibility" "$(jq -c .visibility <<<"$REPO_JSON")" "$(jq -c .visibility "$SPEC")"

  # secret scanning
  while IFS= read -r k; do
    want="$(jq -c --arg k "$k" '.security_and_analysis[$k]' "$SPEC")"
    have="$(jq -c --arg k "$k" '.security_and_analysis[$k].status // empty' <<<"$REPO_JSON")"
    if [ -z "$have" ]; then unread "security.$k"; else cmp_json "security.$k" "$have" "$want"; fi
  done < <(jq -r '.security_and_analysis // {} | keys[]' "$SPEC")

  # single flag endpoints
  flag_check "private_vulnerability_reporting" "private-vulnerability-reporting"
  flag_check "immutable_releases" "immutable-releases"

  # actions workflow permissions
  if jq -e '.actions_workflow' "$SPEC" >/dev/null; then
    read_api "$BASE/actions/permissions/workflow"
    while IFS= read -r k; do
      want="$(jq -c --arg k "$k" '.actions_workflow[$k]' "$SPEC")"
      if [ "$RC" = 0 ]; then cmp_json "actions.$k" "$(jq -c --arg k "$k" '.[$k]' <<<"$OUT")" "$want"; else unread "actions.$k"; fi
    done < <(jq -r '.actions_workflow | keys[]' "$SPEC")
  fi

  # pages and the github-pages environment
  if jq -e '.pages' "$SPEC" >/dev/null; then
    want="$(jq -c .pages.build_type "$SPEC")"
    read_api "$BASE/pages"
    case "$RC" in
      0) cmp_json "pages.build_type" "$(jq -c .build_type <<<"$OUT")" "$want" ;;
      404) [ $IS_ADMIN = 1 ] && differs "pages.build_type" '"not enabled"' "$want" || unread "pages.build_type" ;;
      *) unread "pages.build_type" ;;
    esac
    want="$(jq -c .pages.environment_branches "$SPEC")"
    read_api "$BASE/environments/github-pages"
    case "$RC" in
      0)
        local custom names
        custom="$(jq -c '.deployment_branch_policy.custom_branch_policies // false' <<<"$OUT")"
        cmp_json "pages.environment_custom_branch_policies" "$custom" "true"
        read_api "$BASE/environments/github-pages/deployment-branch-policies"
        if [ "$RC" = 0 ]; then
          names="$(jq -c '[.branch_policies[]?.name]' <<<"$OUT")"
          cmp_json "pages.environment_branches" "$names" "$want"
        else unread "pages.environment_branches"; fi ;;
      404) [ $IS_ADMIN = 1 ] && differs "pages.environment_branches" '"no github-pages environment"' "$want" || unread "pages.environment_branches" ;;
      *) unread "pages.environment_branches" ;;
    esac
  fi

  # rulesets
  read_api "$BASE/rulesets"
  local list="$OUT" listrc="$RC" f w id have_rs
  while IFS= read -r f; do
    w="$(want_ruleset "$f")"
    local rname; rname="$(jq -r .name <<<"$w")"
    if [ "$listrc" != 0 ]; then unread "ruleset '$rname'"; continue; fi
    id="$(jq -r --arg n "$rname" '[.[] | select(.name==$n)][0].id // empty' <<<"$list")"
    if [ -z "$id" ]; then differs "ruleset '$rname'" '"missing"' '"present, active"'; continue; fi
    read_api "$BASE/rulesets/$id"
    if [ "$RC" != 0 ]; then unread "ruleset '$rname'"; continue; fi
    have_rs="$(jq -c --argjson d "$w" "$JQ_NORM view(\$d)" <<<"$OUT")"
    ruleset_cmp "ruleset '$rname' (id $id)" "$have_rs" "$(jq -c "$JQ_NORM view(.)" <<<"$w")"
  done < <(jq -r '.rulesets[]' "$SPEC")

  echo "Summary: $N_OK OK, $N_DIFF DIFFERS, $N_UNREAD CANNOT READ"
  [ $N_DIFF -gt 0 ] && return 1
  [ $N_UNREAD -gt 0 ] && return 3
  return 0
}

flag_check() {  # flag_check spec_key endpoint
  local want; want="$(jq -c --arg k "$1" '.[$k]' "$SPEC")"
  [ "$want" = null ] && return 0
  read_api "$BASE/$2"
  if [ "$RC" = 0 ]; then cmp_json "$1" "$(jq -c '.enabled' <<<"$OUT")" "$want"; else unread "$1"; fi
}

# ---- apply ------------------------------------------------------------------
LAST_ERR=""
write() {  # write METHOD path [json body]; returns 0 on success
  local m="$1" p="$2" body="${3:-}"
  if [ $DRY = 1 ]; then
    echo "DRY-RUN  gh api -X $m $p${body:+ --input - <<< $(jq -c . <<<"$body")}"
    return 0
  fi
  local out
  if [ -n "$body" ]; then out="$(gh api -X "$m" "$p" --input - <<<"$body" 2>&1)"
  else out="$(gh api -X "$m" "$p" 2>&1)"; fi
  local rc=$?
  if [ $rc -ne 0 ] && grep -q -i "already exists\|must be unique" <<<"$out"; then return 0; fi
  if [ $rc -ne 0 ]; then LAST_ERR="$(short "$(tr '\n' ' ' <<<"$out")")"; return 1; fi
  return 0
}

step() {  # step label manual_link_path manual_text method path [body]
  local label="$1" lp="$2" text="$3"; shift 3
  if write "$@"; then [ $DRY = 1 ] && echo "WOULD SET     $label" || echo "SET           $label"
  else echo "FAILED        $label: $LAST_ERR"; MANUAL+=("$text|$(link "$lp")"); fi
}

infer_type() {  # from the existing main ruleset: prints each type name it could be, or nothing
  read_api "$BASE/rulesets"; [ "$RC" = 0 ] || return 0
  local id; id="$(jq -r '[.[] | select(.target=="branch")][0].id // empty' <<<"$OUT")"
  [ -n "$id" ] || return 0
  read_api "$BASE/rulesets/$id"; [ "$RC" = 0 ] || return 0
  local ctx t
  ctx="$(jq -c '[.rules[] | select(.type=="required_status_checks") | .parameters.required_status_checks[].context] | sort' <<<"$OUT")"
  if ! jq -e '.rules[] | select(.type=="pull_request")' <<<"$OUT" >/dev/null; then echo sandbox; return 0; fi
  for t in "$HERE"/*.json; do
    [ "$(jq -c '.default_checks | sort' "$t")" = "$ctx" ] && jq -r .type "$t"
  done
  return 0
}

do_apply() {
  if [ $IS_ADMIN != 1 ]; then echo "error: apply needs admin on $REPO." >&2; exit 2; fi
  local seen; seen="$(infer_type)"
  if [ -n "$seen" ] && ! grep -qx "$TYPE" <<<"$seen" && [ "$HAVE_CHECKS" = 0 ] && [ $FORCE = 0 ]; then
    echo "error: the existing ruleset on $REPO looks like type '$(paste -sd/ <<<"$seen")', not '$TYPE'. Use --force to apply anyway." >&2; exit 2
  fi
  if [ $DRY = 0 ] && [ $YES = 0 ]; then
    printf 'This changes settings on %s (type %s). Type the repository name (%s) to continue: ' "$REPO" "$TYPE" "$REPO"
    local ans; read -r ans
    [ "$ans" = "$REPO" ] || { echo "Not confirmed. Nothing changed." >&2; exit 2; }
  fi
  [ $DRY = 1 ] && echo "Dry run: no change is made."
  echo "Applying type '$TYPE' to $REPO"
  local patch
  patch="$(jq -c '.repo' "$SPEC")"
  jq -e 'length>0' <<<"$patch" >/dev/null && step "repo settings: $(jq -r 'keys|join(", ")' <<<"$patch")" "" "Set these in General: $patch" PATCH "$BASE" "$patch"
  local sec; sec="$(jq -c '{security_and_analysis: (.security_and_analysis // {} | map_values({status: .}))}' "$SPEC")"
  [ "$(jq '.security_and_analysis|length' <<<"$sec")" != 0 ] && step "secret scanning and push protection" "security_analysis" \
    "Turn on secret scanning and push protection in Advanced Security." PATCH "$BASE" "$sec"
  if [ "$(jq -r .private_vulnerability_reporting "$SPEC")" = true ]; then
    step "private vulnerability reporting" "security_analysis" "Turn on private vulnerability reporting." PUT "$BASE/private-vulnerability-reporting"
  fi
  case "$(jq -r .immutable_releases "$SPEC")" in
    false)
      read_api "$BASE/immutable-releases"
      if [ "$RC" = 0 ] && [ "$(jq -r .enabled <<<"$OUT")" = true ]; then
        step "immutable releases off" "" "Turn off immutable releases in General, Releases." DELETE "$BASE/immutable-releases"
      fi ;;
    true) step "immutable releases on" "" "Turn on immutable releases in General, Releases." PUT "$BASE/immutable-releases" ;;
  esac
  if jq -e '.actions_workflow' "$SPEC" >/dev/null; then
    step "actions workflow permissions" "actions" \
      "In Actions, General, set workflow permissions to: $(jq -c .actions_workflow "$SPEC")" PUT "$BASE/actions/permissions/workflow" "$(jq -c .actions_workflow "$SPEC")"
  fi

  if [ $IS_EMPTY = 1 ]; then
    MANUAL+=("The repository is empty. Rulesets on the default branch were not created. Push a first commit to main (for example a README), then run apply again.|https://github.com/$REPO")
  else
    local f w rname id
    read_api "$BASE/rulesets"; local list="$OUT"
    while IFS= read -r f; do
      w="$(want_ruleset "$f")"; rname="$(jq -r .name <<<"$w")"
      id="$(jq -r --arg n "$rname" '[.[] | select(.name==$n)][0].id // empty' <<<"$list" 2>/dev/null)"
      if [ -n "$id" ]; then
        step "ruleset '$rname' (update $id)" "rules" "Make ruleset '$rname' match rulesets/$f." PUT "$BASE/rulesets/$id" "$w"
      else
        step "ruleset '$rname' (create)" "rules" "Create ruleset '$rname' from rulesets/$f." POST "$BASE/rulesets" "$w"
      fi
    done < <(jq -r '.rulesets[]' "$SPEC")
  fi

  if jq -e '.pages' "$SPEC" >/dev/null; then
    read_api "$BASE/pages"
    local bt; bt="$(jq -r .pages.build_type "$SPEC")"
    if [ "$RC" = 404 ]; then
      step "pages enable" "pages" "In Pages, set Source to GitHub Actions." POST "$BASE/pages" "$(jq -nc --arg b "$bt" '{build_type:$b}')"
    else
      step "pages build type" "pages" "In Pages, set Source to GitHub Actions." PUT "$BASE/pages" "$(jq -nc --arg b "$bt" '{build_type:$b}')"
    fi
    step "environment github-pages: limit to branches" "environments/github-pages" \
      "In Environments, github-pages, allow deployment from selected branches: $(jq -r '.pages.environment_branches|join(", ")' "$SPEC") only." \
      PUT "$BASE/environments/github-pages" '{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}'
    local b have_b
    read_api "$BASE/environments/github-pages/deployment-branch-policies"
    have_b="$(jq -c '[.branch_policies[]?.name]' <<<"$OUT" 2>/dev/null || echo '[]')"
    while IFS= read -r b; do
      jq -e --arg b "$b" 'index($b)' <<<"${have_b:-[]}" >/dev/null 2>&1 && continue
      step "environment github-pages: allow branch $b" "environments/github-pages" "Add deployment branch '$b' to the github-pages environment." \
        POST "$BASE/environments/github-pages/deployment-branch-policies" "$(jq -nc --arg n "$b" '{name:$n,type:"branch"}')"
    done < <(jq -r '.pages.environment_branches[]' "$SPEC")
  fi

  MANUAL+=("Make sure a workflow has a job named $(jq -r 'join(" and ")' <<<"$CHECKS_JSON" | sed 's/^$/(none required)/'). A required check that never runs blocks every merge.|$(link rules)")
  [ "$(jq -r .visibility "$SPEC")" != "$(jq -r .visibility <<<"$REPO_JSON")" ] && \
    MANUAL+=("Visibility is $(jq -r .visibility <<<"$REPO_JSON"), the standard is $(jq -r .visibility "$SPEC"). This script never changes visibility. Change it only with the owner's approval.|$(link '')")
  return 0
}

print_manual() {
  [ ${#MANUAL[@]} -gt 0 ] || return 0
  echo; echo "Manual steps:"
  local i=1 m
  for m in "${MANUAL[@]}"; do echo "  $i. ${m%|*}"; echo "     ${m##*|}"; i=$((i+1)); done
}

# ---- main -------------------------------------------------------------------
load_repo
if [ "$CMD" = check ]; then run_check; exit $?; fi
do_apply
if [ $DRY = 1 ]; then echo; echo "Dry run finished. check was not run."; print_manual; exit 0; fi
CACHE_OUT=(); CACHE_RC=()
echo; load_repo; run_check; rc=$?
print_manual
exit $rc
