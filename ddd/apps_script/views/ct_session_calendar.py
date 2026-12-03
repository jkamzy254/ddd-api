"""
CT Attendance — a session's own calendar (sql/44_session_calendar.sql) and calendar
templates (sql/46_calendar_templates.sql).

Every session follows its season's calendar until its GSN or Main JDSN (or an
admin) makes it its own, starting from the season's days, a template, or a blank
one. Admins make templates for everyone; a session's GSN or Main JDSN makes their
own, which only they see. Every view runs one stored procedure; the procedures
check who may read or write.

Route in urls.py:

    from .views import ct_session_calendar as csc

    path('ctSessionCalendar/',      csc.CTSessionCalendarViewSet.as_view()),
    path('ctSessionCalendarSave/',  csc.CTSessionCalendarSaveViewSet.as_view()),
    path('ctCalendarTemplates/',    csc.CTCalendarTemplatesViewSet.as_view()),
    path('ctCalendarTemplate/',     csc.CTCalendarTemplateViewSet.as_view()),
    path('ctCalendarTemplateSave/', csc.CTCalendarTemplateSaveViewSet.as_view()),
"""

from .ct_weekly_tracker import _reader, _writer


# GET ?UID= &CTID=  — Own, StartedFrom, CanEdit, Days (JSON) when Own.
CTSessionCalendarViewSet = _reader('spCTSessionCalendar', ['UID', 'CTID'], ints={'CTID'})

# POST { ActorUID, CTID, Mode: 'Start' | 'Day' | 'Reset', Week, Day, Items,
#        From: 'Template' (the season's) | 'Saved' (with TemplateID) | 'Blank' }
CTSessionCalendarSaveViewSet = _writer(
    'spCTSessionCalendarSave',
    ['ActorUID', 'CTID', 'Mode', 'Week', 'Day', 'Items', 'From', 'TemplateID'],
    ints={'CTID', 'Week', 'Day', 'TemplateID'},
)

# GET ?UID=  — Maker (2 admin, 1 session team, 0) and the Templates they may see (JSON).
CTCalendarTemplatesViewSet = _reader('spCTCalendarTemplates', ['UID'])

# GET ?UID= &ID=  — one template and its Days (JSON).
CTCalendarTemplateViewSet = _reader('spCTCalendarTemplate', ['UID', 'ID'], ints={'ID'})

# POST { ActorUID, Mode: 'Create' | 'Day' | 'Rename' | 'Delete', ID, Name,
#        From: 'Blank' | 'Season' | 'Template' | 'Session', FromID, Week, Day, Items }
CTCalendarTemplateSaveViewSet = _writer(
    'spCTCalendarTemplateSave',
    ['ActorUID', 'Mode', 'ID', 'Name', 'From', 'FromID', 'Week', 'Day', 'Items'],
    ints={'ID', 'FromID', 'Week', 'Day'},
)
