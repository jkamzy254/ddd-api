from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from django.db import connection
from .sql_values import text, lit

import json
import re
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
                cursor.execute("EXEC spBBAppsScriptLogin @Username = %s, @Password = %s", [username, password])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            if len(result) == 0:
                return Response({'error': 'Unauthorized Access'}, status=status.HTTP_401_UNAUTHORIZED)
            
            return Response(result, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetBBTDataViewSet(APIView):
    def get(self, request):
        print(request)
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT UID,ID,Dept,Grp,BBT,P,ACT,INACT,CCT,Total,FE FROM BBTPerformanceSummarizedView ORDER BY GID, Pos, BBT")
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GetCurrentCTDataViewSet(APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetCurrentCTData")
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GetAllActiveCTDataViewSet(APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetAllActiveCTData")
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GetBBViewSet(APIView):
    def get(self, request):
        print(request)
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM BBCurrentList('%','%')")
                bbrecs = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(bbrecs, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GetCurrentCTsViewSet(APIView):
    def get(self, request):
        print(request)
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetCurrentCTSummary")
                ctrecs = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(ctrecs, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class CheckBBTTransferViewSet(APIView):
    def get(self, request):
        bbt = request.GET.get('BBT')
        fishnum = request.GET.get('FishNum')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBCheckBBTTransferDets @BBTID = %s, @FishNum = %s", [lit(bbt), lit(fishnum)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class BBTransferBBTViewSet(APIView):
    def post(self, request):
        print(request.data)
        data = request.data
        bbt = data.get('BBT')
        fishnum = data.get('FishNum')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTransferBBT @BBTID = %s, @FishNum = %s", [lit(bbt), lit(fishnum)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class CheckCTTransferViewSet(APIView):
    def get(self, request):
        ssn = request.GET.get('Ssn')
        fishnum = request.GET.get('FishNum')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBCheckCTTransferDets @Ssn = %s, @FishNum = %s", [lit(ssn), lit(fishnum)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class BBTransferCenterViewSet(APIView):
    def post(self, request):
        data =request.data
        ssn = data.get('Ssn')
        uid = data.get('UID')
        sft = data.get('SFT')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBTransferCenter @NewSsn = %s, @UID = %s, @SFT = %s",
                               [lit(ssn), text(uid), text(sft)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
        
class UpdateCCTEduViewSet(APIView):
    def post(self, request):
        data =request.data
        uid = data.get('UID')
        ctcard = data.get('CTCard')
        ctsched = data.get('CTSched')
        proceed = data.get('Proceed')

        try:
            with connection.cursor() as cursor:
                
                cursor.execute("EXEC spBBUpdateCCTEdu @UID = %s, @CTCard = %s, @CTSched = %s, @NotProceeding = %s",
                               [text(uid), text(ctcard), lit(ctsched), lit(proceed)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
        
class GetBTMFMPViewSet(APIView):
    def get(self, request):
        print(request)
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    DECLARE @CurrDate DATE = CAST((SELECT SYSDATETIMEOFFSET() AT TIME ZONE 'AUS Eastern Standard Time') AS DATE);
                    DECLARE @Date DATE = CASE
                        WHEN DATEPART(WEEKDAY, @CurrDate) BETWEEN 2 AND 4 THEN (SELECT DATEADD(wk, DATEDIFF(wk,0,@CurrDate)-1, 3))
                        ELSE (SELECT DATEADD(wk, DATEDIFF(wk,0,@CurrDate), 3))
                    END;
                    DECLARE @SsnStart DATE = (
                        SELECT MIN(StartDate) FROM EVSeason 
                        WHERE StartDate <= (SELECT SYSDATETIMEOFFSET() AT TIME ZONE 'AUS Eastern Standard Time') 
                        AND ClosingDate >= (SELECT SYSDATETIMEOFFSET() AT TIME ZONE 'AUS Eastern Standard Time')
                    );
                    SELECT M.Group_IMWY, GI.Grp, M.Name, 
                    (Select COUNT(*) From FruitData Where F_TIME >= @SsnStart And (F1_ID = M.UID Or F2_ID = M.UID)) 'FS', 
                    (Select COUNT(*) From FruitData Where M_TIME >= @SsnStart And (Attendee_1_ID = M.UID Or Attendee_2_ID = M.UID)) 'MS', 
                    (Select COUNT(*) From FruitData Where P_TIME >= @SsnStart And (L1_ID = M.UID Or L2_ID = M.UID)) 'PS',
                    (Select COUNT(*) From FruitData Where F_TIME > @Date And (F1_ID = M.UID Or F2_ID = M.UID)) 'FW', 
                    (Select COUNT(*) From FruitData Where M_TIME > @Date And (Attendee_1_ID = M.UID Or Attendee_2_ID = M.UID)) 'MW', 
                    (Select COUNT(*) From FruitData Where P_TIME > @Date And (L1_ID = M.UID Or L2_ID = M.UID)) 'PW'
                    FROM MemberData M 
                    LEFT JOIN (Select * From GroupLog Where EndDate IS NULL) G ON G.UID = M.UID
                    LEFT JOIN GroupInfo GI ON GI.GID = G.GID
                    WHERE ID IN 
                    (   
                        334, 599, 936, 337, 536, 938, 712, 655, 283, 350, 905, 423, 
                        291, 569, 575, 256, 886, 171, 612, 1027, 1028, 1013, 1050, 
                        1076, 1054, 1046, 1021, 1024, 1049, 1017, 1015, 983, 
                        436, 456, 985, 1022, 540, 999, 547
                    )
                    ORDER By G.GID, M.Internal_Position            
                """)
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetBBNotFallenViewSet(APIView):
    def post(self, request):
        print(request.data['season'])
        data = int(float(request.data['season']))
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT M.Group_IMWY 'Dept', GI.Grp 'Group', M.Name, B.FruitName FROM BBData B
                    LEFT JOIN MemberData M ON B.BBT_ID = M.UID
                    LEFT JOIN (Select * From GroupLog Where EndDate IS NULL) G ON G.UID = M.UID
                    LEFT JOIN GroupInfo GI ON GI.GID = G.GID
                    WHERE Season = {0} AND Stat_Abbr NOT IN ('CCT','FA')
                    ORDER By G.GID, M.Internal_Position
                """.format(data))
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetCurrentCCTViewSet(APIView):
    def post(self, request):
        print(request.data['season'])
        data = int(float(request.data['season']))
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT M.Group_IMWY 'Dept', GI.Grp 'Group', M.Name, B.FruitName FROM BBData B
                    LEFT JOIN MemberData M ON B.BBT_ID = M.UID
                    LEFT JOIN (Select * From GroupLog Where EndDate IS NULL) G ON G.UID = M.UID
                    LEFT JOIN GroupInfo GI ON GI.GID = G.GID
                    WHERE Season = {0} AND Stat_Abbr = 'CCT'
                    ORDER By G.GID, M.Internal_Position
                """.format(data))
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetCCTInactiveViewSet(APIView):
    def post(self, request):
        print(request.data['season'])
        data = int(float(request.data['season']))
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT CONCAT(MB.Group_IMWY,' - ',CASE WHEN MB.Group_IMWY IN ('D1','D2','D3','D4','D5','D6','D7') THEN CONCAT('G',MB.MemberGroup) ELSE MB.MemberGroup END) 'BBT Grp', 
                        MB.PREFERRED_NAME 'BBT', B.FruitName 'Student', CAST(B.LastUpdate AS DATE) 'Last Class Date', B.Last_Topic 'Last Topic',
                        CONCAT('(',CASE WHEN M1.Group_IMWY IN ('D1','D2','D3','D4','D5','D6','D7') THEN CONCAT('G',M1.MemberGroup) ELSE M1.MemberGroup END, ') ', M1.PREFERRED_NAME) 'L1', 
                        CASE WHEN L2_ID IS NULL THEN '' ELSE CONCAT('(',CASE WHEN M2.Group_IMWY IN ('D1','D2','D3','D4','D5','D6','D7') THEN CONCAT('G',M2.MemberGroup) ELSE M2.MemberGroup END, ') ', M2.PREFERRED_NAME) END AS 'L2'
                    FROM BBData B 
                    LEFT JOIN CtCardData C ON B.UID = C.UID
                    LEFT JOIN MembersFull M1 ON B.L1_ID = M1.UID
                    LEFT JOIN MembersFull M2 ON B.L2_ID = M2.UID
                    LEFT JOIN MembersFull MB ON B.BBT_ID = MB.UID
                    WHERE B.Season = {0} AND B.Stat_Abbr = 'CCT' AND B.Status = 'Missed Education'
                    ORDER BY [BBT Grp]
                """.format(data))
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetPotentialBTMViewSet(APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("spBBGetPotentialBTM")
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class GetCurrentCTBBTDataViewSet(APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT B.* FROM BBTPerformanceView B
                    LEFT JOIN MemberData BBT ON BBT.UID = B.UID
                    LEFT JOIN (Select * From GroupLog Where EndDate IS NULL) GL ON GL.UID = B.UID
                    LEFT JOIN GroupInfo GI ON GL.GID = GI.GID
                    ORDER BY GI.GID, Internal_Position
                """)
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
              
class GetBTMListViewSet(APIView):
    def get(self, request):
        btm = request.GET.get('btm')
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM BTMBBListFunction(%s)", [btm])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)        
        

class GetCurrentCTPerLeafViewSet(APIView):
    def get(self, request):
        season = request.GET.get('season')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spSheetCurrentCTPerLeaf %s", [lit(season)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GetPViewSet(APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        bbt.Group_IMWY Dept, bbt.MemberGroup Grp, 
                        bbt.PREFERRED_NAME BBT, FishName Fruit, 
                        P_TIME PickDate, ISNULL(FE_Date,DATEADD(DAY, 6, P_TIME))FE_Deadline
                    FROM FruitData f
                    LEFT JOIN MemberData bbt ON bbt.UID = f.BBT_ID
                    LEFT JOIN ScottFEData fe ON fe.UID = f.UID
                    LEFT JOIN BBData b ON b.UID = f.UID
                    WHERE b.Season = (SELECT dbo.seasonid())
                    ORDER BY LEN(MemberGroup), Grp, BBT, P_TIME
                    """)
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GetBTMFruitsViewSet(APIView):
    def get(self, request):
        btm = request.GET.get('btm')
        ssn = request.GET.get('season')
        try:
            with connection.cursor() as cursor:
                cursor.execute("spGetBTMFruits @BTM = '{0}', @SSN = {1}".format(btm, ssn))
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        
class GetBBTMasterListViewSet(APIView):
    def get(self, request):
        print(request)
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetBBTMasterList")
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class UpdateBBTMasterListViewSet(APIView):
    def post(self, request):
        print(json.loads(request.body))
        data = json.loads(request.body)
        newData = []

        try:
            with connection.cursor() as cursor:
                for item in data:
                    UID = item['UID']
                    BTM = item['BTM']
                    Status = item['Status']
                    
                    cursor.execute("EXEC spBBUpdateBBTStatus @UID = {0}, @BTM = '{1}', @Status = {2}".format(UID, BTM, Status))
                    result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                    newData.extend(result)
                if len(newData) == len(data):
                    return Response("Success", status=status.HTTP_200_OK)
                else:
                    return Response("Check the data", status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GetDenomEthnicViewSet(APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT Group_IMWY, Name, FruitName, Denomination, Nationality FROM BBGetDenominationsView ORDER BY GID, Internal_Position")
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]
                
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class GetCTAttendanceViewSet(APIView):
    def post(self, request):
        ssn = request.data['ssn']
        print(ssn)
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetCTAttendance %s", [lit(ssn)])
                result = [dict(zip([column[0] for column in cursor.description], record)) for record in cursor.fetchall()]

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
  

            
def fetch_rows(cursor):
    """Rows as dicts; [] when the statement returned no result set."""
    if cursor.description is None:
        return []
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, record)) for record in cursor.fetchall()]


# --- changed: parameterised ------------------------------------------------------

class UpdateBBTStatusViewSet(APIView):
    def post(self, request):
        data = request.data
        uid = data.get('UID')
        btm = data.get('BTM')
        bb_status = data.get('Status')

        if not uid or not btm or not bb_status:
            return Response({'error': 'UID, BTM and Status are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spBBUpdateBBTStatus @UID = %s, @BTM = %s, @Status = %s",
                    [uid, str(btm), bb_status]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- changed: parameterised (the UID used to go in unquoted) ---------------------

class GetCurrentCCTUIDViewSet(APIView):
    def get(self, request):
        uid = request.GET.get('UID')
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetCurrentCCTUID %s", [uid])
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- BTMs tab -------------------------------------------------------------------

class EduGetBTMListViewSet(APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                # ID, Name, StartDate, EndDate, Is_Active, GGN, GGNName, GGNSince, Learning, Teaching
                cursor.execute("EXEC spBBGetBTMList")
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EduCreateBTMViewSet(APIView):
    def post(self, request):
        data = request.data
        user = data.get('User')
        btm_name = (data.get('BTMName') or '').strip()
        btm_start = data.get('BTMStart')     # yyyy-mm-dd
        ggn = (data.get('GGN') or '').strip() or None   # UID

        if not btm_name or not btm_start:
            return Response({'error': 'BTM name and start date are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM BTMListTable WHERE Name = %s", [btm_name])
                if cursor.fetchone():
                    return Response({'error': f'BTM {btm_name} already exists.'}, status=status.HTTP_409_CONFLICT)

                cursor.execute(
                    "EXEC spEduDeptCreateBTM @User = %s, @Name = %s, @Start = %s, @GGN = %s",
                    [user, btm_name, btm_start, ggn]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- fixed: the old version was missing the comma before @Name ---------------------

class EduUpdateBTMViewSet(APIView):
    def post(self, request):
        data = request.data
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spEduDeptUpdateBTM @User = %s, @ID = %s, @Name = %s, @Start = %s, @End = %s, @GGN = %s",
                    [data.get('User'), data.get('BTMID'), data.get('BTMName'),
                     data.get('BTMStart'), data.get('BTMEnd') or None,
                     (data.get('GGN') or '').strip() or None]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- Add member tab -----------------------------------------------------------------

class EduGetPotentialBTMViewSet(APIView):
    def get(self, request):
        user = request.GET.get('User')
        evid = request.GET.get('EVID', '')
        if not evid.isdigit():
            return Response({'error': 'Member ID must be a number.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spEduDeptGetPotentialBTM @User = %s, @EVID = %s", [user, int(evid)])
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# fixed: was a GET reading request.data, so UID / BTMID always arrived empty.
class EduAddBTMMemberViewSet(APIView):
    def post(self, request):
        data = request.data
        user = data.get('User')
        uid = data.get('UID')
        btm_id = data.get('BTMID')
        level = data.get('Level') or 'BTM'   # 'Learning' = material only, cannot teach yet

        if not uid or not btm_id:
            return Response({'error': 'UID and BTMID are required.'}, status=status.HTTP_400_BAD_REQUEST)
        if level not in ('BTM', 'Learning'):
            return Response({'error': 'Level must be BTM or Learning.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spEduDeptAddBTMMember @User = %s, @UID = %s, @BTMID = %s, @Level = %s",
                    [user, uid, int(btm_id), level]
                )
                # The procedure returns nothing, so read back the entry it just wrote.
                cursor.execute("SELECT TOP 1 * FROM BBTLog WHERE UID = %s ORDER BY StartDate DESC, ID DESC", [uid])
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class EduGetStudentViewSet(APIView):
    """Open Bible studies for one phone number, with their reports (BBGetStudentFunction)."""

    def get(self, request):
        phone = ''.join(ch for ch in request.GET.get('Phone', '') if ch.isdigit())
        if not phone:
            return Response({'error': 'Phone number must contain digits.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                # The exception join is done in SQL, not Python: SQL Server ignores
                # trailing spaces and case when comparing UIDs, a Python dict does not.
                cursor.execute(
                    """
                    SELECT S.*,
                           E.ID AS ExcID, E.Timestamp AS ExcTimestamp,
                           E.Reason AS ExcReason, E.Reporter AS ExcReporter
                    FROM dbo.BBGetStudentFunction(%s) S
                    LEFT JOIN BBExceptionTable E ON E.UID = S.UID
                    """,
                    [int(phone)]
                )
                result = fetch_rows(cursor)

            for row in result:
                # FOR JSON PATH comes back as a string; send it on as a list.
                raw = row.get('BBReports')
                row['BBReports'] = json.loads(raw) if raw else []

                exc = {k: row.pop('Exc' + k) for k in ('ID', 'Timestamp', 'Reason', 'Reporter')}
                row['Exception'] = exc if exc['ID'] is not None else None

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EduAddBBExceptionViewSet(APIView):
    """Puts a student on BBExceptionTable (spBBAddException); returns their exception row."""

    def post(self, request):
        data = request.data
        uid = data.get('UID')
        reporter = data.get('User')

        if not uid or not reporter:
            return Response({'error': 'UID and User are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spBBAddException @UID = %s, @Reason = %s, @Reporter = %s",
                    [uid, data.get('Reason') or None, reporter]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- CT attendance ------------------------------------------------------------------

class EduGetCTAttendanceViewSet(APIView):
    """spBBGetCTAttendance: one row per CT student with Day1..Day6 attendance."""

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetCTAttendance")
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# --- Weekly BB ----------------------------------------------------------------------

class EduGetWeeklyBBViewSet(APIView):
    """spBBGetWeeklyBB: P / NP / FE / ABB / IBB per week of the current Melbourne season."""

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetWeeklyBB")
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- Season performance -------------------------------------------------------------

def next_rows(cursor):
    """Rows of the next result set that has columns, skipping any row-count-only sets."""
    while cursor.nextset():
        if cursor.description is not None:
            return fetch_rows(cursor)
    return []


class EduGetBBTSeasonPerformanceViewSet(APIView):
    """
    spBBGetBBTSeasonPerformance: CCTs per BBT over the last six seasons.
    seasons lists the season columns in order; each bbts row carries one count per season,
    keyed by that season's Col (its NickName).
    """

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetBBTSeasonPerformance")
                seasons = fetch_rows(cursor)
                bbts = next_rows(cursor)

            return Response({'seasons': seasons, 'bbts': bbts}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- CT report ----------------------------------------------------------------------

class EduGetCTExpectedAttendanceViewSet(APIView):
    """
    spBBGetCTExpectedAttendance: expected vs attended points per group, per class, Day1..Day6.
    groups is the per-group rows, days the student head-counts per class per day (with
    each class's Season), seasons one row per season (title and grouping date for the
    printable report, which is split by season), and participation the members with fruit
    expected / attending per season per group.
    """

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetCTExpectedAttendance")
                groups = fetch_rows(cursor)
                days = next_rows(cursor)
                seasons = next_rows(cursor)
                participation = next_rows(cursor)

            return Response({'groups': groups, 'days': days, 'seasons': seasons, 'participation': participation},
                            status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def sp_message(error):
    """The text of a THROW 5xxxx from a procedure, or None for any other error."""
    match = re.search(r'\[SQL Server\]([^\[]+?)\s*\(5\d{4}\)', str(error))
    return match.group(1).strip() if match else None

class EduEndBBTLicenseViewSet(APIView):
    """
    spBBEndBBTLicense: ends a BBT's licence by dating their open BBTLog record (status
    untouched), or with Reopen clears that end date again. Returns the latest BBTLog row.
    """

    def post(self, request):
        data = request.data
        uid = data.get('UID')
        if not uid:
            return Response({'error': 'UID is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "EXEC spBBEndBBTLicense @UID = %s, @EndDate = %s, @Reopen = %s",
                    [uid, data.get('EndDate') or None, 1 if data.get('Reopen') else 0]
                )
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            message = sp_message(e)
            if message:
                return Response({'error': message}, status=status.HTTP_400_BAD_REQUEST)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- Fallen report ------------------------------------------------------------------

class EduGetFallenBBsViewSet(APIView):
    """
    spBBGetFallenBBs: every fallen record in one Melbourne season (rows), and the seasons
    the report can switch between (seasons, newest first, Selected = the one in rows).
    Ssn is optional; left out it is the current season.
    """

    def get(self, request):
        ssn = request.GET.get('Ssn', '')
        if ssn and not ssn.isdigit():
            return Response({'error': 'Ssn must be a season ID.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetFallenBBs @Ssn = %s", [int(ssn) if ssn else None])
                rows = fetch_rows(cursor)
                seasons = next_rows(cursor)

            return Response({'rows': rows, 'seasons': seasons}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- Transfer seasons ---------------------------------------------------------------

class EduGetTransferSeasonsViewSet(APIView):
    """
    spBBGetTransferSeasons: every season that has not closed yet, across all groups —
    the destination list on the Transfer page's centre transfer.
    """

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetTransferSeasons")
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- GGN + Learning (BTM_GGN_and_Learning.sql) --------------------------------------

class EduGetGGNListViewSet(APIView):
    """spBBGetGGNList: members who can lead a BTM (TGWPositionLog TID 3, PID >= 200)."""

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetGGNList")
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EduGetLearnersViewSet(APIView):
    """spBBGetLearners: open 'Learning' records (UID, StartDate, BTMID, BTMNo)."""

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBGetLearners")
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EduStartTeachingViewSet(APIView):
    """spBBStartTeaching: every 'Learning' member of one BTM moves to 'BTM' (can teach)."""

    def post(self, request):
        data = request.data
        btm_id = str(data.get('BTMID') or '')
        if not btm_id.isdigit():
            return Response({'error': 'BTMID is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with connection.cursor() as cursor:
                cursor.execute("EXEC spBBStartTeaching @User = %s, @BTMID = %s", [data.get('User'), int(btm_id)])
                result = fetch_rows(cursor)

            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# --- urls.py ------------------------------------------------------------------------
#
#   path('eduBBTEndLicense/',      EduEndBBTLicenseViewSet.as_view()),
#   path('eduBBTGetBTMList/',      EduGetBTMListViewSet.as_view()),
#   path('eduBBTCreateBTM/',       EduCreateBTMViewSet.as_view()),
#   path('eduBBTUpdateBTM/',       EduUpdateBTMViewSet.as_view()),
#   path('eduBBTGetPotentialBTM/', EduGetPotentialBTMViewSet.as_view()),
#   path('eduBBTAddBTMMember/',    EduAddBTMMemberViewSet.as_view()),
#   path('eduBBTGetStudent/',      EduGetStudentViewSet.as_view()),
#   path('eduBBTAddException/',    EduAddBBExceptionViewSet.as_view()),
#   path('eduBBTGetCTAttendance/', EduGetCTAttendanceViewSet.as_view()),
#   path('eduBBTGetWeeklyBB/',     EduGetWeeklyBBViewSet.as_view()),
#   path('eduBBTGetBBTSeasonPerformance/', EduGetBBTSeasonPerformanceViewSet.as_view()),
#   path('eduBBTGetCTExpectedAttendance/', EduGetCTExpectedAttendanceViewSet.as_view()),
#   path('eduBBTGetFallenBBs/',    EduGetFallenBBsViewSet.as_view()),
#
# eduBBTUpdateStatus/ and eduBBTGetCurrentCCT/ keep their existing routes.
# If eduBBTGetCurrentCCT/ points at a different view, add the BLTDone / InterviewDT /
# InterviewDone columns to whatever it returns — the CCT page reads those keys.
