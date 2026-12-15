from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from django.db import connection
from .sql_values import text, lit

import json
import pandas as pd

# Create your views here.
        
class GetMemberViewSet(APIView):
    # Sign-in reads the username and password from the POST body. GET, with
    # them in the web address where logs keep them, still works only until
    # the app calling sepExamGetMember/ sends a POST; then delete get().
    def get(self, request):
        return self.login(request.GET)

    def post(self, request):
        return self.login(request.data)

    def login(self, source):
        username = source.get('username')
        password = source.get('password')
        
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spSeptExamAppsScriptLogin @Username = %s, @Password = %s",[username, password])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            if len(result) == 0:
                return Response({'error': 'Unauthorized Access'}, status=status.HTTP_401_UNAUTHORIZED)
            
            return Response(result, status=status.HTTP_200_OK)
        
        except Exception as e:
            print(str(e))
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetGroupViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        examid = request.GET.get('eid')
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT M.*, E.Score, E.Reason, E.ReportDate "
                               "FROM MembersGetSeptExamGrpFunction(%s) M "
                               "LEFT JOIN (Select * From SeptExamResultsTable WHERE ExamID = %s) E ON E.UID = M.UID "
                               "ORDER BY GID, Pos, ID", [uid, lit(examid)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class GetMyGroupViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        examid = request.GET.get('eid')
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT M.*, E.Score, E.Reason, E.ReportDate "
                               "FROM MembersGetMyGroupFunction(%s) M "
                               "LEFT JOIN (Select * From SeptExamResultsTable WHERE ExamID = %s) E ON E.UID = M.UID "
                               "ORDER BY GID, Pos, ID", [uid, lit(examid)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class UpdateExamScoreViewSet(APIView):
    def post(self, request):
        data = request.data
        uid = data.get('uid')
        score = data.get('score')
        examid = data.get('examid')
        reporter = data.get('reporter')
        reason = data.get('reason')

        try:
            with connection.cursor() as cursor:
                
                cursor.execute("EXEC spSeptExamReportScore @ExamID = %s, @UID = %s, @Score = %s, @Reason = %s, @Reporter = %s",
                               [lit(examid), text(uid), lit(score), text(reason), text(reporter)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class UpdateExamScoreSheetsViewSet(APIView):
    def post(self, request):
        data = request.data
        evid = data.get('evid')
        score = data.get('score')
        examid = data.get('examid')
        reporter = data.get('reporter')
        reason = data.get('reason')

        try:
            with connection.cursor() as cursor:
                
                cursor.execute("EXEC spSeptExamReportScore @ExamID = %s, @EVID = %s, @Score = %s, @Reason = %s, @Reporter = %s",
                               [lit(examid), text(evid), lit(score), text(reason), text(reporter)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        