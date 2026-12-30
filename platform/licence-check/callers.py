# SPDX-License-Identifier: MIT
"""LC-27: a course runs the shared licence check on every pull request and push to its main,
pinned to a commit on shared's main, and its deploy waits for it.

    python3 -B callers.py <the course's .github/workflows> [--shared-git DIR]

check.py runs this with --workflows. It reads the workflows with a small reader of the YAML that
workflows use, so that shared's checks need only the Python standard library. The reader fails
on anything it does not read exactly as GitHub does: anchors and aliases, tags, quoted or
repeated keys, merge keys, several documents, directives, tabs used to indent, and quoted
scalars over several lines. Such a workflow fails the check; write it plainly.

It fails when:
- no job calls WORKFLOW at a full 40-character commit;
- with --shared-git, that commit is not on shared's main;
- a workflow that calls it does not run on every pull request and every push to main: a
  pull_request or push filter on branches, paths or tags that leaves some out, pull_request types
  without opened, synchronize and reopened, or a push that only takes tags;
- the job that calls it has an if, or continue-on-error;
- a job that deploys to Pages (actions/deploy-pages, or the github-pages environment) in the same
  workflow does not wait for it through a chain of needs in which every job runs only when the job
  it needs succeeded: an if with no status function (GitHub adds success()), or one whose top-level
  && terms include success() or needs.<job>.result == 'success';
- a deploy in another workflow, started by workflow_run of the calling workflow, does not, through
  such a chain, reach a job whose if requires github.event.workflow_run.conclusion == 'success'.

What it cannot tell is printed as a note: a deploy workflow that also runs on a schedule or by
hand, for example, waits only if its own script checks the result. A reviewer answers LC-27 for
those runs.
"""
import json
from pathlib import Path
import re
import subprocess
import sys

WORKFLOW = 'snowch-labs/course-and-lab-shared/.github/workflows/course-licence-check.yml'
REVISION = re.compile(r'[0-9a-f]{40}')
# GitHub's expression functions, context names and string comparisons ignore case, and a call
# may have spaces before or inside its brackets.
STATUS = re.compile(r'\b(?:success|always|cancelled|failure)\s*\(\s*\)', re.I)
KEY = re.compile(r'[A-Za-z_][A-Za-z0-9_.-]*')
PR_TYPES = {'opened', 'synchronize', 'reopened'}
CONCLUSION = "github.event.workflow_run.conclusion == 'success'"


class YamlError(ValueError):
    pass


# --- The reader -----------------------------------------------------------------------------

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
    if text[:1] in ('&', '*', '!', '%', '@', '`', '|', '>') or text in ('?', '-') or text.startswith(('? ', '- ')):
        raise YamlError(f'cannot read "{text}": anchors, aliases, tags and other special values are not read')
    if text[:1] in '"\'':
        if len(text) < 2 or text[-1] != text[0]:
            raise YamlError(f'a quoted value is not closed on its line: {text}')
        if text[0] == '"':
            try:
                value = json.loads(text)
            except ValueError as error:
                raise YamlError(f'cannot read the quoted value {text}') from error
            if not isinstance(value, str):
                raise YamlError(f'cannot read the quoted value {text}')
            return value
        inner = text[1:-1]
        if re.search(r"(?<!')'(?!')", inner.replace("''", '')):
            raise YamlError(f'cannot read the quoted value {text}')
        return inner.replace("''", "'")
    if text.startswith('['):
        if not text.endswith(']'):
            raise YamlError(f'a flow list is not closed: "{text}"')
        inner = text[1:-1].strip()
        return [scalar(x) for x in split_flow(inner)] if inner else []
    if text.startswith('{'):
        if not text.endswith('}'):
            raise YamlError(f'a flow map is not closed: "{text}"')
        inner = text[1:-1].strip()
        out = {}
        for item in split_flow(inner) if inner else []:
            key, sep, value = item.partition(':')
            key = key.strip()
            if not sep or not KEY.fullmatch(key):
                raise YamlError(f'cannot read "{item}" in a flow map')
            if key in out:
                raise YamlError(f'the key {key} is repeated')
            out[key] = scalar(value) if value.strip() else None
        return out
    if text.startswith((']', '}')) or re.search(r':(\s|$)', text):
        raise YamlError(f'cannot read "{text}"')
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
    if quote or depth:
        raise YamlError(f'cannot read the flow value [{text}]')
    items.append(text[start:].strip())
    return [x for x in items if x]


