#!/usr/bin/env python3
# Copyright 2026 Rattle contributors
# SPDX-License-Identifier: Apache-2.0
"""Shows that check.py can fail: spoils the course in one place at a time, and expects check.py to say so.

  python3 docs/learn/check_test.py [--antt FILE]

It needs AnTT and no Rattle compiler, and it works on a copy.
"""
import argparse, os, shutil, subprocess, sys, tempfile
from pathlib import Path

LEARN = Path(__file__).resolve().parent
ROOT = LEARN.parents[1]
# What is spoiled: the file, a line's old and new text, and what check.py has to say.
CASES = [
    ('a number in shown output', '1-promise.md', 'the goal fails, at `n` = 0, …', 'the goal fails, at `n` = 7, …', 'prints something else'),
    ('a count in shown output', '2-first-proof.md', '3 declaration(s) admitted', '4 declaration(s) admitted', 'prints something else'),
    ('the kind of an error', '4-induction.md', 'NotStructural: in', 'TypeMismatch: in', 'prints something else'),
    ('a mistake that is no mistake', '2-first-proof.md', '+next yellow = green', '+next yellow = red', 'exits with 0, and the lesson says 1'),
    ('a repair that repairs nothing', '1-promise.md', '+pages n = (n + 9) / 10', '+pages n = (n + 10) / 10', 'exits with 1, and the lesson says 0'),
    ('a quote that the file does not have', '4-induction.md', 'empty_first ys = refl', 'empty_first ys = omega', "doesn't have these lines"),
    ('a failure without its reason', '1-promise.md', 'pages.antt:35:19: TacticRefused:', '…', 'shows no reason'),
    ('a block that is not checked', '3-goals.md', '<!-- edit: goals.antt -->', '', 'no comment says what this block is'),
    ('a link to nowhere', '3-goals.md', '(4-induction.md)', '(4-inductoin.md)', 'leads nowhere'),
    ('a download without part of the library', 'README.md', 'antt/lib antt/third_party', 'antt/lib', "isn't downloaded"),
    ('an exercise that is solved already', 'antt/min.antt', 'min x y = x ', 'min x y = cond (ltb x y) x y ', 'the exercise is `accepted`'),
    ('a solution with a hole', 'solutions/compass.antt', 'right_then_left west = refl', 'right_then_left west = ?', 'the solution is `rejected:user`'),
    ('a solution that changes the promise', 'solutions/fare.antt', '65 ≤ age → fare age ≡ 2', '66 ≤ age → fare age ≡ 2', "which the exercise doesn't ask for"),
    ('a solution with too weak a promise', 'solutions/fair.antt', 'third n ≤ first n + 2', 'third n ≤ first n + n', 'with the old code put back is `accepted`'),
    ('a library file that changed', 'antt/lights.antt', 'next red = green', 'next red = yellow', "doesn't have these lines"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--antt', default=shutil.which('antt'), metavar='FILE')
    antt = parser.parse_args().antt
    if not antt:
        parser.error('antt is missing')
    antt, missed = str(Path(antt).resolve()), 0
    for what, name, old, new, wanted in [('nothing', 'README.md', '# ', '# ', '')] + CASES:
        with tempfile.TemporaryDirectory(prefix='learn-') as top:
            learn = Path(top) / 'docs/learn'
            shutil.copytree(LEARN, learn)
            for part in ('antt', 'rattle'):
                (Path(top) / part).symlink_to(ROOT / part)
            for file in ('README.md', 'LICENSE'):
                shutil.copyfile(ROOT / file, Path(top) / file)
            text = (learn / name).read_text()
            if old not in text:
                sys.exit(f'{name} has no {old!r}, so this test needs an update')
            (learn / name).write_text(text.replace(old, new, 1))
            # Without a compiler, whatever this machine has.
            only = [name] if name[0].isdigit() and wanted else []
            p = subprocess.run([sys.executable, learn / 'check.py', '--antt', antt, *only], capture_output=True, text=True,
                               env={**os.environ, 'PATH': '/usr/bin:/bin'})
            bad = [line for line in p.stdout.splitlines() if line.startswith('BAD')]
            ok = p.returncode == 1 and any(wanted in line for line in bad) if wanted else p.returncode == 0 and not bad
            missed += not ok
            print(f"{'ok ' if ok else 'BAD'} {what}: {bad[0] if bad else 'nothing wrong'}")
            sys.stdout.flush()
    print(f'{len(CASES) + 1 - missed} of {len(CASES) + 1} as wanted')
    sys.exit(bool(missed))


if __name__ == '__main__':
    main()
