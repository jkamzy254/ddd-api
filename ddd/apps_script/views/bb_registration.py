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
    # the app calling bbRegGetMember/ sends a POST; then delete get().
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
                               "AND UID IN (SELECT BBT_ID FROM BBRegistrationView)",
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
                cursor.execute("Select UID, FruitName, Status From BBRegistrationView WHERE BBT_ID = %s", [uid])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetSuburbsViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetSuburbList %s", [uid])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            
            return Response(result, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class ReportStudentViewSet(APIView):
    def post(self, request):
        data = request.data
        
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBReportStudRegistration "
                               "@UID = %s, @Fname = %s, @Mname = %s, @Lname = %s, @Suburb = %s, "
                               "@English = %s, @DoB = %s, @Gender = %s, @Church = %s, @Period = %s, "
                               "@CtCheck = %s, @PrevCT = %s",
                               [text(data['uid']), text(data['fname']), text(data['mname']),
                                text(data['lname']), text(data['suburb']), text(data['english']),
                                text(data['dob']), text(data['gender']), text(data['church']),
                                lit(data['period']), text(data['ctcheck']), text(data['prevct'])])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