def key_value(text):
    """(key, rest) when text is "key: rest" or "key:", else None. A key must be plain."""
    if text[:1] in '"\'?':
        raise YamlError(f'cannot read "{text}": quoted and complex keys are not read')
    m = re.match(r'^([^\s:#\[\]{},]+)\s*:(?:\s+(.*))?$', text)
    if not m:
        return None
    if not KEY.fullmatch(m.group(1)):
        raise YamlError(f'cannot read the key "{m.group(1)}"')
    return m.group(1), (m.group(2) or '')


def fold(lines):
    """A folded block scalar, as YAML folds it: a line break between two lines at the margin
    becomes a space, or is dropped when empty lines follow it; next to a line indented further,
    every break is kept."""
    out, empties, prev = '', 0, None
    for line in lines:
        if not line:
            empties += 1
            continue
        if prev is None:
            out += '\n' * empties
        elif prev[0] != ' ' and line[0] != ' ':
            out += '\n' * empties if empties else ' '
        else:
            out += '\n' * (empties + 1)
        out += line
        prev, empties = line, 0
    return out


def load(text):
    """Parse the subset of YAML that workflows use, or raise YamlError."""
    text = text.replace('\r\n', '\n')
    if '\r' in text or '\ufeff' in text[1:]:
        raise YamlError('a carriage return or byte order mark inside the text is not read')
    raw = text.lstrip('\ufeff').split('\n')
    lines = []
    i = 0
    started = False
    blank = comment = False
    while i < len(raw):
        line = raw[i]
        if re.match(r'^ *\t', line):
            raise YamlError(f'line {i + 1}: a tab used to indent')
        body = strip_comment(line)
        stripped = body.strip()
        if not stripped:
            blank = True
            i += 1
            continue
        if body.startswith('%'):
            raise YamlError(f'line {i + 1}: directives are not read')
        if body.rstrip() in ('---', '...') or body.startswith(('--- ', '... ')):
            if started or body.rstrip() != '---':
                raise YamlError(f'line {i + 1}: only one document is read')
            started = True
            i += 1
            continue
        started = True
        indent = len(body) - len(body.lstrip(' '))
        lines.append([indent, stripped, None, i + 1, blank or comment])
        blank, comment = False, body != line.rstrip()
        # A block scalar (| or >): keep its text, without the common indentation.
        found = re.search(r'(?:^|:\s+|^-\s+)([|>])([-+]?\d*)$', stripped)
        if found and found.group(2) not in ('', '-'):
            raise YamlError(f'line {i + 1}: only the block scalar styles |, |-, > and >- are read')
        if found:
            block = []
            i += 1
            while i < len(raw) and (not raw[i].strip() or len(raw[i]) - len(raw[i].lstrip(' ')) > indent):
                block.append(raw[i] if raw[i].strip() else '')
                i += 1
            while block and not block[-1].strip():
                block.pop()
            margin = min((len(b) - len(b.lstrip(' ')) for b in block if b.strip()), default=0)
            if any(not b.strip() and len(b) > margin for b in block):
                raise YamlError(f'line {i}: a block scalar line of spaces only is not read')
            if block and not block[0].strip() or any(b.strip() and b[margin] == '\t' for b in block):
                raise YamlError(f'line {i}: a block scalar that starts with an empty line is not read')
            body_lines = [b[margin:] for b in block]
            value = '\n'.join(body_lines) if found.group(1) == '|' else fold(body_lines)
            lines[-1][1] = stripped[:found.start(1)].rstrip() + (' ' if stripped[:found.start(1)].strip() else '')
            lines[-1][2] = value + ('' if found.group(2) == '-' else '\n') if block else ''
            continue
        i += 1
    pos = 0

    def where():
        return f'line {lines[pos][3]}' if pos < len(lines) else 'the end'

    def block(indent):
        if pos >= len(lines):
            return None
        if lines[pos][1] == '-' or lines[pos][1].startswith('- '):
            return sequence(lines[pos][0])
        return mapping(lines[pos][0])

    def value_of(rest, own_indent, literal):
        nonlocal pos
        if literal is not None:
            return literal
        if rest.strip():
            value = rest
            # A plain scalar that goes on over more indented lines.
            while pos < len(lines) and lines[pos][0] > own_indent:
                if value.strip()[:1] in '"\'[{':
                    raise YamlError(f'{where()}: a quoted or flow value over several lines is not read')
                if lines[pos][1].startswith('- ') or re.match(r'^[^\s:]+\s*:(\s|$)', lines[pos][1]):
                    raise YamlError(f'{where()}: unexpected indent at "{lines[pos][1]}"')
                if lines[pos][4]:
                    raise YamlError(f'{where()}: a plain value over several lines with an empty line or a comment is not read')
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
            text, literal = lines[pos][1], lines[pos][2]
            kv = key_value(text.strip())
            if kv is None:
                raise YamlError(f'{where()}: cannot read "{text}"')
            if kv[0] == '<<':
                raise YamlError(f'{where()}: merge keys are not read')
            if kv[0] in out:
                raise YamlError(f'{where()}: the key {kv[0]} is repeated')
            pos += 1
            out[kv[0]] = value_of(kv[1], indent, literal)
        if pos < len(lines) and lines[pos][0] > indent:
            raise YamlError(f'{where()}: unexpected indent at "{lines[pos][1]}"')
        return out

    def sequence(indent):
        nonlocal pos
        out = []
        while pos < len(lines) and lines[pos][0] == indent and (lines[pos][1] == '-' or lines[pos][1].startswith('- ')):
            text, literal = lines[pos][1], lines[pos][2]
            item = text[1:].strip()
            if not item and literal is None:
                pos += 1
                out.append(block(lines[pos][0]) if pos < len(lines) and lines[pos][0] > indent else None)
                continue
            if item[:1] in '"\'' and re.match(r'''^("[^"]*"|'[^']*')\s*:(\s|$)''', item):
                raise YamlError(f'{where()}: cannot read "{item}": quoted keys are not read')
            kv = None if not item or item[0] in '"\'[{' else key_value(item)
            if kv is None:
                pos += 1
                if literal is not None:
                    out.append(literal)
                else:
                    value = item
                    while pos < len(lines) and lines[pos][0] > indent:
                        if lines[pos][1].startswith('- ') or re.match(r'^[^\s:]+\s*:(\s|$)', lines[pos][1]):
                            raise YamlError(f'{where()}: unexpected indent at "{lines[pos][1]}"')
                        if lines[pos][4]:
                            raise YamlError(f'{where()}: a plain value over several lines with an empty line or a comment is not read')
                        value += ' ' + lines[pos][1]
                        pos += 1
                    out.append(scalar(value))
                continue
            # "- key: value" starts a mapping whose other keys sit at the key's indent.
            inner = indent + (len(text) - len(item))
            lines[pos] = [inner, item, literal, lines[pos][3], lines[pos][4]]
            out.append(mapping(inner))
        return out

    result = block(0) if lines else {}
    if pos != len(lines):
        raise YamlError(f'{where()}: cannot read "{lines[pos][1]}"')
    return result


