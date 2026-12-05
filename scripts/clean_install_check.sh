#!/bin/bash
# Clean-install check.
#
#   scripts/clean_install_check.sh [source]  [port]
#
# `source` is a git URL or a local repository path. It defaults to this
# repository. The script clones it into a new temporary directory, creates a
# new virtual environment, installs only requirements.txt, then runs
# `manage.py check`, the full test suite and a live server, and requests the
# pages with curl. It never touches the source repository.
#
# It tests committed content only: a clone does not include uncommitted or
# ignored files, which is exactly what a reviewer would receive.
#
# Exit status is 0 only if every step succeeded. Needs network access for pip.

set -u

SRC="${1:-$(cd "$(dirname "$0")/.." && pwd)}"
PORT="${2:-8765}"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/cleaninstall.XXXXXX")"
FAIL=0
SERVER=""

fail() { echo "FAIL: $1"; FAIL=1; }
cleanup() { [ -n "$SERVER" ] && kill "$SERVER" 2>/dev/null; }
trap cleanup EXIT

echo "work directory: $WORK"
git clone -q "$SRC" "$WORK/repo" || { echo "FAIL: could not clone $SRC"; exit 1; }
cd "$WORK/repo" || exit 1
echo "cloned commit: $(git rev-parse --short HEAD), $(git ls-files | wc -l | tr -d ' ') tracked files"

# Make sure nothing from the developer's shell leaks into the run.
unset DJANGO_SECRET_KEY DJANGO_DEBUG DJANGO_ALLOWED_HOSTS VIRTUAL_ENV PYTHONPATH

python3 -m venv "$WORK/venv" || { echo "FAIL: could not create a virtual environment"; exit 1; }
PY="$WORK/venv/bin/python"
echo "python: $($PY --version 2>&1)"

"$WORK/venv/bin/pip" install --quiet --disable-pip-version-check -r requirements.txt \
  || fail "pip install -r requirements.txt"
echo "installed: $("$WORK/venv/bin/pip" list --disable-pip-version-check 2>/dev/null \
  | grep -i -E '^(django|asgiref|sqlparse|tzdata) ' | awk '{print $1" "$2}' | paste -sd, -)"

"$PY" manage.py check >"$WORK/check.log" 2>&1 || fail "manage.py check"
tail -1 "$WORK/check.log"

"$PY" manage.py test >"$WORK/test.log" 2>&1 || fail "manage.py test"
grep -E '^(Ran |OK|FAILED)' "$WORK/test.log" | paste -sd' ' -

"$PY" manage.py runserver "127.0.0.1:$PORT" --noreload >"$WORK/server.log" 2>&1 &
SERVER=$!
for _ in $(seq 1 30); do
  curl -s -o /dev/null "http://127.0.0.1:$PORT/" && break
  sleep 0.4
done

expect() { # path, expected status, optional text that must appear
  local code
  code=$(curl -s -o "$WORK/body.html" -w '%{http_code}' "http://127.0.0.1:$PORT$1")
  local note=""
  if [ "$code" != "$2" ]; then fail "GET $1 returned $code, expected $2"; fi
  if grep -q Traceback "$WORK/body.html"; then fail "GET $1 shows a traceback"; fi
  if [ -n "${3:-}" ] && ! grep -q -F "$3" "$WORK/body.html"; then fail "GET $1 is missing '$3'"; fi
  [ -n "${3:-}" ] && note=" (contains '$3')"
  echo "GET $1 -> $code$note"
}

expect "/" 200
expect "/?action=load" 200 "541,514.42"
expect "/immigration/" 200
expect "/immigration/?action=load" 200 "6,571.50"
expect "/does-not-exist/" 404

echo "secret key file created and ignored by git: $(git status --porcelain --ignored | grep -c '^!! .local_secret_key')"
if [ -n "$(git status --porcelain)" ]; then fail "the run left changes in the working tree"; fi

if [ "$FAIL" -eq 0 ]; then echo "RESULT: PASS"; else echo "RESULT: FAIL"; fi
exit "$FAIL"
