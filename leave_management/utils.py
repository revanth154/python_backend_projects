"""
Module 12: utils.py - small shared helpers used across the app.
"""
from datetime import date


def current_year():
    return date.today().year


def get_or_none(model, **kwargs):
    try:
        return model.objects.get(**kwargs)
    except model.DoesNotExist:
        return None


def date_range(start_date, end_date):
    """Yield each date from start_date to end_date inclusive."""
    from datetime import timedelta
    current = start_date
    while current <= end_date:
        yield current
        current += timedelta(days=1)
