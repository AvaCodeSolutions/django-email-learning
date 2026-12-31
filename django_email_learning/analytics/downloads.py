import csv
from collections.abc import Iterable
from typing import Any

from django.http import HttpResponse

# Spreadsheets run a cell starting with one of these as a formula, including the
# full-width forms and after leading whitespace.
FORMULA_PREFIXES = ("=", "+", "-", "@", "＝", "＋", "－", "＠")
CONTROL_PREFIXES = ("\t", "\r", "\n")


def _escape_formula(value: Any) -> Any:
    """Prefix text a spreadsheet could run as a formula with a quote, so it stays text."""
    if isinstance(value, str) and (value.startswith(CONTROL_PREFIXES) or value.lstrip().startswith(FORMULA_PREFIXES)):
        return f"'{value}"
    return value


def csv_response(filename: str, headers: list[str], rows: Iterable[Iterable[Any]]) -> HttpResponse:
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([_escape_formula(value) for value in row])
    return response