# --- Conditions -----------------------------------------------------------------------------

def split_top(expression, operator):
    """The terms of expression joined by operator (&& or ||) outside brackets and quotes."""
    terms, depth, quote, start, i = [], 0, None, 0, 0
    while i < len(expression):
        c = expression[i]
        if quote:
            if c == quote:
                quote = None
        elif c == "'":
            quote = c
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
        elif depth == 0 and expression.startswith(operator, i):
            terms.append(expression[start:i])
            i += len(operator)
            start = i
            continue
        i += 1
    terms.append(expression[start:])
    return [normal(t) for t in terms]


def normal(term):
    """A term without spaces around it, outer brackets that hold all of it, or ${{ }}, in lower case
    and with function calls written fn(), as GitHub reads them alike."""
    term = re.sub(r'\s+', ' ', term.strip().replace('"', "'")).lower()
    term = re.sub(r'\b([a-z_][a-z0-9_]*) ?\( ?\)', r'\1()', term)
    if term.startswith('${{') and term.endswith('}}'):
        term = term[3:-2].strip()
    while term.startswith('(') and term.endswith(')') and _wraps(term):
        term = term[1:-1].strip()
    return term


def _wraps(term):
    depth = 0
    for i, c in enumerate(term):
        depth += c == '('
        depth -= c == ')'
        if depth == 0 and i < len(term) - 1:
            return False
    return True


