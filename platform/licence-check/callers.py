# SPDX-License-Identifier: MIT
"""LC-27: a course runs the shared licence check on every pull request and push to its main,
pinned to a commit on shared's main, and its deploy waits for it.

    python3 -B callers.py <the course's .github/workflows> [--shared-git DIR]

check.py runs this with --workflows. It reads the workflows with a small reader of the YAML
that workflows use (block maps and lists, flow lists, quoted and block scalars; no anchors),
so that shared's checks need only the Python standard library.

It fails when:
- no job calls WORKFLOW at a full 40-character commit;
- with --shared-git, that commit is not on shared's main;
- a workflow that calls it does not run on pull_request and on push to main;
- a job that deploys to Pages (actions/deploy-pages, or the github-pages environment) in the
  same workflow does not need the check, directly or through other jobs, or a job on that path
  runs whatever its needs' results (always(), !cancelled(), failure()) without requiring
  needs.<job>.result == 'success' of the job it waits on;
- a deploy in another workflow, started by workflow_run of the calling workflow, does not
  require github.event.workflow_run.conclusion == 'success'.

What it cannot tell is printed as a note: a deploy workflow that also runs on a schedule or
by hand, for example, waits only if its own script checks the result. A reviewer answers
LC-27 for those runs.
"""
import json
from pathlib import Path
import re
import subprocess
import sys

WORKFLOW = 'snowch-labs/course-and-lab-shared/.github/workflows/course-licence-check.yml'
REVISION = re.compile(r'[0-9a-f]{40}')
OVERRIDES = re.compile(r'\balways\(\)|\bcancelled\(\)|\bfailure\(\)')


class YamlError(ValueError):
    pass


def strip_comment(line):
    quote = None
    for i, c in enumerate(line):
        if quote:
            if c == quote:
                quote = None
        elif c in '"\'' and (i == 0 or line[i - 1] in ' :[{,-'):
            quote = c
        elif c == '#' and (i == 0 or line[i - 1] in ' \t'):
            return line[:i].rstrip()
    return line.rstrip()


def scalar(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] == '"':
        return json.loads(text)
    if len(text) >= 2 and text[0] == text[-1] == "'":
        return text[1:-1].replace("''", "'")
    if text.startswith('[') and text.endswith(']'):
        inner = text[1:-1].strip()
        return [scalar(x) for x in split_flow(inner)] if inner else []
    if text.startswith(('[', '{')) and not text.endswith((']', '}')):
        raise YamlError(f'a flow list or map is not closed: "{text}"')
    if text.startswith('{') and text.endswith('}'):
        inner = text[1:-1].strip()
        out = {}
        for item in split_flow(inner) if inner else []:
            key, _, value = item.partition(':')
            out[scalar(key)] = scalar(value) if value.strip() else None
        return out
    if text in ('true', 'false'):
        return text == 'true'
    if text in ('', '~', 'null'):
        return None
    return text


def split_flow(text):
    items, depth, quote, start = [], 0, None, 0
    for i, c in enumerate(text):
        if quote:
            quote = None if c == quote else quote
        elif c in '"\'':
            quote = c
        elif c in '[{':
            depth += 1
        elif c in ']}':
            depth -= 1
        elif c == ',' and depth == 0:
            items.append(text[start:i].strip())
            start = i + 1
    items.append(text[start:].strip())
    return [x for x in items if x]


def key_value(text):
    """(key, rest) when text is "key: rest" or "key:", else None."""
    m = re.match(r'''^("[^"]*"|'[^']*'|[^\s"'#\[\]{},][^:]*?)\s*:(?:\s+(.*))?$''', text)
    if not m:
        return None
    return scalar(m.group(1)), (m.group(2) or '')


