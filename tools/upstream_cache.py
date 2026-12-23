"""Keep a full bare clone of each external upstream in the clone's Git common directory.
Python 3.9+, standard library only.

The Upstream cache is shared by every worktree of the clone, never tracked, and safe to delete:
the next fetch rebuilds it. Upstream content is only ever read as Git objects; nothing is
checked out or run. Fetches take a lock per upstream, so sessions sharing the clone wait for
each other instead of corrupting a clone; `lock` also guards other shared files.
"""

import contextlib
from pathlib import Path
import re
import shutil
import sys
import time

import repo

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl


HEAD = "refs/upstream/head"  # The remote's HEAD at the last fetch.
PINNED = "refs/upstream/pinned/"  # Keeps fetched baselines and pins safe from pruning and garbage collection.
# An unattended check must fail rather than wait for a credential prompt, as for a deleted repository.
NO_PROMPT = ("-c", "credential.interactive=false")
LOCK_WAIT = 600  # Seconds to wait for another session's fetch.


def directory(root):
    """The cache directory, beside the Check record in Git's common directory."""
    common = Path(repo.git(root, "rev-parse", "--git-common-dir").strip())
    return (common if common.is_absolute() else Path(root) / common) / "upstream-cache"


class Cache:
    """Full bare clones of external upstreams under `cache_directory`, usually `directory(root)`, fetched
    on demand.

    `tree(url, commit)` returns a repo.CommitTree, fetching the commit when the cache lacks it;
    `fetch(url, commits)` brings the clone up to date, also fetching `commits` by SHA, and returns
    the remote HEAD's commit. Every commit asked for is kept under PINNED, so pruning a deleted
    branch or garbage collection never loses a documented baseline or pin. Errors raise ValueError
    naming the upstream. Close the cache, or use it as a context manager, to end the Git processes
    its trees share.
    """

    def __init__(self, cache_directory):
        self.directory = Path(cache_directory)
        self._objects = {}
        self._trees = {}

    def path(self, url):
        """The clone for `url`: a short, readable name, since Windows limits path length."""
        match = re.fullmatch(
            r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+)", url
        )
        if not match:
            raise ValueError("not a GitHub repository URL: " + url)
        return self.directory / "{}--{}".format(*match.groups()).lower()

    def fetch(self, url, commits=()):
        """Clone or update `url`, also fetching `commits` by SHA, and return the remote HEAD's commit."""
        path = self.path(url)
        try:
            with self._lock(path):
                if not (path / "HEAD").is_file():
                    if path.exists():
                        shutil.rmtree(
                            str(path)
                        )  # A clone interrupted before it finished.
                    _git(
                        self.directory,
                        *NO_PROMPT,
                        "clone",
                        "--bare",
                        "--quiet",
                        url,
                        path.name,
                    )
                # Pruning drops branches upstream deleted, which could otherwise block a new branch of
                # the same name; PINNED refs lie outside these refspecs, so pruning keeps them.
                _git(
                    path,
                    *NO_PROMPT,
                    "fetch",
                    "--quiet",
                    "--prune",
                    "--force",
                    "origin",
                    "+HEAD:" + HEAD,
                    "+refs/heads/*:refs/heads/*",
                    "+refs/tags/*:refs/tags/*",
                )
                self._pin(path, commits)
        except ValueError as error:
            raise ValueError("cannot fetch {}: {}".format(url, error)) from error
        return _git(path, "rev-parse", "--verify", HEAD + "^{commit}").strip()

    def tree(self, url, commit):
        """Return the upstream tree at the full commit SHA `commit`, cloning the upstream or fetching the
        commit if the cache lacks it, and pinning the commit either way."""
        if (url, commit) not in self._trees:
            path = self.path(url)
            if not (path / "HEAD").is_file():
                self.fetch(url, [commit])
            else:
                try:
                    with self._lock(path):
                        self._pin(path, [commit])
                except ValueError as error:
                    raise ValueError(
                        "cannot fetch {} from {}: {}".format(commit, url, error)
                    ) from error
            if url not in self._objects:
                self._objects[url] = repo.Objects(path)
            try:
                self._trees[url, commit] = repo.CommitTree(
                    path, commit, self._objects[url]
                )
            except ValueError as error:
                raise ValueError(
                    "commit {} is not in {}".format(commit, url)
                ) from error
        return self._trees[url, commit]

    def _pin(self, path, commits):
        """Fetch any of the full SHAs `commits` the clone lacks, then keep them all under PINNED."""
        if not (path / "HEAD").is_file():
            raise ValueError("no clone at {}; fetch it first".format(path))
        commits = sorted(set(commits))
        missing = self._missing(path, commits)
        if missing:
            _git(path, *NO_PROMPT, "fetch", "--quiet", "origin", *missing)
        if commits:
            _git(
                path,
                "update-ref",
                "--stdin",
                input="".join(
                    "update {}{} {}\n".format(PINNED, sha, sha) for sha in commits
                ),
            )

    def head(self, url):
        """Return the remote HEAD's commit at the last fetch of `url`, or None before any fetch."""
        try:
            return self.resolve(url, HEAD)
        except ValueError:
            return None

    def resolve(self, url, ref):
        """Return the full commit SHA that `ref` names in the clone of `url`."""
        try:
            return _git(
                self.path(url),
                "rev-parse",
                "--verify",
                "--end-of-options",
                ref + "^{commit}",
            ).strip()
        except ValueError as error:
            raise ValueError("{} is not a commit in {}".format(ref, url)) from error

    def history(self, url, last_check=None):
        """Return the History of the clone of `url`, marking commits after `last_check`, a full SHA or None."""
        return History(self.path(url), last_check)

    @staticmethod
    def _missing(path, shas):
        """Return the SHAs the clone at `path` has no commit for, asking Git once."""
        if not (path / "HEAD").is_file():
            return list(shas)
        listed = _git(
            path,
            "cat-file",
            "--batch-check",
            input="".join(sha + "^{commit}\n" for sha in shas),
        )
        return [
            sha
            for sha, line in zip(shas, listed.splitlines())
            if line.split()[-1] == "missing"
        ]

    def _lock(self, path):
        self.directory.mkdir(parents=True, exist_ok=True)
        return lock(path)

    def close(self):
        for objects in self._objects.values():
            objects.close()
        self._objects.clear()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


