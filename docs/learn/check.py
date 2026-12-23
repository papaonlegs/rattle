#!/usr/bin/env python3
# Copyright 2026 Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Checks the course: runs what the lessons run, makes their edits, and compares what is printed with what they show.

  python3 docs/learn/check.py [--antt FILE] [--rattle PROGRAM] [--need-rattle] [LESSON...]

It works on a copy, so your files stay as they are. In a lesson, a comment before each block says what the block is:

  <!-- run: exit N -->          commands after `$`, and their output. The last one must exit with N, and the others with 0.
  <!-- run: rattle exit N -->   the same, from the folder rattle/. This needs the Rattle compiler.
  <!-- from: FILE -->           whole lines that stand in FILE at this point of the lesson
  <!-- edit: FILE -->           a change to FILE: the `-` lines must stand there once, and the `+` lines replace them
  <!-- add: FILE -->            lines to put at the end of FILE
  <!-- not run: REASON -->      shown only

A block without such a comment is an error. FILE is in antt/, or starts with rattle/. In output, `…` stands for any
text in its line, and a line with nothing else stands for any number of lines. A failing `run` has to show the reason.

Each file in solutions/ solves the file of the same name. The unsolved one must be refused, and the solution accepted
without holes or axioms. It may differ only where the exercise has a `?` or says `change me`. With the exercise's code
put back under the solution's promises, it must be refused again.

Rattle parts use Bazel and the compiler at rattle/build/rattle, on x86-64 Linux. Without them, they are listed as not
checked, which --need-rattle makes an error. PROGRAM can stand in: `PROGRAM FOLDER LABEL` has to prove the crate in
FOLDER as if it were at LABEL, print the compiler's output, and exit with 0 (proved) or 1 (refused).

