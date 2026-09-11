"""
hrms.performance.data_structures
==================================

A practical (runnable) comparison of list / tuple / set / dict /
generator performance and memory characteristics, plus generator-based
versions of common large-data HRMS operations (payroll batch
processing, attendance log scanning, report exports).

Run this module directly to print a small benchmark:

    python -m hrms.performance.data_structures
"""
from __future__ import annotations

import sys
import time
from typing import Dict, Generator, Iterable, Iterator, List, Set, Tuple


# ---------------------------------------------------------------------------
# Conceptual comparison (see PYTHON_ADVANCED_REFACTORING.md for the table)
# ---------------------------------------------------------------------------
#
# list        - ordered, mutable, allows duplicates.
#               Use for: ordered collections you'll index/slice/sort/mutate.
#               Membership test (`in`) is O(n).
#
# tuple       - ordered, IMMUTABLE, allows duplicates.
#               Use for: fixed-size records, dict keys, function return
#               values that shouldn't be mutated by the caller.
#               Slightly less memory + faster to construct than a list.
#
# set         - unordered, mutable, NO duplicates, elements must be hashable.
#               Use for: fast membership testing (O(1) average) and set
#               algebra (union/intersection/difference) -- e.g. "which
#               employee IDs are in both the payroll batch and the
#               active-employee set".
#
# dict        - unordered (insertion-ordered since 3.7), mutable, unique keys.
#               Use for: O(1) average lookups by a natural key (employee_id
#               -> employee record) instead of scanning a list.
#
# generator   - lazy, single-pass, produces one item at a time.
#               Use for: large/streamed datasets (e.g. iterating millions
#               of attendance rows) where holding the whole thing in
#               memory at once is wasteful or impossible.
#
# ---------------------------------------------------------------------------


def benchmark_membership_test(n: int = 200_000) -> Dict[str, float]:
    """
    Compare membership-test (`in`) performance: list vs set, for
    looking up whether an employee_id is in a "currently on leave" pool
    -- a very common HRMS check (e.g. before allowing clock-in).
    """
    ids_list: List[int] = list(range(n))
    ids_set: Set[int] = set(ids_list)
    probe = n - 1  # worst case for the list: last element

    start = time.perf_counter()
    _ = probe in ids_list
    list_time = time.perf_counter() - start

    start = time.perf_counter()
    _ = probe in ids_set
    set_time = time.perf_counter() - start

    return {"list_seconds": list_time, "set_seconds": set_time}


def benchmark_lookup_by_key(n: int = 200_000) -> Dict[str, float]:
    """
    Compare "find employee by id" performance: scanning a list of
    tuples vs a dict keyed by employee_id.
    """
    records: List[Tuple[int, str]] = [(i, f"Employee {i}") for i in range(n)]
    index: Dict[int, str] = dict(records)
    target = n - 1

    start = time.perf_counter()
    _ = next(name for eid, name in records if eid == target)
    list_scan_time = time.perf_counter() - start

    start = time.perf_counter()
    _ = index[target]
    dict_lookup_time = time.perf_counter() - start

    return {"list_scan_seconds": list_scan_time, "dict_lookup_seconds": dict_lookup_time}


def compare_memory_footprint(n: int = 100_000) -> Dict[str, int]:
    """Compare the in-memory size (bytes) of equivalent list/tuple/set/dict."""
    data_list = list(range(n))
    data_tuple = tuple(range(n))
    data_set = set(range(n))
    data_dict = {i: i for i in range(n)}
    return {
        "list_bytes": sys.getsizeof(data_list),
        "tuple_bytes": sys.getsizeof(data_tuple),
        "set_bytes": sys.getsizeof(data_set),
        "dict_bytes": sys.getsizeof(data_dict),
    }


# ---------------------------------------------------------------------------
# Generator-based large data processing
# ---------------------------------------------------------------------------

def read_attendance_rows(source: Iterable[str]) -> Generator[Dict[str, str], None, None]:
    """
    Lazily parse raw attendance log lines ("employee_id,timestamp,event")
    into dicts, one at a time.

    For a multi-GB attendance export, doing this eagerly (returning a
    list of every parsed row) would hold the entire file in memory at
    once. A generator processes one line at a time and lets the
    consumer (below) decide how much to hold onto.
    """
    for raw_line in source:
        line = raw_line.strip()
        if not line:
            continue
        employee_id, timestamp, event = line.split(",")
        yield {"employee_id": employee_id, "timestamp": timestamp, "event": event}


def late_clock_ins(
    rows: Iterable[Dict[str, str]], cutoff_time: str
) -> Generator[Dict[str, str], None, None]:
    """
    Lazily filter attendance rows down to "late" clock-ins.

    Chaining generators like `late_clock_ins(read_attendance_rows(file), "09:15")`
    means we never materialize the full parsed dataset OR the full
    filtered dataset -- rows flow through one at a time, which is what
    makes this scale to files far larger than available RAM.
    """
    for row in rows:
        if row["event"] == "CLOCK_IN" and row["timestamp"][11:16] > cutoff_time:
            yield row


def batched(iterable: Iterable, batch_size: int) -> Generator[List, None, None]:
    """
    Generic generator utility: yield successive batches from `iterable`.

    Used, e.g., to process a large payroll run in chunks of 500
    employees at a time (so a single DB transaction / bulk_update
    doesn't try to hold the entire company's payslips in memory, and
    so a failure only needs to retry one batch).
    """
    batch: List = []
    for item in iterable:
        batch.append(item)
        if len(batch) == batch_size:
            yield batch
            batch = []
    if batch:
        yield batch


def running_payroll_total(
    payslip_amounts: Iterable[float],
) -> Generator[float, None, None]:
    """
    Yield a running total of payroll amounts as they're processed,
    without ever holding the full list of amounts (or the full list of
    running totals) in memory -- useful for a live progress indicator
    on a large payroll run.
    """
    total = 0.0
    for amount in payslip_amounts:
        total += amount
        yield total


if __name__ == "__main__":  # pragma: no cover - manual benchmark entry point
    print("Membership test (list vs set):", benchmark_membership_test())
    print("Lookup by key (list scan vs dict):", benchmark_lookup_by_key())
    print("Memory footprint (bytes):", compare_memory_footprint())
