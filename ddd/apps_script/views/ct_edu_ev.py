"""
CT Attendance — Edu & EV after PO (sql/48_edu_ev.sql): Attendance › Edu & EV and
Tracker › EV, the tracker sheet's Edu / EV tab.

Every view runs one stored procedure; the procedures check who may read or write
(a JDSN their homeroom, the Main JDSN and GSN the session, admins any session;
Tracker viewers read the Tracker's EV tab).

Route in urls.py:

    from .views import ct_edu_ev as cee

    path('ctEduEv/',              cee.CTEduEvViewSet.as_view()),
    path('ctEduSave/',            cee.CTEduSaveViewSet.as_view()),
    path('ctTrackerEvSessions/',  cee.CTTrackerEvSessionsViewSet.as_view()),
    path('ctTrackerEvSummary/',   cee.CTTrackerEvSummaryViewSet.as_view()),
    path('ctEduEvGoals/',         cee.CTEduEvGoalsViewSet.as_view()),
    path('ctEduEvGoalSave/',      cee.CTEduEvGoalSaveViewSet.as_view()),
"""

from .ct_weekly_tracker import _reader, _writer


# GET ?UID= &CTID=  — one row: the session's PO and EV weeks, Goals, Options and Students (JSON).
CTEduEvViewSet = _reader('spCTEduEv', ['UID', 'CTID'], ints={'CTID'})

# POST { ActorUID, CTID, UID, WeekStart (the EV week's Thursday, yyyy-mm-dd), Done }
CTEduSaveViewSet = _writer(
    'spCTEduSave',
    ['ActorUID', 'CTID', 'UID', 'WeekStart', 'Done'],
    ints={'CTID'},
    bits={'Done'},
)

# GET ?UID= &All=  — Tracker › EV. All = 1 adds sessions no longer watched (the last year).
CTTrackerEvSessionsViewSet = _reader('spCTTrackerEvSessions', ['UID', 'All'], bits={'All'})
CTTrackerEvSummaryViewSet  = _reader('spCTTrackerEvSummary',  ['UID', 'All'], bits={'All'})

# GET ?UID=  — Tracker › Edu & EV › Goals: one row, CanEdit, Defaults and Seasons (JSON).
CTEduEvGoalsViewSet = _reader('spCTEduEvGoals', ['UID'])

# POST { ActorUID, SsnGrpID (-1 = the default), Goals: a JSON string [{ Stage, Goal }] } — admins.
CTEduEvGoalSaveViewSet = _writer(
    'spCTEduEvGoalSave',
    ['ActorUID', 'SsnGrpID', 'Goals'],
    ints={'SsnGrpID'},
)