Exit status: 0 if all is well, 1 if something is wrong, 2 if the check can't start.
"""
import argparse, importlib.util, json, os, re, shlex, shutil, subprocess, sys, tempfile
from pathlib import Path

LEARN = Path(__file__).resolve().parent
ROOT = LEARN.parents[1]
REASON = re.compile(r'^\S+\.antt:\d+:\d+: (goal|[A-Z]\w+:)|^ *goal \S+, line \d+|^tampered$', re.M)
MAY_CHANGE = re.compile(r'\?|-- change me')
# Rattle exercises: the crate, what the reader copies into it, and the solution's files.
CRATES = {
    'max': ({'src/lib.rt': 'exercise.rt'}, {'src/lib.rt': 'max.rt'}),
    'times': ({'src/lib.rt': 'exercise.rt', 'proofs/Invariants.antt': 'exercise-invariants.antt'},
              {'src/lib.rt': None, 'proofs/Invariants.antt': 'times-invariants.antt'}),
}
REPAIRS = {'find': 'find.rt'}


class Wrong(Exception):
    pass


class Unchecked(Exception):
    pass


def blocks(text):
    """Each fenced block as (line number, kind, detail, body). The comment stands on the last line before it."""
    lines, i, before = text.split('\n'), 0, ''
    while i < len(lines):
        if lines[i].startswith('```'):
            start = i + 1
            i = next((k for k in range(start, len(lines)) if lines[k] == '```'), None)
            if i is None:
                raise Wrong(f'line {start}: this block has no end')
            m = re.fullmatch(r'<!-- (run|from|edit|add|not run): (.+) -->', before)
            if not m:
                raise Wrong(f'line {start}: no comment says what this block is')
            yield start, m[1], m[2], lines[start:i]
            before = ''
        elif lines[i].strip():
            before = lines[i]
        i += 1


def matches(shown, real):
    """Whether the shown lines describe the real ones, with `…` for what is left out."""
    if not shown:
        return not real
    if shown[0].strip() == '…':
        return any(matches(shown[1:], real[k:]) for k in range(len(real) + 1))
    pattern = '.*'.join(re.escape(part) for part in shown[0].split('…'))
    return bool(real) and re.fullmatch(pattern, real[0]) is not None and matches(shown[1:], real[1:])


class Copy:
    """A copy of the lessons to work in, laid out like the repository."""

    def __init__(self, options):
        self.options, self.top = options, Path(tempfile.mkdtemp(prefix='learn-')).resolve()
        self.antt = self.top / 'docs/learn/antt'
        shutil.copytree(LEARN, self.top / 'docs/learn')
        for part in ('learn', 'repairs'):
            shutil.copytree(ROOT / 'rattle/tests' / part, self.top / 'rattle/tests' / part, ignore=shutil.ignore_patterns('results'))
        (self.top / 'antt').mkdir()
        (self.top / 'antt/lib').symlink_to(ROOT / 'antt/lib')

    def __enter__(self):
        return self

    def __exit__(self, *_):
        shutil.rmtree(self.top, ignore_errors=True)

    def file(self, name):
        return self.top / name if name.startswith('rattle/') else self.antt / name

    def call(self, words, where, stderr=subprocess.STDOUT, **env):
        try:
            p = subprocess.run(words, cwd=where, env={**os.environ, **env}, stdout=subprocess.PIPE, stderr=stderr,
                               text=True, errors='replace', timeout=3600)
        except subprocess.TimeoutExpired:
            raise Wrong(f'`{shlex.join(map(str, words))}` took too long')
        return p.returncode, p.stdout or p.stderr or ''

    def run_antt(self, *words):
        cache = str(self.top / 'cache')
        return self.call([self.options.antt, *words], self.antt, ANTT_CACHE_DIR=cache, TERM='dumb')

    def prove(self, folder, label):
        """Proves one crate. Returns the exit status, 0 or 1, and the output."""
        if self.options.rattle:
            code, output = self.call([self.options.rattle, folder, label], self.top)
        elif self.options.bazel:
            build = ROOT / 'rattle/build'
            work = Path(tempfile.mkdtemp(prefix='learn-', dir=build))
            try:
                shutil.copytree(folder, work / folder.name)
                place = f'build/{work.name}/{folder.name}'
                code, output = self.call(['bazel', 'build', '--color=no', '--curses=no', f'//{place}'], ROOT / 'rattle')
                output = output.replace(place, label)
            finally:
                shutil.rmtree(work, ignore_errors=True)
        else:
            raise Unchecked
        if code not in (0, 1) or code == 1 and not re.search(r'^error', output, re.M):
            raise Wrong(f'the build of {label} ended with {code} and no verdict:\n{output}')
        return code, output

    def judge(self, attempt, name):
        """The same as `python3 tests/repairs/check.py --try ATTEMPT NAME`."""
        script = self.top / 'rattle/tests/repairs/check.py'
        if self.options.bazel:
            # Bazel's own lines go to stderr, and the verdict to stdout.
            return self.call([sys.executable, ROOT / 'rattle/tests/repairs/check.py', '--try', attempt, name], ROOT / 'rattle',
                             stderr=subprocess.PIPE)
        if not self.options.rattle:
            raise Unchecked
        spec = importlib.util.spec_from_file_location('repairs', script)
        repairs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(repairs)

        def verify(runs, _minutes=None):
            results = {}
            for key, (crate, source) in runs.items():
                (script.parent / crate / 'src/lib.rt').write_text(source)
                code, output = self.prove(script.parent / crate, f'tests/repairs/{crate}')
                goals = repairs.open_goals(output)
                results[key] = {'verdict': 'accepted'} if code == 0 else {'verdict': 'refused', 'goals': goals, 'output': output} \
                    if goals else {'verdict': 'error', 'output': output}
            return results
        repairs.verify = verify
        result = repairs.judge({'attempt': (name, attempt.read_text())})['attempt']
        return {'accepted': 0, 'tampered': 2}.get(result['verdict'], 1), repairs.described(result) + '\n' + result.get('output', '')

    def command(self, line, rattle):
        words = shlex.split(line)
        if not rattle and words[0] == 'antt':
            return self.run_antt(*words[1:])
        if rattle and words[0] == 'cp' and len(words) == 3:
            shutil.copyfile(self.top / 'rattle' / words[1], self.top / 'rattle' / words[2])
            return 0, ''
        if rattle and words[:2] == ['bazel', 'build'] and len(words) == 3:
            label = words[2].removeprefix('//')
            code, output = self.prove(self.top / 'rattle' / label, label)
            return code, '\n' + output   # Bazel says more before and after it.
        if rattle and words[:3] == ['python3', 'tests/repairs/check.py', '--try'] and len(words) == 5:
            return self.judge(self.top / 'rattle' / words[3], words[4])
        raise Wrong(f'this script doesn\'t know how to run `{line}`')


def run(copy, detail, body):
    m = re.fullmatch(r'(rattle )?exit (\d+)', detail)
    if not m:
        raise Wrong(f'`run: {detail}` should be `run: exit N`')
    if not body or not body[0].startswith('$ '):
        raise Wrong('the block starts with no command')
    steps = []
    for line in body:
        if line.startswith('$ '):
            steps.append((line[2:], []))
        else:
            steps[-1][1].append(line)
    for i, (line, shown) in enumerate(steps):
        wanted = int(m[2]) if i == len(steps) - 1 else 0
        code, output = copy.command(line, bool(m[1]))
        if code != wanted:
            raise Wrong(f'`{line}` exits with {code}, and the lesson says {wanted}:\n{output}')
        if line.startswith('bazel'):
            shown = ['…', *shown, '…']
        if wanted and not REASON.search('\n'.join(shown)):
            raise Wrong(f'`{line}` fails, but the lesson shows no reason')
        real = [l.rstrip() for l in output.rstrip('\n').split('\n')] if output.strip() else []
        if not matches([l.rstrip() for l in shown], real):
            raise Wrong(f'`{line}` prints something else than the lesson shows. It prints:\n{output}')


def change(copy, kind, name, body):
    file = copy.file(name)
    text = file.read_text()
    if kind == 'from':
        if '\n' + '\n'.join(body) + '\n' not in '\n' + text:
            raise Wrong(f'{name} doesn\'t have these lines at this point')
    elif kind == 'add':
        file.write_text(text + '\n'.join(body) + '\n')
    else:
        old, new = [l[1:] for l in body if l[:1] == '-'], [l[1:] for l in body if l[:1] == '+']
        if not old or body != ['-' + l for l in old] + ['+' + l for l in new]:
            raise Wrong('an edit has to be `-` lines and then `+` lines')
        lines = text.split('\n')
        places = [i for i in range(len(lines)) if lines[i:i + len(old)] == old]
        if len(places) != 1:
            raise Wrong(f'the `-` lines stand in {name} {len(places)} times, not once')
        lines[places[0]:places[0] + len(old)] = new
        file.write_text('\n'.join(lines))


def lesson(options, path):
    """Goes through one lesson. Returns the counts of what was done, and the lines that weren't checked."""
    done, unchecked, failures = {}, [], 0
    text = path.read_text()
    for target in re.findall(r'\]\(([^)#]+)', text):
        if '://' not in target and not (LEARN / target).exists():
            raise Wrong(f'the link to {target} leads nowhere')
    with Copy(options) as copy:
        for line, kind, detail, body in blocks(text):
            try:
                if kind == 'run':
                    run(copy, detail, body)
                    failures += not detail.endswith('exit 0')
                elif kind != 'not run':
                    change(copy, kind, detail, body)
                done[kind] = done.get(kind, 0) + 1
            except Unchecked:
                unchecked.append(line)
            except Wrong as e:
                raise Wrong(f'line {line}: {e}')
    if path.name != 'README.md':
        if not failures:
            raise Wrong('no command in this lesson fails, so it has no mistake to learn from')
        if '(solutions/' not in text:
            raise Wrong('this lesson has no exercise with a solution')
    return done, unchecked


