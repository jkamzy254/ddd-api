"""
Values for bound SQL parameters in the older views.

Those views used to paste request values straight into the SQL text, so a
crafted value could change the statement. They now send every value as a
bound parameter. These two helpers keep each value meaning what it meant
when it was pasted in:

    text(v)  a value that used to sit inside quotes ('{v}'). Sent as text,
             exactly as before; a missing value is sent as NULL.

    lit(v)   a value that used to be written bare ({v}), such as an ID or a
             score. A number stays a number; blank, "null" or a missing
             value is NULL; anything else is sent as text, as a bare word
             after EXEC always was.
"""
import re

_NUMBER = re.compile(r'^[+-]?(\d+(\.\d*)?|\.\d+)$')


def text(v):
    return None if v is None else str(v)


def lit(v):
    if v is None or isinstance(v, (bool, int, float)):
        return v
    s = str(v).strip()
    if s == '' or s.lower() in ('null', 'none'):
        return None
    if _NUMBER.match(s):
        return float(s) if '.' in s else int(s)
    return s