def condition(job):
    value = job.get('if') if isinstance(job, dict) else None
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    value = str(value).strip()
    if '${{' in value and not whole_expression(value):
        # GitHub reads an if with ${{ }} around only part of it as a string, which is never
        # empty and so always true: the job runs whatever the licence check's result.
        return 'always()'
    return normal(value)


def whole_expression(value):
    """True when value is one ${{ }} that holds all of it, and so is read as an expression."""
    if not (value.startswith('${{') and value.endswith('}}')):
        return False
    inner = value[3:-2]
    return '${{' not in inner and '}}' not in inner


def implies(cond, atoms, allowed=()):
    """True when the condition can hold only if one of atoms holds. GitHub's && binds tighter than ||, so the
    condition is split on its top-level || first: every alternative must imply atom, unless it is
    one of allowed. An alternative implies atom when one of its top-level && terms is atom, or a
    bracketed term that implies it."""
    alternatives = split_top(cond, '||')
    if len(alternatives) > 1:
        return all(a in allowed or implies(a, atoms, allowed) for a in alternatives)
    for term in split_top(cond, '&&'):
        if term in atoms:
            return True
        if term != cond and (len(split_top(term, '||')) > 1 or len(split_top(term, '&&')) > 1) \
                and implies(term, atoms, allowed):
            return True
    return False


def requires_success(job, need):
    """True when the job runs only if the job it needs succeeded."""
    cond = condition(job)
    if not STATUS.search(cond):
        return True
    return implies(cond, ('success()', f"needs.{str(need).lower()}.result == 'success'"))


def gated_by_run(job):
    """True when the job's if requires the workflow run that started it to have succeeded, or that
    it was not started by a workflow run."""
    cond = condition(job)
    return bool(cond) and implies(cond, (CONCLUSION,), ("github.event_name != 'workflow_run'",))


# --- Workflows ------------------------------------------------------------------------------

def triggers(workflow):
    on = workflow.get('on', workflow.get(True))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {name: None for name in on}
    return on if isinstance(on, dict) else {}


def as_list(value):
    return value if isinstance(value, list) else [value]


def trigger_problems(on):
    """Why the triggers miss some pull request or some push to main."""
    problems = []
    if 'pull_request' not in on:
        problems.append('it does not run on pull_request')
    else:
        pr = on['pull_request']
        if pr is not None and not isinstance(pr, dict):
            problems.append('its pull_request trigger cannot be read')
        elif pr:
            for key in sorted(set(pr) - {'types'}):
                problems.append(f'its pull_request trigger has {key}, so some pull requests do not run it')
            if 'types' in pr and not PR_TYPES <= set(as_list(pr['types'])):
                problems.append('its pull_request types leave out opened, synchronize or reopened')
    if 'push' not in on:
        problems.append('it does not run on push')
    else:
        push = on['push']
        if push is not None and not isinstance(push, dict):
            problems.append('its push trigger cannot be read')
        elif push:
            for key in sorted(set(push) - {'branches', 'tags'}):
                problems.append(f'its push trigger has {key}, so some pushes to main do not run it')
            if 'branches' in push:
                if not set(as_list(push['branches'])) & {'main', '**', '*'}:
                    problems.append('its push branches leave out main')
            elif 'tags' in push:
                problems.append('its push trigger takes only tags')
    return problems


def needs_of(job):
    needs = job.get('needs') if isinstance(job, dict) else None
    if needs is None:
        return []
    return as_list(needs)


def permissions_grant_pages(value):
    """True when a permissions value gives the token pages: write. None means not set."""
    if isinstance(value, str):
        return value == 'write-all'
    return isinstance(value, dict) and value.get('pages') == 'write'


