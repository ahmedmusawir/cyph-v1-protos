#!/usr/bin/env python3
"""PROTO-EMAIL worker, command line. See scripts/pem/worker.py.
Every invocation runs the database guard (scripts/pem/db.py) before any work."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pem.worker import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