def load(text):
    """Parse the subset of YAML that workflows use."""
    raw = text.replace('\t', '    ').split('\n')
    lines = []
    i = 0
    while i < len(raw):
        line = raw[i]
        body = strip_comment(line)
        if not body.strip() or body.strip() == '---':
            i += 1
            continue
        indent = len(body) - len(body.lstrip(' '))
        lines.append([indent, body.strip(), None])
        # A block scalar (| or >): keep its lines as the value, unparsed.
        if re.search(r'(?:^|:\s|-\s)[|>][-+]?\d*$', body.strip()):
            block = []
            i += 1
            while i < len(raw) and (not raw[i].strip() or len(raw[i]) - len(raw[i].lstrip(' ')) > indent):
                block.append(raw[i].strip())
                i += 1
            lines[-1][2] = ('\n' if body.strip().rstrip('-+0123456789').endswith('|') else ' ').join(
                b for b in block).strip()
            continue
        i += 1
    pos = 0

    def block(indent):
        nonlocal pos
        if pos >= len(lines):
            return None
        if lines[pos][1].startswith('- ') or lines[pos][1] == '-':
            return sequence(lines[pos][0])
        return mapping(lines[pos][0])

    def value_of(rest, own_indent, literal):
        nonlocal pos
        if literal is not None:
            return literal
        if rest.strip():
            value = rest
            # A plain scalar that goes on over more indented lines.
            while pos < len(lines) and lines[pos][0] > own_indent and key_value(lines[pos][1]) is None \
                    and not lines[pos][1].startswith('- '):
                value += ' ' + lines[pos][1]
                pos += 1
            return scalar(value)
        if pos < len(lines) and (lines[pos][0] > own_indent or
                                 (lines[pos][0] == own_indent and lines[pos][1].startswith('- '))):
            return block(lines[pos][0])
        return None

    def mapping(indent):
        nonlocal pos
        out = {}
        while pos < len(lines) and lines[pos][0] == indent and not lines[pos][1].startswith('- '):
            _, text, literal = lines[pos]
            kv = key_value(text)
            if kv is None:
                raise YamlError(f'cannot read "{text}"')
            pos += 1
            out[kv[0]] = value_of(kv[1], indent, literal)
        if pos < len(lines) and lines[pos][0] > indent:
            raise YamlError(f'unexpected indent at "{lines[pos][1]}"')
        return out

    def sequence(indent):
        nonlocal pos
        out = []
        while pos < len(lines) and lines[pos][0] == indent and (lines[pos][1].startswith('- ') or lines[pos][1] == '-'):
            _, text, literal = lines[pos]
            item = text[1:].strip()
            inner = indent + 2
            if not item:
                pos += 1
                out.append(block(lines[pos][0]) if pos < len(lines) and lines[pos][0] > indent else None)
                continue
            kv = key_value(item) if not item.startswith(('"', "'", '[', '{')) else None
            if kv is None:
                pos += 1
                out.append(literal if literal is not None else scalar(item))
                continue
            # "- key: value" starts a mapping whose other keys sit at the key's indent.
            inner = indent + (len(text) - len(item))
            lines[pos] = [inner, item, literal]
            out.append(mapping(inner))
        return out

    result = block(0) if lines else {}
    if pos != len(lines):
        raise YamlError(f'cannot read "{lines[pos][1]}"')
    return result


def triggers(workflow):
    on = workflow.get('on', workflow.get(True))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {name: None for name in on}
    return on if isinstance(on, dict) else {}


def runs_on_main(on):
    """True when the workflow runs on pull_request and on push to main."""
    if 'pull_request' not in on or 'push' not in on:
        return False
    push = on['push']
    if push is None:
        return True
    if not isinstance(push, dict):
        return False
    if 'branches' in push:
        branches = push['branches'] if isinstance(push['branches'], list) else [push['branches']]
        return 'main' in branches
    return 'branches-ignore' not in push


def needs_of(job):
    needs = job.get('needs') if isinstance(job, dict) else None
    if needs is None:
        return []
    return needs if isinstance(needs, list) else [needs]


def deploys(job):
    if not isinstance(job, dict):
        return False
    env = job.get('environment')
    name = env.get('name') if isinstance(env, dict) else env
    steps = job.get('steps') if isinstance(job.get('steps'), list) else []
    return name == 'github-pages' or any(
        isinstance(s, dict) and str(s.get('uses', '')).startswith('actions/deploy-pages@') for s in steps)