def download():
    """Whether the small download in README.md has all of AnTT's library, parts of which are links to other folders."""
    m = re.search(r'^git sparse-checkout set (.+)$', (LEARN / 'README.md').read_text(), re.M)
    if not m:
        raise Wrong('README.md has no `git sparse-checkout set` line')
    folders = [(ROOT / name).resolve() for name in m[1].split()]
    for link in (ROOT / 'antt/lib').resolve().rglob('*'):
        if link.is_symlink() and not any(folder in link.resolve().parents for folder in folders):
            raise Wrong(f'{link.name} in antt/lib leads to {link.resolve()}, which isn\'t downloaded')


def verdict(copy, name):
    """AnTT's verdict on one file, which is stricter than the exit status: it tells axioms and limits apart."""
    code, output = copy.run_antt('report', name)
    try:
        return json.loads(output)['verdict']
    except (ValueError, KeyError):
        raise Wrong(f'`antt report {name}` ends with {code} and no report:\n{output[:2000]}')


def exercise(options, solution):
    name = solution.name
    start, solved = (LEARN / 'antt' / name).read_text().split('\n'), solution.read_text().split('\n')
    if len(start) != len(solved):
        raise Wrong('the solution has more or fewer lines than the exercise')
    for i, (a, b) in enumerate(zip(start, solved), 1):
        if a != b and not MAY_CHANGE.search(a):
            raise Wrong(f'the solution changes line {i}, which the exercise doesn\'t ask for')
    back = [a if '-- change me' in a else b for a, b in zip(start, solved)]
    with Copy(options) as copy:
        for what, lines, wanted in (('the exercise', start, 'rejected:user'), ('the solution', solved, 'accepted'),
                                    ('the solution with the old code put back', back, 'rejected:user')):
            if what.endswith('put back') and back == solved:
                continue
            (copy.antt / name).write_text('\n'.join(lines))
            found = verdict(copy, name)
            if found != wanted:
                raise Wrong(f'{what} is `{found}`, not `{wanted}`')


