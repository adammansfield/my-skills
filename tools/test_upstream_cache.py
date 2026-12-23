# pyright: standard
"""Exercise the Upstream cache's naming and locking in-process; fetching is covered end
to end in test_upstream_snapshots."""

import importlib.machinery
import importlib.util
import tempfile
import unittest
import unittest.mock
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "upstream_cache", Path(__file__).with_name("upstream_cache.py")
)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load upstream_cache.py")
upstream_cache = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(upstream_cache)

MATT = "https://github.com/mattpocock/skills"


class Cache(unittest.TestCase):
    def test_each_upstream_gets_a_short_lowercase_folder(self):
        cache = upstream_cache.Cache(Path("cache"))
        self.assertEqual(
            cache.path("https://github.com/MattPocock/skills"),
            Path("cache") / "mattpocock--skills",
        )
        self.assertEqual(
            cache.path("https://github.com/cursor/plugins"),
            Path("cache") / "cursor--plugins",
        )
        for url in (
            "https://example.com/a/b",
            "https://github.com/a",
            "https://github.com/a/b/../c",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                cache.path(url)

    def test_a_second_lock_on_one_file_waits_for_the_first(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "first", Path(directory) / "second"
            with unittest.mock.patch.object(upstream_cache, "LOCK_WAIT", 0):
                with upstream_cache.lock(first):
                    with (
                        self.assertRaisesRegex(ValueError, "another session"),
                        upstream_cache.lock(first),
                    ):
                        pass
                    with upstream_cache.lock(second):
                        pass  # Other files are not blocked.
                with upstream_cache.lock(first):
                    pass  # Released.


if __name__ == "__main__":
    unittest.main()
