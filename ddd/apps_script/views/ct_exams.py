"""
CT Attendance — Attendance › Exams (sql/45_exams.sql): Elementary, Intermediate
and Advanced, a score and pass mark per level.

Every view runs one stored procedure; the procedures check who may read or write
(a JDSN their homeroom, the Main JDSN and GSN the session, admins any session;
only admins change a level's total and pass mark).

Route in urls.py:

    from .views import ct_exams as cex

    path('ctExams/',         cex.CTExamsViewSet.as_view()),
    path('ctExamSave/',      cex.CTExamSaveViewSet.as_view()),
    path('ctExamLevelSave/', cex.CTExamLevelSaveViewSet.as_view()),
"""

from .ct_weekly_tracker import _reader, _writer


# GET ?UID= &CTID=  — Levels and Students (JSON), Role, CanEdit.
CTExamsViewSet = _reader('spCTExams', ['UID', 'CTID'], ints={'CTID'})

# POST { ActorUID, CTID, UID, LevelID, Score, SatOn, RetakeScore, RetakeOn }  (blank scores clear it)
CTExamSaveViewSet = _writer(
    'spCTExamSave',
    ['ActorUID', 'CTID', 'UID', 'LevelID', 'Score', 'SatOn', 'RetakeScore', 'RetakeOn'],
    ints={'CTID', 'LevelID'},
)

# POST { ActorUID, LevelID, Total, PassMark }  — admins.
CTExamLevelSaveViewSet = _writer(
    'spCTExamLevelSave',
    ['ActorUID', 'LevelID', 'Total', 'PassMark'],
    ints={'LevelID'},
)