def deploys(job, workflow=None, called=None):
    """True when the job may publish to GitHub Pages: an actions/deploy-pages step, an environment
    named github-pages (in any case, or given by an expression), a token with pages: write, a local
    reusable workflow that deploys (called), or another repository's reusable workflow whose
    token is not kept from pages: write."""
    if not isinstance(job, dict):
        return False
    env = job.get('environment')
    name = str(env.get('name') if isinstance(env, dict) else env or '')
    if name.lower() == 'github-pages' or '${{' in name:
        return True
    steps = job.get('steps') if isinstance(job.get('steps'), list) else []
    if any(isinstance(s, dict) and str(s.get('uses', '')).startswith('actions/deploy-pages@') for s in steps):
        return True
    own = job.get('permissions')
    top = (workflow or {}).get('permissions')
    if permissions_grant_pages(own) or (own is None and permissions_grant_pages(top)):
        return True
    uses = str(job.get('uses', ''))
    if uses.startswith('./'):
        return bool(called and called(uses.split('@')[0]))
    if uses and uses.split('@')[0] != WORKFLOW:
        return own is None and top is None or permissions_grant_pages(own) or (
            own is None and permissions_grant_pages(top))
    return False


def waits(jobs, name, done, seen=()):
    """True when job name runs only after one of the jobs done succeeded, through needs."""
    if name in done:
        return True
    if name in seen or name not in jobs:
        return False
    job = jobs[name]
    return any(requires_success(job, need) and waits(jobs, need, done, seen + (name,)) for need in needs_of(job))


def run_waits(jobs, name, seen=()):
    """True when job name runs only after a job gated on the starting run's success, through needs."""
    if name in seen or name not in jobs:
        return False
    job = jobs[name]
    if gated_by_run(job):
        return True
    return any(requires_success(job, need) and run_waits(jobs, need, seen + (name,)) for need in needs_of(job))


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
            for key in ('if', 'continue-on-error'):
                if key in job:
                    problems.append(f'{file}: job {name} calls the licence check with {key}, so it may not run or count. '
                                    f'Remove {key}')
    if not callers:
        return problems + [f'no workflow in {folder} calls {WORKFLOW}@<commit> (LC-27)']
    for file, names in callers.items():
        jobs = workflows[file].get('jobs') or {}
        todo, seen = [n for name in names for n in needs_of(jobs[name])], set()
        while todo:
            need = todo.pop()
            if need in seen:
                continue
            seen.add(need)
            if need not in jobs:
                problems.append(f'{file}: the licence check needs {need}, which is not a job')
                continue
            if 'if' in jobs[need]:
                problems.append(f'{file}: job {need} has an if, and the licence check needs it, so the check may be '
                                f'skipped. Remove the if from {need}')
            todo.extend(needs_of(jobs[need]))

    def called(path, seen=()):
        """True when the local reusable workflow at path has a job that deploys."""
        name = path.rsplit('/', 1)[-1]
        if not path.startswith('./.github/workflows/') or name not in workflows or name in seen:
            return path.startswith('./.github/workflows/') and name not in workflows and name not in seen
        data = workflows[name]
        return any(deploys(j, data, lambda p: called(p, seen + (name,))) for j in (data.get('jobs') or {}).values())
    for file in callers:
        for problem in trigger_problems(triggers(workflows[file])):
            problems.append(f'{file}: calls the licence check, but {problem}')
    for file, data in workflows.items():
        jobs = data.get('jobs') or {}
        on = triggers(data)
        if set(on) == {'workflow_call'}:
            continue  # judged where it is called
        for name, job in jobs.items():
            if not deploys(job, data, called):
                continue
            if file in callers:
                if not waits(jobs, name, set(callers[file])):
                    problems.append(f'{file}: job {name} deploys, but does not wait for the licence check: every job on '
                                    'the way from it to the check must need the next one, and an if with always(), '
                                    "!cancelled() or another status function must require needs.<job>.result == 'success'")
                continue
            run = on.get('workflow_run') if isinstance(on.get('workflow_run'), dict) else None
            listed = as_list(run.get('workflows')) if run and run.get('workflows') else []
            started_by = [f for f in callers if workflows[f].get('name', f) in listed]
            if not started_by:
                problems.append(f'{file}: job {name} deploys, but neither waits for the licence check nor runs '
                                'after a workflow that calls it')
                continue
            if not run_waits(jobs, name):
                problems.append(f"{file}: job {name} runs after {', '.join(started_by)} without requiring, through "
                                f"its needs, {CONCLUSION}")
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
