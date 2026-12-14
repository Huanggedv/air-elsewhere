#!/bin/zsh
cd -- "${0:A:h}" || exit 1
typeset -U path
path=(/usr/local/bin /opt/homebrew/bin /Library/Frameworks/Python.framework/Versions/Current/bin $path)
if ! python3 -c 'import sys; sys.exit(sys.version_info.major != 3)' >/dev/null; then
  print -u2 'Python 3 is required. Install it from https://www.python.org/downloads/ and reopen this file.'
  exit 1
fi
exec /usr/bin/caffeinate -i "$(command -v python3)" serve.py
