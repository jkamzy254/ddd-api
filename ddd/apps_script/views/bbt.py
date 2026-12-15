"""
BBT Material — Django views for the Apps Script app.

On the server as apps_script/views/bbt.py (next to church_regrouping.py). Routes, in urls.py:

    from .views import bbt

    #BBT Material
    path('bbtGetMember/',          bbt.BBTGetMemberViewSet.as_view()),
    path('bbtGetMaterial/',        bbt.BBTGetMaterialViewSet.as_view()),
    path('bbtFetchFile/',          bbt.BBTFetchFileViewSet.as_view()),
    path('bbtAdminContent/',       bbt.BBTAdminContentViewSet.as_view()),
    path('bbtAdminSaveCategory/',  bbt.BBTAdminSaveCategoryViewSet.as_view()),
    path('bbtAdminSaveMaterial/',  bbt.BBTAdminSaveMaterialViewSet.as_view()),
    path('bbtAdminActivity/',      bbt.BBTAdminActivityViewSet.as_view()),
    path('bbtAdminAccess/',        bbt.BBTAdminAccessViewSet.as_view()),
    path('bbtAdminFindPerson/',    bbt.BBTAdminFindPersonViewSet.as_view()),
    path('bbtAdminArchiveBTM/',    bbt.BBTAdminArchiveBTMViewSet.as_view()),
    path('bbtAdminGrant/',         bbt.BBTAdminGrantViewSet.as_view()),
    path('bbtAdminDecide/',        bbt.BBTAdminDecideViewSet.as_view()),
    path('bbtAdminRevoke/',        bbt.BBTAdminRevokeViewSet.as_view()),

Settings (settings.py or the environment):
    APPS_SCRIPT_SYNC_KEY   the shared secret the other Apps Script projects already use. Every
                           endpoint here answers only a request carrying it as X-Sync-Key (the
                           Apps Script property SYNC_KEY). Not set: every endpoint refuses, with
                           a 403 that says so, rather than serving openly.

The procedures are in the BBT Site project's sql/01_bbt_material.sql. They decide who may see or change what:
a BTM member sees only their own BTM's material, a BBT sees BBT material and their own
BTM's, Edu Dept (admins and GGNs) sees everything, except an archived BTM's material, which
only those given special access still see. Special access is a whitelist: a person or a role
(TID + PID) given a BTM, categories or items; the IT head admin (TID 8, PID >= 240) approves
everyone else's, and IT admins (TID 8, PID >= 200) see all whitelisted material. Admins (IT admin, Edu Dept BJN) manage
everything; a GGN manages only their own BTM's material. These views only pass values on.

Replies (what Code.js expects):
    bbtGetMember           200 [member] | 401 wrong login | 403 {"error": "not_member"}
    bbtGetMaterial         200 {"categories": [...], "materials": [...]}
    bbtFetchFile           200 [material, with LinkID] | 404 not hers to open
    bbtAdminContent        200 {"btms": [...], "categories": [...], "materials": [...]}
    bbtAdminSave*          200 [{"Ok", "Res", "ID"}]   (Ok = 0 carries the reason)
    bbtAdminActivity       200 [activity rows, newest first]
    bbtAdminAccess         200 {"grants": [...], "roles": [...]}  (admins)
    bbtAdminFindPerson     200 [people with that EV ID, usually one] (admins)
    bbtAdminArchiveBTM, bbtAdminGrant, bbtAdminDecide, bbtAdminRevoke   200 [{"Ok", "Res", "ID"}]
A refusal the procedure THROWs (50000 and up) arrives as 500 {"error": "<its sentence>"}.

Every value is bound with %s. Nothing from the request is formatted into SQL.
"""

import hmac
import os
import re

from django.conf import settings
from django.db import connection
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView


def fetch_rows(cursor):
    """Rows as dicts; [] when the statement returned no result set."""
    if cursor.description is None:
        return []
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, record)) for record in cursor.fetchall()]


def fetch_sets(cursor):
    """Every result set the procedure returned, in order, each as fetch_rows gives it."""
    sets = []
    while True:
        if cursor.description is not None:
            sets.append(fetch_rows(cursor))
        if not cursor.nextset():
            return sets


def blank_to_none(value):
    """A GET parameter or JSON field left empty means NULL, not ''."""
    if value is None:
        return None
    if isinstance(value, str) and value.strip() == '':
        return None
    return value