def contract(source):
    """What stands before the body of the one function in a Rattle file."""
    return source[:source.index('\n{\n')]


def rattle_exercise(options, name):
    with Copy(options) as copy:
        solutions = copy.top / 'docs/learn/solutions'
        if name in REPAIRS:
            home = copy.top / 'rattle/tests/repairs' / name
            for what, attempt, wanted in (('exercise', home / 'broken.rt', 1), ('solution', solutions / REPAIRS[name], 0)):
                code, output = copy.judge(attempt, name)
                if code != wanted or code and not output.startswith('refused'):
                    raise Wrong(f'the {what} gets this verdict:\n{output}')
            return
        crate, (start, solved) = copy.top / 'rattle/tests/learn' / name, CRATES[name]
        first = (crate / start['src/lib.rt']).read_text()
        if solved['src/lib.rt'] and contract(first) != contract((solutions / solved['src/lib.rt']).read_text()):
            raise Wrong('the solution changes the contract')
        for what, folder, files, wanted in (('exercise', crate, start, 1), ('solution', solutions, solved, 0)):
            for place, file in files.items():
                if file:
                    shutil.copyfile(folder / file, crate / place)
            code, output = copy.prove(crate, f'tests/learn/{name}')
            if code != wanted or code and not REASON.search(output):
                raise Wrong(f'the {what} gets this verdict:\n{output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--antt', default=shutil.which('antt'), metavar='FILE', help='the checker (default: antt on your path)')
    parser.add_argument('--rattle', metavar='PROGRAM', help='a program that proves a crate, in place of Bazel')
    parser.add_argument('--need-rattle', action='store_true', help='fail if a Rattle part could not be checked')
    parser.add_argument('lessons', nargs='*', metavar='LESSON', help='a file such as 1-promise.md (default: everything)')
    options = parser.parse_args()
    if not options.antt or not os.access(options.antt, os.X_OK):
        sys.exit(parser.error('antt is missing. README.md says how to get it, or name it with --antt'))
    options.antt = str(Path(options.antt).resolve())
    options.rattle = options.rattle and str(Path(options.rattle).resolve())
    options.bazel = not options.rattle and os.access(ROOT / 'rattle/build/rattle', os.X_OK) and bool(shutil.which('bazel'))
    lessons = [LEARN / Path(name).name for name in options.lessons] or [LEARN / 'README.md', *sorted(LEARN.glob('[0-9]*.md'))]
    print(subprocess.run([options.antt, '--version'], capture_output=True, text=True).stdout.strip())
    wrong, unchecked = 0, 0

    def report(title, work):
        nonlocal wrong, unchecked
        try:
            print(f'ok   {title}{work() or ""}')
        except Unchecked:
            unchecked += 1
            print(f'--   {title}: not checked, needs the Rattle compiler')
        except (Wrong, OSError) as e:
            wrong += 1
            print(f'BAD  {title}: {e}')
        sys.stdout.flush()

    def one(path):
        nonlocal unchecked
        done, left = lesson(options, path)
        unchecked += len(left)
        names = {'run': 'run', 'from': 'quoted', 'edit': 'edited', 'add': 'added', 'not run': 'shown only'}
        said = ', '.join(f'{done[k]} {v}' for k, v in names.items() if k in done)
        return f': {said}' + (f'. Not checked, needs the Rattle compiler: line {", ".join(map(str, left))}' if left else '')

    for path in lessons:
        report(path.name, lambda: one(path))
    if not options.lessons:
        report('the download in README.md', download)
        rattle_files = {*REPAIRS.values(), *(file for _, solved in CRATES.values() for file in solved.values())}
        for solution in sorted((LEARN / 'solutions').iterdir()):
            if solution.name not in rattle_files:
                report(f'exercise {solution.name}', lambda: exercise(options, solution))
        for name in [*CRATES, *REPAIRS]:
            report(f'exercise {name}, in Rattle', lambda: rattle_exercise(options, name))
    print(f'{wrong} wrong, {unchecked} not checked')
    sys.exit(bool(wrong or options.need_rattle and unchecked))


if __name__ == '__main__':
    main()
