# EXPLAIN.md: how this project works, in plain English

## The idea in one sentence

Four small helpers for chores you would otherwise do by hand (tidy a folder, back it up, check the
backup, delete old junk), made safe and repeatable, then packaged so they run the same way anywhere.

## The four jobs

- **organize** (`organize.py`). Looks at each file's extension (`.png`, `.pdf`...), decides a category
  from a lookup table, and plans a move into a sub-folder. Planning and doing are separate functions,
  which is what makes the preview mode possible: `plan_organize` returns a list of moves; `apply_moves`
  carries them out only if you pass `--apply`.
- **backup** (`backup.py`). For each file it computes a checksum: a short fingerprint produced from the
  file's contents (SHA-256), where changing even one byte gives a completely different fingerprint.
  The fingerprints from the last run are stored in `manifest.json`. Next time, a file whose
  fingerprint hasn't changed is skipped, so you only copy what's new.
- **verify** (`backup.py`). Recomputes fingerprints of the backed-up copies and compares them with the
  manifest. A mismatch means the copy was damaged or edited; a missing file means it was deleted.
- **clean** (`clean.py`). Compares each file's last-modified time with a cutoff date (today minus N days).

`cli.py` is the front door. It reads what you typed (`argparse`), checks the folder is safe to use, and
calls the right function.

## Why preview-first?

A tool that moves or deletes files can do real damage with one typo. Showing what it *would* do, and
requiring `--apply` to go ahead, means you can look before it acts.

## Docker, in plain English

A Docker image is a sealed package containing the program and the exact Python it needs, so it runs
the same on your laptop, a teammate's laptop or a server. The `Dockerfile` is the recipe: start from
a small Python image, copy in the four files, run as a normal user, and make `cli.py` the program that
starts. `-v` ("volume") lets the container see one of your folders.

## GitHub Actions (continuous integration), in plain English

`ci.yml` tells GitHub: every time someone pushes code, start a fresh machine, install Python, run
all the tests, then build the Docker image. If anything fails you see a red mark. This catches
mistakes before they reach anyone else, and it proves the tests pass on a machine other than yours.

## Files

- `cli.py`: commands and safety checks.
- `organize.py`, `backup.py`, `clean.py`: one job each.
- `tests/test_workflow.py`: 13 automatic tests using temporary folders.
- `Dockerfile`, `.dockerignore`: the container recipe.
- `.github/workflows/ci.yml`: the automatic test and build pipeline.

## Things to be able to say in an interview

- **Why checksums instead of comparing dates?** Dates can change without the content changing (or the
  reverse). A checksum depends only on the content.
- **Why does backup refuse a destination inside the source?** Otherwise it would copy its own output
  forever.
- **Why use temporary folders in the tests?** Tests that touch real files are dangerous and
  unrepeatable. Temporary folders are created and deleted each run.
- **What is continuous integration and why use it?** Automatically running tests on every change so
  problems are found immediately and everyone can see the result.
- **What would you add next?** Recursive organizing, a restore command, scheduling it to run daily.
- **What is untested here?** I wrote the Docker setup but could not build the image in my build
  environment; the GitHub Actions job is what verifies it.

## Try this to understand it

1. Make a `sandbox` folder with a few different files and run `organize` without `--apply`, then with it.
2. Run `backup`, open `backup_out/manifest.json`, and look at the fingerprints.
3. Change one backed-up file in `backup_out/files`, then run `verify` and see it flagged.
4. Run the tests, then break a function on purpose and see which tests catch it.
