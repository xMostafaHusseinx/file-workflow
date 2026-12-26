# File Workflow

A command-line tool that automates four routine file jobs: sorting a messy folder, making incremental
backups, checking that a backup is still intact, and deleting old files. It is written in Python with
no third-party packages, ships as a Docker image, and has tests that run automatically on GitHub.

## Commands

```
python cli.py organize <folder> [--apply]
python cli.py backup <source> <destination>
python cli.py verify <destination>
python cli.py clean <folder> --older-than <days> [--pattern "*.log"] [--apply]
```

- **organize** moves the files in a folder into `Images`, `Documents`, `Code`, `Archives`, `Audio`,
  `Video` or `Other`. If a name is already taken it adds `_1`, `_2` and so on, so nothing is overwritten.
- **backup** copies files to `<destination>/files` and records a SHA-256 checksum for each in
  `manifest.json`. On later runs, only new or changed files are copied.
- **verify** recomputes the checksums and reports files that are missing or no longer match
  (exit code 1 if anything is wrong, so a script can react).
- **clean** finds files not modified for more than N days, optionally only those matching a pattern.

### Safety

`organize` and `clean` show a **preview by default** and change nothing until you add `--apply`. The
tool refuses to run on a filesystem root, ignores hidden files and symbolic links, and refuses to
back up a folder into itself.

## Try it safely

```
mkdir sandbox
:: put a few mixed files in it, then:
python cli.py organize sandbox
python cli.py organize sandbox --apply
python cli.py backup sandbox backup_out
python cli.py verify backup_out
```

## Tests

```
python -m unittest discover -s tests
```

13 tests cover sorting, name collisions, incremental backup, tamper and missing-file detection,
age and pattern matching, and the safety checks. They use temporary folders and never touch real files.

## Docker

```
docker build -t file-workflow .
docker run --rm -v "${PWD}/sandbox:/data" file-workflow organize /data
```

The first line builds the image; the second mounts your `sandbox` folder into the container as
`/data` and runs the tool on it. (In PowerShell use `${PWD}`; in Command Prompt use `%cd%`.)

## Continuous integration

`.github/workflows/ci.yml` runs on every push and pull request. One job runs the tests on Python 3.10
and 3.12; a second job builds the Docker image and runs it. A green check on the repository means
both passed.

## Limitations

- `organize` is not recursive, so it only sorts files directly inside the folder.
- `backup` never deletes files from the backup when you delete them from the source (by design, so a
  mistake in the source cannot erase your backup).
- Modification times are used by `clean`; copying a file can reset them.
- Checksums detect accidental damage and tampering inside the backup folder, but a backup stored on the same
  disk as the original is not protection against that disk failing.
