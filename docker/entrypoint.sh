#!/bin/sh
# First start: create the Git repository and the Sumatra project. Later: just run.
set -e

if [ ! -e .git ]; then
    git init --quiet --initial-branch=master
    git config core.fileMode false
    git add .
    git commit --quiet -m "Initial commit"
    echo "Created Git repository."
fi
# Windows folders show every file as executable, which Git would report as a change.
git config core.fileMode false

if [ ! -f .smt/project ]; then
    # --addlabel cmdline: each run gets its own Data/<label>/ folder.
    # --on-changed error: refuse to run while tracked files have uncommitted changes.
    smt init --main src/render.py --executable /usr/local/bin/python \
        --datapath ./Data --addlabel cmdline --on-changed error attractor-studio
fi

exec "$@"
