from django.shortcuts import get_object_or_404, render
from django.http import Http404
from rest_framework.decorators import api_view
from ddd.utils import decode_jwt

from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from django.db import connection
from .sql_values import text

import json
import pandas as pd

# Create your views here.
        
class GetMemberViewSet(APIView):
    # Sign-in reads the username and password from the POST body. GET, with
    # them in the web address where logs keep them, still works only until
    # the app calling closureGetMember/ sends a POST; then delete get().
    def get(self, request):
        return self.login(request.GET)

    def post(self, request):
        return self.login(request.data)

    def login(self, source):
        username = source.get('username')
        password = source.get('password')
        
        try:
            with connection.cursor() as cursor:
                cursor.execute("Select UID, PREFERRED_NAME as 'Name' From MemberData "
                               "Where BBT = 1 And Username = %s And Password = %s "
                               "AND UID IN (Select BBT_ID From PrevSsnStudentsView)",
                               [username, password])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            if len(result) == 0:
                return Response({'error': 'Unauthorized Access'}, status=status.HTTP_401_UNAUTHORIZED)
            
            return Response(result, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetStudentsViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        print(uid)
        try:
            with connection.cursor() as cursor:
                cursor.execute("Select UID, FruitName, Stat_Abbr From PrevSsnStudentsView "
                               "WHERE BBT_ID = %s And Stat_Abbr != 'FA'", [uid])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class ReportStudentViewSet(APIView):
    def post(self, request):
        fid = request.data['fid']
        uid = request.data['uid']
        reason = request.data['reason']
        description = request.data['description']
        
        print(reason)
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBReportFortnightFallen "
                               "@UID = %s, @Reason = %s, @ReasonCategory = %s, @Reporter = %s",
                               [text(fid), text(description), text(reason), text(uid)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