def to_int(value):
    value = blank_to_none(value)
    try:
        return None if value is None else int(value)
    except (TypeError, ValueError):
        return None


def to_bit(value):
    return 1 if value in (True, 1, '1', 'true', 'True') else 0


def to_date(value):
    """'YYYY-MM-DD' as sent by Code.js, else None (the procedure then keeps or picks the date)."""
    value = str(blank_to_none(value) or '')[:10]
    return value if re.match(r'^\d{4}-\d{2}-\d{2}$', value) else None


def sql_error(e):
    """
    The procedures THROW sentences meant for the user, with error numbers 50000 and up.
    Only those sentences are passed on. Anything else (a missing object, a type error, a
    lost connection) would show the database's structure, so it goes to the server log
    and the page gets a plain message.
    """
    found = re.findall(r'\[SQL Server\](.*?)\s*\((\d+)\)', str(e))
    if found and int(found[-1][1]) >= 50000:
        return found[-1][0].strip()
    print('BBT Material — server error:', e)
    return 'The server could not complete that. Please try again, or tell the administrator if it keeps happening.'


def error_response(e):
    return Response({'error': sql_error(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- the shared sync key (as church_regrouping.py) --------------------------------------

_QUOTES = '"' + "'"


def _setting(*names):
    """The first of these that is set: settings.py, else the environment (.env)."""
    for name in names:
        value = getattr(settings, name, None) or os.environ.get(name)
        if value:
            return value
    return None


def _sync_key():
    # Spaces or quotes around the value (easy to paste into a .env or config var) are ignored.
    key = _setting('APPS_SCRIPT_SYNC_KEY') or ''
    return str(key).strip().strip(_QUOTES).strip()


def key_refusal(request):
    """None when the request carries the sync key; else the 403 to send, saying which side is wrong."""
    expected = _sync_key()
    given = str(request.headers.get('X-Sync-Key') or '').strip().strip(_QUOTES).strip()
    if expected and hmac.compare_digest(expected, given):
        return None
    if not expected:
        why = 'APPS_SCRIPT_SYNC_KEY is not set on the Django server.'
    elif not given:
        why = 'The request has no X-Sync-Key header. Set the Apps Script property SYNC_KEY.'
    else:
        why = 'The X-Sync-Key does not match APPS_SCRIPT_SYNC_KEY on the Django server.'
    return Response({'error': 'Forbidden', 'reason': why}, status=status.HTTP_403_FORBIDDEN)


class BBTView(APIView):
    """An APIView whose handlers first check the shared sync key."""

    def handle(self, request, work):
        return key_refusal(request) or work()


# --- login ----------------------------------------------------------------------------

# POST only: the username and password never go in the web address.
class BBTGetMemberViewSet(BBTView):
    def post(self, request):
        return self.handle(request, lambda: self.login(request.data))

    def login(self, source):
        username = source.get('username') or ''
        password = source.get('password') or ''

        if not username or not password:
            return Response({'error': 'Username and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spBBTMatLogin @Username = %s, @Password = %s",
                    [username, password]
                )
                result = fetch_rows(cursor)

            if len(result) == 0:
                return Response({'error': 'Unauthorized Access'}, status=status.HTTP_401_UNAUTHORIZED)

            # Signed in, but neither a BBT, a BTM member, an admin nor a GGN.
            member = result[0]
            if not member.pop('Allowed', None):
                return Response({'error': 'not_member'}, status=status.HTTP_403_FORBIDDEN)

            return Response([member], status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# --- reads ----------------------------------------------------------------------------

# Two result sets: the categories, then the materials this member may see (with their LastOpened).
class BBTGetMaterialViewSet(BBTView):
    def get(self, request):
        return self.handle(request, lambda: self.read(request))

    def read(self, request):
        uid = request.GET.get('UID')
        if not uid:
            return Response({'error': 'UID is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTMatGetMaterial @UID = %s", [uid])
                sets = fetch_sets(cursor)

            return Response({'categories': sets[0] if len(sets) > 0 else [],
                             'materials':  sets[1] if len(sets) > 1 else []},
                            status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# One material with its LinkID, only if this member may open it; the procedure logs the open.
class BBTFetchFileViewSet(BBTView):
    def get(self, request):
        return self.handle(request, lambda: self.read(request))

    def read(self, request):
        uid = request.GET.get('UID')
        file_id = request.GET.get('FileID', '')
        if not uid or not file_id.isdigit():
            return Response({'error': 'UID and FileID are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTMatFetchFile @UID = %s, @FileID = %s", [uid, int(file_id)])
                result = fetch_rows(cursor)

            if len(result) == 0:
                return Response({'error': 'That material is not available to you.'}, status=status.HTTP_404_NOT_FOUND)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# --- admin ----------------------------------------------------------------------------
#
# The procedures check who may manage themselves (admin: IT admin TID 8 PID >= 200 or the Edu
# Dept BJN TID 3 PID 240, everything; GGN: TID 3 PID 220, their own BTM's material only, and
# no categories). Reads THROW the refusal; saves answer [{Ok, Res, ID}], so a refusal such as
# "There is already a video category called "Gathering"." arrives as a 200 with Ok = 0.
# Code.js turns Ok = 0 into an error for the page.

# Three result sets: the BTMs, the categories, and the material (hidden too, with Opens): all of
# it for an admin, only their own BTM's for a GGN.
class BBTAdminContentViewSet(BBTView):
    def get(self, request):
        return self.handle(request, lambda: self.read(request))

    def read(self, request):
        uid = request.GET.get('UID')
        if not uid:
            return Response({'error': 'UID is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTMatAdminContent @UID = %s", [uid])
                sets = fetch_sets(cursor)

            return Response({'btms':       sets[0] if len(sets) > 0 else [],
                             'categories': sets[1] if len(sets) > 1 else [],
                             'materials':  sets[2] if len(sets) > 2 else []},
                            status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# The activity log, newest first: all of it for an admin; for a GGN, what was done to the BTMs
# they are in charge of (by anyone, GGNs before a transfer included).
class BBTAdminActivityViewSet(BBTView):
    def get(self, request):
        return self.handle(request, lambda: self.read(request))

    def read(self, request):
        uid = request.GET.get('UID')
        if not uid:
            return Response({'error': 'UID is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTMatActivity @UID = %s", [uid])
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


class BBTAdminSaveCategoryViewSet(BBTView):
    def post(self, request):
        return self.handle(request, lambda: self.save(request.data))

    def save(self, data):
        actor = data.get('ActorUID')
        name = (data.get('Name') or '').strip()

        if not actor or data.get('Type') not in ('Video', 'Document') or not name:
            return Response({'error': 'ActorUID, Type and Name are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spBBTMatSaveCategory @ActorUID = %s, @ID = %s, @Type = %s, @Name = %s, "
                    "@SortOrder = %s, @Active = %s, @ByDate = %s",
                    [actor, to_int(data.get('ID')), data.get('Type'), name[:80],
                     to_int(data.get('SortOrder')) or 0, to_bit(data.get('Active')), to_bit(data.get('ByDate', True))]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


class BBTAdminSaveMaterialViewSet(BBTView):
    def post(self, request):
        return self.handle(request, lambda: self.save(request.data))

    def save(self, data):
        actor = data.get('ActorUID')
        name = (data.get('Name') or '').strip()
        category = to_int(data.get('CategoryID'))

        if not actor or data.get('Type') not in ('Video', 'Document') or not name or category is None:
            return Response({'error': 'ActorUID, Type, Name and CategoryID are required.'},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spBBTMatSaveMaterial @ActorUID = %s, @ID = %s, @CategoryID = %s, @BTMID = %s, "
                    "@Name = %s, @Type = %s, @LinkID = %s, @Description = %s, @Tags = %s, "
                    "@SortOrder = %s, @Active = %s, @MaterialDate = %s",
                    [actor, to_int(data.get('ID')), category, to_int(data.get('BTMID')),
                     name[:200], data.get('Type'),
                     (blank_to_none(data.get('LinkID')) or '').strip()[:200],
                     (blank_to_none(data.get('Description')) or '')[:500] or None,
                     (blank_to_none(data.get('Tags')) or '')[:400] or None,
                     to_int(data.get('SortOrder')) or 0, to_bit(data.get('Active')),
                     to_date(data.get('MaterialDate'))]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# --- archiving and special access (admins only; the procedures check) -----------------------

# Two result sets for the Access tab: every grant of special access (requests waiting first),
# then the roles there are (TID + PID) to choose from.
class BBTAdminAccessViewSet(BBTView):
    def get(self, request):
        return self.handle(request, lambda: self.read(request))

    def read(self, request):
        uid = request.GET.get('UID')
        if not uid:
            return Response({'error': 'UID is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTMatAccess @UID = %s", [uid])
                sets = fetch_sets(cursor)

            return Response({'grants': sets[0] if len(sets) > 0 else [],
                             'roles':  sets[1] if len(sets) > 1 else []},
                            status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# Who has this EV ID (TaskDeptDate, today), and whether they can sign in.
class BBTAdminFindPersonViewSet(BBTView):
    def get(self, request):
        return self.handle(request, lambda: self.read(request))

    def read(self, request):
        uid = request.GET.get('UID')
        evid = (request.GET.get('EVID') or '').strip()
        if not uid or not re.match(r'^[A-Za-z0-9-]{1,20}$', evid):
            return Response({'error': 'UID and EVID are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTMatFindPerson @UID = %s, @EVID = %s", [uid, evid])
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# Archive a BTM's material (Archived true) or make it available again.
class BBTAdminArchiveBTMViewSet(BBTView):
    def post(self, request):
        return self.handle(request, lambda: self.save(request.data))

    def save(self, data):
        actor = data.get('ActorUID')
        btm = to_int(data.get('BTMID'))
        if not actor or btm is None:
            return Response({'error': 'ActorUID and BTMID are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spBBTMatArchiveBTM @ActorUID = %s, @BTMID = %s, @Archived = %s",
                    [actor, btm, to_bit(data.get('Archived'))]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# Give special access to one person (PersonUID) or a role (TID and PID): Scope All (a BTM, or
# BBT material), Category or Item. The IT head admin's are approved at once; anyone else's wait
# for them. IDs (category or material IDs) reach the procedure as digits and commas only.
class BBTAdminGrantViewSet(BBTView):
    def post(self, request):
        return self.handle(request, lambda: self.save(request.data))

    def save(self, data):
        actor = data.get('ActorUID')
        person = blank_to_none(data.get('PersonUID'))
        tid, pid = to_int(data.get('TID')), to_int(data.get('PID'))
        scope = data.get('Scope')
        one_target = (person is not None) != (tid is not None and pid is not None)
        if not actor or not one_target or scope not in ('All', 'Category', 'Item'):
            return Response({'error': 'ActorUID, Scope, and PersonUID or TID and PID, are required.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if person is not None:
            tid = pid = None

        ids = data.get('IDs') or []
        if isinstance(ids, str):
            ids = ids.split(',')
        ids = [n for n in (to_int(x) for x in ids) if n is not None and n > 0]
        ids = ','.join(str(n) for n in dict.fromkeys(ids))[:4000] or None

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spBBTMatGrant @ActorUID = %s, @PersonUID = %s, @TID = %s, @PID = %s, @Scope = %s, "
                    "@BTMID = %s, @IDs = %s, @Until = %s",
                    [actor, str(person)[:20] if person is not None else None, tid, pid, scope,
                     to_int(data.get('BTMID')), ids, to_date(data.get('Until'))]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# The IT head admin approves (Approve true) or declines a request: every pending grant in it.
class BBTAdminDecideViewSet(BBTView):
    def post(self, request):
        return self.handle(request, lambda: self.save(request.data))

    def save(self, data):
        actor = data.get('ActorUID')
        grant = to_int(data.get('GrantID'))
        if not actor or grant is None:
            return Response({'error': 'ActorUID and GrantID are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTMatDecide @ActorUID = %s, @GrantID = %s, @Approve = %s",
                               [actor, grant, to_bit(data.get('Approve'))])
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)


# Remove one grant of special access, or withdraw a request. Any admin.
class BBTAdminRevokeViewSet(BBTView):
    def post(self, request):
        return self.handle(request, lambda: self.save(request.data))

    def save(self, data):
        actor = data.get('ActorUID')
        grant = to_int(data.get('GrantID'))
        if not actor or grant is None:
            return Response({'error': 'ActorUID and GrantID are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTMatRevoke @ActorUID = %s, @GrantID = %s", [actor, grant])
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return error_response(e)