def wait_problems(jobs, deploy, check_jobs):
    """Problems with the paths from deploy to the check jobs in one workflow."""
    problems = []
    # Every path from deploy down to a check job, through needs.
    reach = {}

    def leads(name, seen=()):
        if name in check_jobs:
            return True
        if name in reach:
            return reach[name]
        if name in seen:
            return False
        reach[name] = any(leads(n, seen + (name,)) for n in needs_of(jobs.get(name, {})))
        return reach[name]

    if not leads(deploy):
        return [f'job {deploy} deploys, but does not wait for the licence check: add it to needs']
    stack, done = [deploy], set()
    while stack:
        name = stack.pop()
        if name in done or name in check_jobs:
            continue
        done.add(name)
        job = jobs.get(name, {})
        condition = str(job.get('if', '')) if isinstance(job, dict) else ''
        for need in needs_of(job):
            if not leads(need):
                continue
            if OVERRIDES.search(condition) and not re.search(
                    rf"needs\.{re.escape(need)}\.result\s*==\s*'success'", condition):
                problems.append(f"job {name} runs whatever {need}'s result ({condition.strip()}). "
                                f"Add needs.{need}.result == 'success' to its if")
            stack.append(need)
    return problems


def check(folder, shared_git=None):
    """Return the problems, and print notes on what cannot be told from the files."""
    folder = Path(folder)
    problems, notes = [], []
    workflows = {}
    for path in sorted(list(folder.glob('*.yml')) + list(folder.glob('*.yaml'))):
        try:
            data = load(path.read_text(encoding='utf-8'))
        except (YamlError, ValueError) as error:
            problems.append(f'{path.name}: cannot read it ({error})')
            continue
        if isinstance(data, dict):
            workflows[path.name] = data
    callers = {}
    for file, data in workflows.items():
        for name, job in (data.get('jobs') or {}).items():
            uses = str(job.get('uses', '')) if isinstance(job, dict) else ''
            if uses.split('@')[0] != WORKFLOW:
                continue
            ref = uses.partition('@')[2]
            callers.setdefault(file, []).append(name)
            if not REVISION.fullmatch(ref):
                problems.append(f'{file}: job {name} calls the licence check at "{ref}". Pin a full commit of shared\'s main')
            elif shared_git is not None:
                found = subprocess.run(['git', '-C', str(shared_git), 'merge-base', '--is-ancestor', ref, 'origin/main'],
                                       capture_output=True)
                if found.returncode != 0:
                    problems.append(f'{file}: job {name} calls the licence check at {ref}, which is not on shared\'s main')
    if not callers:
        return [f'no workflow in {folder} calls {WORKFLOW}@<commit> (LC-27)']
    for file, names in callers.items():
        if not runs_on_main(triggers(workflows[file])):
            problems.append(f'{file}: calls the licence check, but does not run on pull_request and on push to main')
    for file, data in workflows.items():
        jobs = data.get('jobs') or {}
        on = triggers(data)
        for name, job in jobs.items():
            if not deploys(job):
                continue
            if file in callers:
                problems.extend(f'{file}: {p}' for p in wait_problems(jobs, name, set(callers[file])))
                continue
            run = on.get('workflow_run') if isinstance(on.get('workflow_run'), dict) else None
            listed = run.get('workflows') if run else None
            listed = listed if isinstance(listed, list) else [listed] if listed else []
            started_by = [f for f in callers if workflows[f].get('name', f) in listed]
            if not started_by:
                problems.append(f'{file}: job {name} deploys, but neither waits for the licence check nor runs '
                                'after a workflow that calls it')
                continue
            chain, seen, stack = [], set(), [name]
            while stack:
                current = stack.pop()
                if current in seen:
                    continue
                seen.add(current)
                chain.append(str((jobs.get(current) or {}).get('if', '')))
                stack.extend(needs_of(jobs.get(current, {})))
            if not any(re.search(r"github\.event\.workflow_run\.conclusion\s*==\s*'success'", c) for c in chain):
                problems.append(f"{file}: job {name} runs after {', '.join(started_by)} without requiring "
                                "github.event.workflow_run.conclusion == 'success'")
            others = sorted(str(t) for t in on if t != 'workflow_run')
            if others:
                notes.append(f'{file}: also deploys on {", ".join(others)}; this check cannot tell whether those '
                             'runs wait for the licence check. Answer LC-27 for them in review')
    for note in notes:
        print('note:', note)
    return problems


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('workflows')
    parser.add_argument('--shared-git', default='')
    args = parser.parse_args(argv)
    problems = check(args.workflows, Path(args.shared_git) if args.shared_git else None)
    for problem in problems:
        print('error:', problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
