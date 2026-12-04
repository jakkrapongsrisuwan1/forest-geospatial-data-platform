"""
Lightweight performance benchmarking utility (Runtime & Peak RAM).
"""
import time
import tracemalloc
from contextlib import contextmanager
from typing import Dict, Any


@contextmanager
def track_performance(stage_name: str, metrics_store: Dict[str, Any]):
    """Context manager to measure elapsed time (seconds) and peak memory (MB)."""
    tracemalloc.start()
    start_time = time.perf_counter()
    try:
        yield
    finally:
        elapsed_sec = time.perf_counter() - start_time
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        metrics_store[stage_name] = {
            "runtime_sec": round(elapsed_sec, 4),
            "peak_ram_mb": round(peak_bytes / (1024 * 1024), 2),
        }
