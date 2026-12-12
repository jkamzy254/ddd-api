"""
CT Attendance — the weekly tracker (sql/40_weekly_tracker.sql).

Attendance › Weekly checklist, the admins' Tracker page and the Calendar page.
Every view runs one stored procedure; the procedures check who may read or write.

Route in urls.py:

    from .views import ct_weekly_tracker as cwt

    path('ctTrackerSession/',           cwt.CTTrackerSessionViewSet.as_view()),
    path('ctTrackerMilestones/',        cwt.CTTrackerMilestonesViewSet.as_view()),
    path('ctTrackerRoster/',            cwt.CTTrackerRosterViewSet.as_view()),
    path('ctTrackerMarks/',             cwt.CTTrackerMarksViewSet.as_view()),
    path('ctTrackerMarkSave/',          cwt.CTTrackerMarkSaveViewSet.as_view()),
    path('ctTrackerCheckpointSave/',    cwt.CTTrackerCheckpointSaveViewSet.as_view()),
    path('ctTrackerRunningSessions/',   cwt.CTTrackerRunningSessionsViewSet.as_view()),
    path('ctTrackerRunningLists/',      cwt.CTTrackerRunningListsViewSet.as_view()),
    path('ctTrackerMeetingSummary/',    cwt.CTTrackerMeetingSummaryViewSet.as_view()),
    path('ctTrackerAttendanceSummary/', cwt.CTTrackerAttendanceSummaryViewSet.as_view()),
    path('ctTrackerSeasons/',           cwt.CTTrackerSeasonsViewSet.as_view()),
    path('ctTrackerStandard/',          cwt.CTTrackerStandardViewSet.as_view()),
    path('ctTrackerSessionExtras/',     cwt.CTTrackerSessionExtrasViewSet.as_view()),
    path('ctTrackerStandardSave/',      cwt.CTTrackerStandardSaveViewSet.as_view()),
    path('ctTrackerCalendar/',          cwt.CTTrackerCalendarViewSet.as_view()),
    path('ctTrackerCalendarSessions/',  cwt.CTTrackerCalendarSessionsViewSet.as_view()),
    path('ctTrackerCalendarSave/',      cwt.CTTrackerCalendarSaveViewSet.as_view()),
    path('ctTrackerCopySeason/',        cwt.CTTrackerCopySeasonViewSet.as_view()),
"""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .ct_attendance import call_proc


def _int(value):
    """'' and None are NULL; anything else must be a whole number."""
    if value in (None, ''):
        return None
    return int(value)


def _bit(value):
    if value in (None, ''):
        return None
    if isinstance(value, str):
        return 1 if value.strip().lower() in ('1', 'true', 'yes') else 0
    return 1 if value else 0


def _exec_sql(proc, params):
    return 'EXEC %s %s' % (proc, ', '.join('@%s = %%s' % p for p in params))


def _args(source, params, ints, bits):
    out = []
    for p in params:
        value = source.get(p)
        if p in ints:
            out.append(_int(value))
        elif p in bits:
            out.append(_bit(value))
        else:
            out.append(value if value not in ('',) else None)
    return out


def _reader(proc, params, ints=(), bits=()):
    """A GET view: runs `proc` with the named query parameters, answers its rows."""
    sql = _exec_sql(proc, params)

    class View(APIView):
        def get(self, request):
            try:
                rows = call_proc(sql, _args(request.GET, params, ints, bits))
                return Response(rows, status=status.HTTP_200_OK)
            except Exception as e:
                return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    View.__name__ = proc + 'View'
    return View


def _writer(proc, params, ints=(), bits=()):
    """A POST view: runs `proc` with the named body fields, answers its first row ({ Res, Ok, ... })."""
    sql = _exec_sql(proc, params)

    class View(APIView):
        def post(self, request):
            try:
                rows = call_proc(sql, _args(request.data, params, ints, bits))
                return Response(rows[0] if rows else {'Res': 'No response', 'Ok': 0},
                                status=status.HTTP_200_OK)
            except Exception as e:
                return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    View.__name__ = proc + 'View'
    return View


# Attendance › Weekly checklist. CTID empty = the reader's own session.
CTTrackerSessionViewSet    = _reader('spCTTrackerSession',    ['UID', 'CTID'], ints={'CTID'})
CTTrackerMilestonesViewSet = _reader('spCTTrackerMilestones', ['UID', 'CTID'], ints={'CTID'})
CTTrackerRosterViewSet     = _reader('spCTTrackerRoster',     ['UID', 'CTID'], ints={'CTID'})
CTTrackerMarksViewSet      = _reader('spCTTrackerMarks',      ['UID', 'CTID'], ints={'CTID'})

CTTrackerMarkSaveViewSet = _writer(
    'spCTTrackerMarkSave',
    ['ActorUID', 'CTID', 'UID', 'MilestoneID', 'SessionCheckpointID', 'Count'],
    ints={'CTID', 'MilestoneID', 'SessionCheckpointID', 'Count'},
)
CTTrackerCheckpointSaveViewSet = _writer(
    'spCTTrackerCheckpointSave',
    ['ActorUID', 'CTID', 'Mode', 'MilestoneID', 'SessionCheckpointID', 'Name', 'Week', 'DueDate'],
    ints={'CTID', 'MilestoneID', 'SessionCheckpointID', 'Week'},
)

# The Tracker page (admins; the procedures answer nothing to anyone else).
CTTrackerRunningSessionsViewSet   = _reader('spCTTrackerRunningSessions',   ['UID'])
CTTrackerRunningListsViewSet      = _reader('spCTTrackerRunningLists',      ['UID'])
CTTrackerMeetingSummaryViewSet    = _reader('spCTTrackerMeetingSummary',    ['UID'])
CTTrackerAttendanceSummaryViewSet = _reader('spCTTrackerAttendanceSummary', ['UID'])

# The Calendar page. SsnGrpID empty = the reader's season group.
CTTrackerSeasonsViewSet       = _reader('spCTTrackerSeasons',       ['UID'])
CTTrackerStandardViewSet      = _reader('spCTTrackerStandard',      ['UID', 'SsnGrpID'], ints={'SsnGrpID'})
CTTrackerSessionExtrasViewSet = _reader('spCTTrackerSessionExtras', ['UID', 'SsnGrpID'], ints={'SsnGrpID'})
CTTrackerCalendarViewSet      = _reader('spCTTrackerCalendar',      ['UID', 'SsnGrpID'], ints={'SsnGrpID'})
# The Calendar's session list: running sessions and their weeks only (sql/41), lighter than RunningSessions.
CTTrackerCalendarSessionsViewSet = _reader('spCTTrackerCalendarSessions', ['UID'])

CTTrackerStandardSaveViewSet = _writer(
    'spCTTrackerStandardSave',
    ['ActorUID', 'Mode', 'ID', 'SsnGrpID', 'Week', 'Name', 'Goal', 'Mandatory'],
    ints={'ID', 'SsnGrpID', 'Week', 'Goal'},
    bits={'Mandatory'},
)
CTTrackerCalendarSaveViewSet = _writer(
    'spCTTrackerCalendarSave',
    ['ActorUID', 'SsnGrpID', 'Week', 'Day', 'Items'],
    ints={'SsnGrpID', 'Week', 'Day'},
)
CTTrackerCopySeasonViewSet = _writer(
    'spCTTrackerCopySeason',
    ['ActorUID', 'FromGrp', 'ToGrp', 'What'],
    ints={'FromGrp', 'ToGrp'},
)
