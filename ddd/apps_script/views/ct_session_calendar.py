"""
CT Attendance — a session's own calendar (sql/44_session_calendar.sql).

Every session follows its season's calendar until its GSN or Main JDSN (or an
admin) makes it its own, starting from the season's days or from a blank one.
Every view runs one stored procedure; the procedures check who may write.

Route in urls.py:

    from .views import ct_session_calendar as csc

    path('ctSessionCalendar/',     csc.CTSessionCalendarViewSet.as_view()),
    path('ctSessionCalendarSave/', csc.CTSessionCalendarSaveViewSet.as_view()),
"""

from .ct_weekly_tracker import _reader, _writer


# GET ?UID= &CTID=  — Own, StartedFrom, CanEdit, Days (JSON) when Own.
CTSessionCalendarViewSet = _reader('spCTSessionCalendar', ['UID', 'CTID'], ints={'CTID'})

# POST { ActorUID, CTID, Mode: 'Start' | 'Day' | 'Reset', Week, Day, Items, From: 'Template' | 'Blank' }
CTSessionCalendarSaveViewSet = _writer(
    'spCTSessionCalendarSave',
    ['ActorUID', 'CTID', 'Mode', 'Week', 'Day', 'Items', 'From'],
    ints={'CTID', 'Week', 'Day'},
)
