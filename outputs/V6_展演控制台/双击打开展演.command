#!/bin/zsh
cd -- "${0:A:h}" || exit 1
exec /usr/bin/caffeinate -i /usr/bin/python3 serve.py
