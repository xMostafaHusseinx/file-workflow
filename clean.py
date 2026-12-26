"""Find (and optionally delete) old files."""

import fnmatch
import os
import time

SECONDS_PER_DAY = 86400


def find_old_files(folder, older_than_days, pattern="*", now=None):
    """Return paths of files under folder not modified for more than older_than_days
    and whose name matches the pattern (for example *.log)."""

    if older_than_days < 0:
        raise ValueError("older_than_days must not be negative")

    cutoff = (now if now is not None else time.time()) - older_than_days * SECONDS_PER_DAY
    found = []

    for root, _, files in os.walk(folder):
        for name in sorted(files):
            path = os.path.join(root, name)

            if os.path.islink(path) or not fnmatch.fnmatch(name, pattern):
                continue
            if os.path.getmtime(path) < cutoff:
                found.append(path)

    return found


def delete_files(paths):
    for path in paths:
        os.remove(path)
