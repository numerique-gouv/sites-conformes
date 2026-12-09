"""
Sanitizers for URL parameters
"""

from datetime import MAXYEAR, MINYEAR

from django.core.exceptions import SuspiciousOperation


def get_param_int(request, name: str, default=None, min_value=None, max_value=None) -> int | None:
    """
    Returns the value of ?<name> as an integer.

    A missing or empty parameter returns `default`.
    Raises SuspiciousOperation (HTTP 400) if the value is not an integer
    or is outside of the optional [min_value, max_value] boundaries.
    """
    value = request.GET.get(name)
    if not value:
        return default

    try:
        value = int(value)
    except ValueError:
        raise SuspiciousOperation(f"Invalid {name}")

    if (min_value is not None and value < min_value) or (max_value is not None and value > max_value):
        raise SuspiciousOperation(f"Invalid {name}")

    return value


def get_param_year(request) -> int | None:
    """
    Checks that the value for ?year is:
    - an integer
    - within the boundaries allowed by Python
    """
    return get_param_int(request, "year", min_value=MINYEAR, max_value=MAXYEAR)
