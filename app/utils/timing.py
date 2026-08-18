import time
from contextlib import contextmanager


@contextmanager
def timer():
    """Usage: with timer() as t: ... ; t.elapsed -> seconds (float)"""
    class _T:
        elapsed: float = 0.0

    t = _T()
    start = time.perf_counter()
    try:
        yield t
    finally:
        t.elapsed = time.perf_counter() - start
