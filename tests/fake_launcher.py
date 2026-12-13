#!/usr/bin/env python3
"""Run the fake program a test installed: the Python source that sits beside the name this was started under.

install_fake links each fake's name to this one file. macOS checks an executable the first time it is started,
one executable at a time for the whole machine, so a new executable for every test made every test wait in that
queue. This file is checked once, however many fakes link to it.
"""
import os
import runpy
import sys

program = sys.argv[0] + '.py'
sys.path[0] = os.path.dirname(program)
runpy.run_path(program, run_name='__main__')
