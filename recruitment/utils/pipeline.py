"""Small helper reused by both the service layer and a dashboard-reporting
endpoint that previously reimplemented this counting logic separately."""
from collections import Counter


def stage_counts(applications) -> dict:
    return dict(Counter(a.stage for a in applications))
