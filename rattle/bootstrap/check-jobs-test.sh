#!/bin/bash
# Copyright 2026 Rattle contributors
# SPDX-License-Identifier: Apache-2.0

# Fails if compile or optimize in steps.sh misses a failed job, or stops without one, whatever `wait` reports.
# Linux can give a finished job's process ID to a later child, so `wait` can report 127 or that child's exit code.

set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$(dirname "$0")/steps.sh" "$tmp"
cd "$tmp"
mkdir bazel stage marks
echo '"-Cexample"' > bazel/rust.bzl
export TMPDIR=$tmp/marks

cat > run.sh <<'RUN'
set -euo pipefail
source ./steps.sh
crates() { printf '%s\n' first second third fourth; }
nproc() { echo 2; }

# job CRATE STEP: a failing one leaves files, as a hostile compiler might.
job() {
  if [ "$1.$2" = "$failing" ]; then
    touch "$folder"/{"$1","$1.$2","$1.object","$1.interface"}
    # Only a job in the background has a shell of its own.
    if [ "$how" = signal ] && [ "$2" != codegen-interface ]; then kill -KILL $BASHPID; fi
    false
  fi
  echo "$1.$2" >> "$folder/done"
}
source_step() {
  # Some are still running when another fails.
  [ "$4" != object ] || sleep 0.02
  job "$3" "$4"
}
optimize_crate() { job "$3" object; }

# The job has always ended when this returns, as it has when its ID is used again.
wait() {
  local status=0
  builtin wait "$@" || status=$?
  [ $# -gt 0 ] || return 0
  case $reports in
    truth) return $status ;;
    success) return 0 ;;
    unknown) return 127 ;;
  esac
}

folder=stage
"$@"
echo went on >> stage/done
RUN

fail() {
  cat log >&2
  echo "error: $*, where '$failing' fails by $how and wait reports $reports" >&2
  exit 1
}

# check COUNT COMMAND..: how many jobs there are if none fails.
check() {
  local count=$1 status=0
  shift
  rm -rf stage
  mkdir stage
  bash run.sh "$@" > log 2>&1 || status=$?
  if [ "$failing" ]; then
    [ $status != 0 ] && ! grep -qsx 'went on' stage/done || fail "$1 went on"
    [ "${failing#*.}" = codegen-interface ] || grep -qx "error: the job $failing failed" log || fail "$1 doesn't name the job"
  else
    [ $status = 0 ] || fail "$1 stopped with $status"
    [ "$(grep -vxc 'went on' stage/done)" = "$count" ] || fail "$1 left out a job"
  fi
  [ ! "$(ls marks)" ] || fail "$1 left its files"
}

export failing how reports
for reports in truth success unknown; do
  for how in status signal; do
    for failing in '' {first,third,fourth}.{object,interface,codegen-interface}; do
      check 12 compile compiler stage program
    done
    for failing in '' {first,third,fourth}.{bodies,object}; do
      check 16 optimize compiler stage
    done
  done
done
echo "The bootstrap's jobs passed with simulated steps."
