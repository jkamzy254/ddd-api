"""
CT Attendance — Class Details › Transfers (sql/42_group_transfers.sql).

Once a session has reached PO, its team chooses the NF department, confirms
each active student's names and picks their group, then moves them:
Registration, LoginData and GroupLog. Every view runs
one stored procedure; the procedures check who may read or write.

Route in urls.py:

    from .views import ct_group_transfer as cgt

    path('ctGroupTransfer/',      cgt.CTGroupTransferViewSet.as_view()),
    path('ctGroupTransferSave/',  cgt.CTGroupTransferSaveViewSet.as_view()),
    path('ctGroupTransferApply/', cgt.CTGroupTransferApplyViewSet.as_view()),
"""

from .ct_weekly_tracker import _reader, _writer


# GET ?UID= &CTID=  — the tab: PO, departments, groups with their GYJN, students.
CTGroupTransferViewSet = _reader('spCTGroupTransfer', ['UID', 'CTID'], ints={'CTID'})

# POST { ActorUID, CTID, Mode: 'Dept' | 'Names' | 'Student' | 'Spread', Region, DID, StudentUID, GID, Names }
# Names: a JSON string, [{ UID, FirstName, MiddleName, LastName, PrefName }].
CTGroupTransferSaveViewSet = _writer(
    'spCTGroupTransferSave',
    ['ActorUID', 'CTID', 'Mode', 'Region', 'DID', 'StudentUID', 'GID', 'Names'],
    ints={'CTID', 'DID', 'GID'},
)

# POST { ActorUID, CTID, EffectiveDate }  — writes Registration, LoginData and GroupLog.
CTGroupTransferApplyViewSet = _writer(
    'spCTGroupTransferApply',
    ['ActorUID', 'CTID', 'EffectiveDate'],
    ints={'CTID'},
)
