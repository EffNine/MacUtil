"""Shared UI helpers for tables, errors, and command results."""

from textual.widgets import DataTable


def format_error(rc: int | None, stdout: str = "", stderr: str = "") -> str:
    """Human-readable message for a failed or missing command result."""
    if rc is None:
        return stderr or stdout or "Command failed"
    msg = (stderr or stdout or "").strip()
    if msg:
        return msg
    return f"Command failed (exit {rc})"


def reset_table(table: DataTable, *columns, cursor_type: str | None = None):
    """Clear a DataTable and (re)add columns."""
    table.clear()
    table.columns.clear()
    for col in columns:
        if isinstance(col, tuple):
            name, kwargs = col[0], col[1] if len(col) > 1 else {}
            table.add_column(name, **kwargs)
        else:
            table.add_column(col)
    if cursor_type is not None:
        table.cursor_type = cursor_type
    return table


def selected_row(table: DataTable) -> tuple | None:
    """Return the row tuple under the cursor, or None."""
    try:
        if table.row_count == 0:
            return None
        row_index = table.cursor_row
        if row_index is None:
            return None
        return table.get_row_at(row_index)
    except Exception:
        return None
