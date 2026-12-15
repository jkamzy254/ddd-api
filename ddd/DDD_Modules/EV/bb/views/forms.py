from django.shortcuts import render
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from rest_framework.decorators import api_view

    
from rest_framework.response import Response
from rest_framework.exceptions import AuthenticationFailed
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.viewsets import ViewSet, ModelViewSet
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from django.db import connection
import datetime, json, pandas as pd
from azure.storage.blob import BlobServiceClient
import os
from dotenv import load_dotenv, find_dotenv
from ddd.utils import decode_jwt

load_dotenv(find_dotenv())

# Create your views here.


class BBFormAddBBReportViewSet(APIView):
    def post(self, request):
        form = request.data
        token = decode_jwt(request)

        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    EXEC spBBReportAdd
                    @BBT = %s,
                    @Topic = %s,
                    @ClassDate = %s,
                    @Label = %s,
                    @NextDate = %s,
                    @CTSched = %s,
                    @Reaction = %s,
                    @FKey = %s,
                    @AdditionalInfo = %s
                """, [
                    token['UID'],
                    form['bbTopic'],
                    form['bbDate'],
                    form.get('bbCCT', ''),  # Default to empty string if not provided
                    form['bbNextDate'],
                    form.get('bbCTDays', ''),  # Default to empty string if not provided
                    form['reaction'],
                    form['fruitId'],
                    form.get('notes', '')  # Default to empty string if not provided
                ])
                fp_rec = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            return Response(fp_rec, status=status.HTTP_200_OK)

        except Exception as e:
            print(str(e))
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def _first_row(cursor):
    """First row of the cursor's current result set as a dict, or None if it's empty."""
    if cursor.description is None:
        return None
    columns = [col[0] for col in cursor.description]
    row = cursor.fetchone()
    return dict(zip(columns, row)) if row else None


class BBFormAddFallenViewSet(APIView):
    def post(self, request):
        form = request.data
        token = decode_jwt(request)

        if not form.get('UID') or not form.get('allReasons'):
            return Response({'error': 'UID and allReasons are required'},
                            status=status.HTTP_400_BAD_REQUEST)

        def text(key):
            # Missing or empty fields become '' (same as the old `data.x ? ... : ''`)
            return form.get(key) or ''

        # (stored procedure parameter, value). The parameters are named, so order doesn't matter.
        params = [
            ('UID',                  form['UID']),
            ('BBTID',                token['UID']),
            ('AllReasons',           form['allReasons']),
            ('sFaEnvMain',           text('mainReason')),
            ('ScheduleReasons',      text('schedAllReasons')),
            ('ScheduleMain',         text('schedMainReason')),
            ('EnvironmentReasons',   text('famAllReasons')),
            ('EnvironmentMain',      text('famMainReason')),
            ('InterestReasons',      text('intAllReasons')),
            ('DisagreeReasons',      text('disAllReasons')),
            ('MentalCondition',      text('mental')),
            ('MigrationType',        text('migration')),
            ('MigrationReason',      text('migrationReason')),
            ('WrongIntention',       text('intention')),
            ('FinancialReasons',     text('finAllReasons')),
            ('Understanding',        text('understanding')),
            ('SexialityOrientation', text('sexuality')),
            ('UnknownData',          text('unkAllReasons')),
            ('MainReasonDetails',    text('mainReasonElaborated')),
            ('VisaDuration',         text('investment')),
            ('Preventable',          text('preventable')),
            ('PreventHow',           text('howPrevent')),
        ]
        sql = 'EXEC dbo.spBBFallenAddReport ' + ', '.join(f'@{name} = %s' for name, _ in params)

        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, [value for _, value in params])

                # The procedure returns three result sets, in this order
                report = _first_row(cursor)
                cursor.nextset()
                fish = _first_row(cursor)
                cursor.nextset()
                bb_data = _first_row(cursor)

            # Same shape the Node version returned, so the frontend needs no changes
            return Response({'report': report, 'fish': fish, 'bbData': bb_data},
                            status=status.HTTP_200_OK)

        except Exception as e:
            print(str(e))
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class BBFormEditBBReportViewSet(APIView):
    def post(self, request):
        form = request.data
        token = decode_jwt(request)

        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    EXEC spBBReportEdit
                    @RepId = %s,
                    @BBT = %s,
                    @Topic = %s,
                    @ClassDate = %s,
                    @Label = %s,
                    @NextDate = %s,
                    @CTSched = %s,
                    @Reaction = %s,
                    @FKey = %s,
                    @AdditionalInfo = %s
                """, [
                    form.get('repId'),
                    token['UID'],
                    form.get('bbTopic'),
                    form.get('bbDate'),
                    form.get('bbCCT'),
                    form.get('bbNextDate'),
                    form.get('bbCTDays'),
                    form.get('reaction'),
                    form.get('fruitId'),
                    form.get('notes')
                ])
                fp_rec = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            return Response(fp_rec, status=status.HTTP_200_OK)

        except Exception as e:
            print(str(e))
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# Django View to get an issue by its ID
class FMPGetFruitProfileViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        
        try:
            token = decode_jwt(request)   
            with connection.cursor() as cursor:
                cursor.execute("EXEC spFMPGetFruitProfile '{0}'".format(uid))
                fp_rec = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            return Response(fp_rec, status=status.HTTP_200_OK)
        
        except Exception as e:
            # Handle exceptions here, e.g., logging or returning an error response
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# Django View to get an issue by its ID
class FMPGetFPSeasonHistoryViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        
        try:
            token = decode_jwt(request)   
            with connection.cursor() as cursor:
                cursor.execute("EXEC spFMPGetFPSeasonHistory '{0}'".format(uid))
                fp_rec = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            return Response(fp_rec, status=status.HTTP_200_OK)
        
        except Exception as e:
            # Handle exceptions here, e.g., logging or returning an error response
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class FMPGetFPPreviousFruitHistoryViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        
        try:
            token = decode_jwt(request)   
            with connection.cursor() as cursor:
                cursor.execute("EXEC spFMPGetFPPreviousFruitHistory '{0}'".format(uid))
                fp_rec = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            return Response(fp_rec, status=status.HTTP_200_OK)
        
        except Exception as e:
            # Handle exceptions here, e.g., logging or returning an error response
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

# Django View to get an issue by its ID
class FMPGetFPBBSummaryViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        
        try:
            token = decode_jwt(request)   
            with connection.cursor() as cursor:
                cursor.execute("EXEC spFMPGetFPBBSummary '{0}'".format(uid))
                fp_rec = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            return Response(fp_rec, status=status.HTTP_200_OK)
        
        except Exception as e:
            # Handle exceptions here, e.g., logging or returning an error response
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

# Django View to get an issue by its ID
class FMPGetFPBBHistoryViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('uid')
        
        try:
            token = decode_jwt(request)   
            with connection.cursor() as cursor:
                cursor.execute("EXEC spFMPGetFPBBHistory '{0}'".format(uid))
                fp_rec = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            return Response(fp_rec, status=status.HTTP_200_OK)
        
        except Exception as e:
            # Handle exceptions here, e.g., logging or returning an error response
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class FMPAssignBBTViewSet(APIView):
    def post(self, request):
        form = request.data
        token = decode_jwt(request)

        try:
            with connection.cursor() as cursor:
                cursor.execute(f"""
                    EXEC spFMPAssignBBT
                    @UID = '{form['UID']}',
                    @BBTs = '{form['BBT_IDS']}'
                """)
                fp_rec = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
            return Response(fp_rec, status=status.HTTP_200_OK)

        except Exception as e:
            print(str(e))
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

