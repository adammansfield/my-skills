"""Exercise the Upstream cache's naming and locking in-process; fetching is covered end to end in
test_upstream_snapshots."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
import unittest.mock


SPEC = importlib.util.spec_from_file_location("upstream_cache", Path(__file__).with_name("upstream_cache.py"))
upstream_cache = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(upstream_cache)

MATT = "https://github.com/mattpocock/skills"


class Cache(unittest.TestCase):
    def test_each_upstream_gets_a_short_lowercase_folder(self):
        cache = upstream_cache.Cache(Path("cache"))
        self.assertEqual(cache.path("https://github.com/MattPocock/skills"), Path("cache") / "mattpocock--skills")
        self.assertEqual(cache.path("https://github.com/cursor/plugins"), Path("cache") / "cursor--plugins")
        for url in ("https://example.com/a/b", "https://github.com/a", "https://github.com/a/b/../c"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                cache.path(url)

    def test_a_second_fetch_of_one_upstream_waits_for_the_first(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = upstream_cache.Cache(Path(directory))
            with unittest.mock.patch.object(upstream_cache, "LOCK_WAIT", 0):
                with cache._lock(cache.path(MATT)):
                    with self.assertRaisesRegex(ValueError, "another session"):
                        with cache._lock(cache.path(MATT)):
                            pass
                    with cache._lock(cache.path("https://github.com/cursor/plugins")):
                        pass  # Other upstreams are not blocked.
                with cache._lock(cache.path(MATT)):
                    pass  # Released.


if __name__ == "__main__":
    unittest.main()
