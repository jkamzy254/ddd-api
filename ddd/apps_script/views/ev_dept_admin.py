from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from django.db import connection

import json
import pandas as pd

# Create your views here.
        
class GetMemberViewSet(APIView):
    # Sign-in takes the username and password in the POST body, never the
    # web address, so they stay out of server and proxy logs.
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spEVAppsScriptLogin @Username = %s, @Password = %s", [username, password])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            if len(result) == 0:
                return Response({'error': 'Unauthorized Access'}, status=status.HTTP_401_UNAUTHORIZED)
            
            return Response(result, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class FMPCheckFruitHistoryViewSet(APIView):
    def get(self, request):
        user = request.GET.get('User')
        phone = request.GET.get('Phone')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spFMPGetFruitHistory @User = %s, @Phone = %s", [user, phone])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class FMPUnlockFruitViewSet(APIView):
    def post(self, request):
        user = request.GET.get('User')
        uid = request.GET.get('UID')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spEVUnlockFruit @User = %s, @UID = %s", [user, uid])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class FMPGetMeetingsViewSet(APIView):
    def post(self, request):
        user = request.GET.get('User')
        uid = request.GET.get('UID')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spEVGetMeetings @User = %s, @UID = %s", [user, uid])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        
class FMPDeleteMeetingViewSet(APIView):
    def post(self, request):
        user = request.GET.get('User')
        meetingKey = request.GET.get('MeetingKey')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spEVDeleteMeeting @User = %s, @MeetingKey = %s", [user, meetingKey])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class FMPUpdateMeetingViewSet(APIView):
    def post(self, request):
        rec = request.data
        try:
            user = request.GET.get('User')
            meetingKey = request.GET.get('MeetingKey')
            attendee1 = request.GET.get('Attendee1')
            attendee2 = rec.get('Attendee2') if rec.get('Attendee2') else "NULL"
            meetdate = request.GET.get('MeetDate')
            metpicker = request.GET.get('MetPicker')
            bbtid = rec.get('BBTID') if rec.get('BBTID') else "NULL"
            outcome = request.GET.get('Outcome') if rec.get('Outcome') else "NULL"

            query = f"""EXEC spEVUpdateMeeting 
                        @User = '{user}', @MeetingKey = '{meetingKey}',
                        @Attendee1 = {attendee1}, @Attendee2 = {attendee2}, 
                        @MeetDate = {meetdate}, @MetPicker = {metpicker}, 
                        @BBTID = {bbtid}, @Outcome = {outcome};
                    """

            with connection.cursor() as cursor:
                cursor.execute(query)
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        
        
class FMPExtendLockViewSet(APIView):
    def post(self, request):
        user = request.GET.get('User')
        uid = request.GET.get('UID')
        date = request.GET.get('Date')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spManualExtendFruitLock @User = %s, @UID = %s, @Date = %s", [user, uid, date])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FMPEvSeasonHistoryViewSet(APIView):
    def get(self, request):
        user = request.GET.get('User')

        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT ID, SeasonID, Name, CTOpen, Yr,
                        F, M, PP, P, FE, ABB, CCT, AddedAt
                    FROM dbo.SeasonHistoryTable
                    ORDER BY CTOpen
                """)
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            # JsonResponse's encoder writes CTOpen as 'YYYY-MM-DD', which the page parses.
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FMPEvGroupPerformanceViewSet(APIView):
    def get(self, request):
        user = request.GET.get('User')

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC dbo.spEVGroupPerformance")

                # The temp-table steps run under SET NOCOUNT ON, so the final SELECT
                # should be the first result set. Stepping past anything without
                # columns keeps this working if someone drops the NOCOUNT later.
                while cursor.description is None and cursor.nextset():
                    pass

                if cursor.description is None:
                    return Response([], status=status.HTTP_200_OK)

                result = [dict(zip([column[0] for column in cursor.description], record))
                          for record in cursor.fetchall()]

            # Points are DECIMAL in SQL and arrive as Decimal, which DRF writes as a
            # string ("3.50"). The page converts with Number(), so that is fine as is.
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class FMPEvTGWPerformanceViewSet(APIView):
    def get(self, request):
        user = request.GET.get('User')

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC dbo.spEVTGWPerformance")

                # Step past any result without columns (only possible if the
                # procedure ever loses its SET NOCOUNT ON).
                while cursor.description is None and cursor.nextset():
                    pass

                if cursor.description is None:
                    return Response([], status=status.HTTP_200_OK)

                result = [dict(zip([column[0] for column in cursor.description], record))
                          for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class FMPEvFruitReportViewSet(APIView):
    def get(self, request):
        user = request.GET.get('User')

        # Empty or junk Ssn falls back to the procedure's default season.
        try:
            ssn = int(request.GET.get('Ssn') or 0) or None
        except (TypeError, ValueError):
            ssn = None

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC dbo.spEVFruitReport @Ssn = %s", [ssn])

                # Collect every result set that has columns, in order.
                sets = []
                while True:
                    if cursor.description is not None:
                        columns = [column[0] for column in cursor.description]
                        sets.append([dict(zip(columns, record)) for record in cursor.fetchall()])
                    if not cursor.nextset():
                        break

            return Response({
                'rows':    sets[0] if len(sets) > 0 else [],
                'seasons': sets[1] if len(sets) > 1 else [],
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FMPEvLeafCompetitionViewSet(APIView):
    def get(self, request):
        user = request.GET.get('User')

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC dbo.spEVLeafCompetition")

                # Step past any result without columns (only possible if the
                # procedure does not SET NOCOUNT ON).
                while cursor.description is None and cursor.nextset():
                    pass

                if cursor.description is None:
                    return Response([], status=status.HTTP_200_OK)

                result = [dict(zip([column[0] for column in cursor.description], record))
                          for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# -----------------------------------------------------------------------------
# 2. urls.py — next to evTGWPerformance/
# -----------------------------------------------------------------------------

#   path('evLeafCompetition/', FMPEvLeafCompetitionViewSet.as_view(), name='evLeafCompetition'),
