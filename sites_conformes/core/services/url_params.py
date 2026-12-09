"""
Sanitizers for URL parameters
"""

from datetime import MAXYEAR, MINYEAR

from django.core.exceptions import SuspiciousOperation


def get_param_year(request) -> int | None:
    """
    Checks that the value for ?year is:
    - an integer
    - within the boundaries allowed by Python
    """
    year = request.GET.get("year", None)
    if year:
        try:
            year = int(year)
        except ValueError:
            raise SuspiciousOperation("Invalid year")
        if not MINYEAR <= year <= MAXYEAR:
            raise SuspiciousOperation("Invalid year")

    return year