@contextlib.contextmanager
def lock(path):
    """Hold an exclusive lock on `path` + ".lock" while the block runs, waiting up to LOCK_WAIT seconds
    for another session; the operating system releases it if the process dies."""
    with open(str(path) + ".lock", "a+") as handle:
        deadline = time.monotonic() + LOCK_WAIT
        while True:
            try:
                if sys.platform == "win32":
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise ValueError(
                        "another session has held {} for over {} seconds".format(
                            Path(path).name, LOCK_WAIT
                        )
                    )
                time.sleep(1)
        try:
            yield
        finally:
            if sys.platform == "win32":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            # flock is released when the handle closes.


class History:
    """Commit history in one cached clone, for upstream_changes."""

    def __init__(self, path, last_check):
        self.path, self.last_check = path, last_check

    def commits(self, base, target, path):
        """Return [(sha, full message)] for the commits after `base` up to `target` that touched `path`,
        newest first."""
        listed = _git(
            self.path,
            "log",
            "-z",
            "--format=%H%n%B",
            "{}..{}".format(base, target),
            "--",
            path,
            errors="replace",
        )  # Messages are text for review; an odd byte must not fail the check.
        commits = []
        for entry in listed.split("\0"):
            sha, _, message = entry.strip("\n").partition("\n")
            if sha:
                commits.append((sha, message.strip()))
        return commits

    def new_since_last_check(self, target):
        """Return the commits after the last check up to `target`, or None when there was no check or
        its commit is gone or not an ancestor of `target`."""
        if not self.last_check:
            return None
        try:
            _git(self.path, "merge-base", "--is-ancestor", self.last_check, target)
        except ValueError:
            return None
        return set(
            _git(
                self.path, "rev-list", "{}..{}".format(self.last_check, target)
            ).split()
        )


def _git(path, *args, **options):
    """Run Git in the cache with paths taken literally; `options` go to repo.git."""
    return repo.git(path, "--literal-pathspecs", *args, **options)
