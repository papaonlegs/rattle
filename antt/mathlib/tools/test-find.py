# SPDX-License-Identifier: Apache-2.0
"""Check how find.py counts processors. No AnTT build is needed."""

import os
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

FIND = Path(__file__).resolve().with_name("find.py")


def processors(**replaced):
    """What find.py counts, with these functions of os replaced, or removed if None."""
    with patch.dict(vars(os), replaced):
        for name in (name for name, there in replaced.items() if there is None):
            delattr(os, name)
        return runpy.run_path(str(FIND))["processors"]()


class Processors(unittest.TestCase):
    def test_only_those_allowed(self):
        self.assertEqual(
            processors(sched_getaffinity=lambda _: {1, 4, 6}, cpu_count=lambda: 8), 3
        )

    def test_all_where_python_cannot_tell(self):
        self.assertEqual(processors(sched_getaffinity=None, cpu_count=lambda: 8), 8)


if __name__ == "__main__":
    unittest.main()
