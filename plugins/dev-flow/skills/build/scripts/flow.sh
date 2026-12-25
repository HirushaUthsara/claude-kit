#!/bin/sh
# Run one of the scripts next to this file with Python 3: python3 where it is real, else python
# (on Windows, python3 is often only the Microsoft Store shortcut). Usage: sh flow.sh flow.py <args>
py=$(command -v python3 2>/dev/null)
case "$py" in ""|*WindowsApps*) py=python ;; esac
dir=$(dirname "$0")
script=$1
shift
exec "$py" -I -S "$dir/$script" "$@"
