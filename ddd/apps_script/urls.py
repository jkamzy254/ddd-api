from django.contrib import admin
from django.urls import path, include, re_path
# from . import views
from .views import closure_after_fortnight as caf
from .views import bb_registration as br
from .views import ct_attendance as ca
from .views import hsp as ep
from .views import edu_dept_bbt as eb
from .views import tribe_exam as ex
from .views import sept_exam as se
from .views import mlt as mlt
from .views import ev_dept_admin as ev
from .views import church_regrouping as cr
from .views import ct_class_report as ccr
from .views import ct_weekly_tracker as cwt
from .views import ct_group_transfer as cgt
from .views import ct_session_calendar as csc
from .views import ct_exams as cex
from .views import ct_edu_ev as cee
from .views import bbt
from django.views.generic.base import TemplateView

from django.urls import path
import debug_toolbar


urlpatterns = [
    #Closure After Fortnight
	path('closureGetMember/', caf.GetMemberViewSet.as_view()),
	path('closureGetStudents/', caf.GetStudentsViewSet.as_view()),
	path('closureReportStudent/', caf.ReportStudentViewSet.as_view()),
 
	#BB Registration
	path('bbRegGetMember/', br.GetMemberViewSet.as_view()),
	path('bbRegGetStudents/', br.GetStudentsViewSet.as_view()),
	path('bbRegGetSuburbs/', br.GetSuburbsViewSet.as_view()),
	path('bbRegReportStudent/', br.ReportStudentViewSet.as_view()),
 
	#CT Attendance
	path('ctGetMember/', ca.GetMemberViewSet.as_view()),
	path('ctGetStudentList/', ca.CTGetStudentListViewSet.as_view()),
	path('ctGetWeeklySchedule/', ca.CTGetWeeklyScheduleViewSet.as_view()),
	path('ctGetAttendance/', ca.CTGetAttendanceViewSet.as_view()),
	path('ctGetAttendanceSummary/', ca.CTGetAttendanceSummaryViewSet.as_view()),
	path('ctGetStudHistory/', ca.CTGetStudHistoryViewSet.as_view()),
	path('ctGetStudent/', ca.CTGetStudentViewSet.as_view()),
	path('ctUpdateSchedule/', ca.CTUpdateScheduleViewSet.as_view()),
	path('ctUpdateAttendance/', ca.CTUpdateAttendanceViewSet.as_view()),
	path('ctUpdateStudentStatus/', ca.CTUpdateStudentStatusViewSet.as_view()),
	path('ctSummaryGetAllDays/', ca.CTSummaryGetAllDaysViewSet.as_view()),
	path('ctSummaryGetClass/', ca.CTSummaryGetClassViewSet.as_view()),
	path('ctSummaryGetClassSummary/', ca.CTSummaryGetClassSummaryViewSet.as_view()),
	path('ctGetCCTTransition/', ca.CTGetCCTTransitionViewSet.as_view()),
	path('ctGetTransitionCTDets/', ca.CTGetTransitionCTDetsViewSet.as_view()),
	path('ctUpdateTransitionCT/', ca.UpdateTransitionCTViewSet.as_view()),
    path('ctUpdateStudentName/',   ca.CTUpdateStudentNameViewSet.as_view()),
    path('ctUpdateStudentStage/',  ca.CTUpdateStudentStageViewSet.as_view()),
    path('ctGetInactiveReasons/',  ca.CTGetInactiveReasonsViewSet.as_view()),
    path('ctGetTransferOptions/',  ca.CTGetTransferOptionsViewSet.as_view()),
    path('ctGetTransfers/',        ca.CTGetTransfersViewSet.as_view()),
    path('ctCreateTransfer/',      ca.CTCreateTransferViewSet.as_view()),
    path('ctResolveTransfer/',     ca.CTResolveTransferViewSet.as_view()),
    path('ctTransferRunDue/',      ca.CTTransferRunDueViewSet.as_view()),
    path('ctAdminOverview/',       ca.CTAdminOverviewViewSet.as_view()),
    path('ctStaffCatalogue/',      ca.CTStaffCatalogueViewSet.as_view()),
    path('ctStaffAllocate/',       ca.CTStaffAllocateViewSet.as_view()),
    path('ctCourseSave/',          ca.CTCourseSaveViewSet.as_view()),
    path('ctSessionSave/',         ca.CTSessionSaveViewSet.as_view()),
    path('ctCloseFinished/',       ca.CTCloseFinishedViewSet.as_view()),
    path('ctWeekSummary/',         ca.CTWeekSummaryViewSet.as_view()),
    path('ctScheduleDaySave/',     ca.CTScheduleDaySaveViewSet.as_view()),
    path('ctPastStudents/',        ca.CTPastStudentsViewSet.as_view()),
    path('ctStudentProfile/',      ca.CTStudentProfileViewSet.as_view()),
    path('ctEnrol/',               ca.CTEnrolViewSet.as_view()),
    path('ctClassDetails/',        ca.CTClassDetailsViewSet.as_view()),
    path('ctSessionSchedCancel/',  ca.CTSessionSchedCancelViewSet.as_view()),
    path('ctSchedChangeRunDue/',   ca.CTSchedChangeRunDueViewSet.as_view()),
    path('ctStaffUpcoming/',  	   ca.CTStaffUpcomingViewSet.as_view()),
    path('ctMySessions/',  		   ca.CTMySessionsViewSet.as_view()),
    path('ctSessionStudentSummary/',ca.CTSessionStudentSummaryViewSet.as_view()),
    path('ctTelegramAnswer/', 		ccr.CTTelegramAnswerViewSet.as_view()), # needs X-Sync-Key (Codey worker)
    path('ctClassNote/',           ccr.CTClassNoteViewSet.as_view()),
    path('ctClassReport/',         ccr.CTClassReportViewSet.as_view()),
    path('ctReportReminders/',     ccr.CTReportRemindersViewSet.as_view()),   # needs X-Sync-Key (night jobs by hand)
    # Weekly tracker (sql/40): Attendance > Weekly checklist, Tracker, Calendar
    path('ctTrackerSession/',           cwt.CTTrackerSessionViewSet.as_view()),
    path('ctTrackerMilestones/',        cwt.CTTrackerMilestonesViewSet.as_view()),
    path('ctTrackerRoster/',            cwt.CTTrackerRosterViewSet.as_view()),
    path('ctTrackerMarks/',             cwt.CTTrackerMarksViewSet.as_view()),
    path('ctTrackerMarkSave/',          cwt.CTTrackerMarkSaveViewSet.as_view()),
    path('ctTrackerCheckpointSave/',    cwt.CTTrackerCheckpointSaveViewSet.as_view()),
    path('ctTrackerRunningSessions/',   cwt.CTTrackerRunningSessionsViewSet.as_view()),
    path('ctTrackerRunningLists/',      cwt.CTTrackerRunningListsViewSet.as_view()),
    path('ctTrackerMeetingSummary/',    cwt.CTTrackerMeetingSummaryViewSet.as_view()),
    path('ctTrackerAttendanceSummary/', cwt.CTTrackerAttendanceSummaryViewSet.as_view()),
    path('ctTrackerSeasons/',           cwt.CTTrackerSeasonsViewSet.as_view()),
    path('ctTrackerStandard/',          cwt.CTTrackerStandardViewSet.as_view()),
    path('ctTrackerSessionExtras/',     cwt.CTTrackerSessionExtrasViewSet.as_view()),
    path('ctTrackerStandardSave/',      cwt.CTTrackerStandardSaveViewSet.as_view()),
    path('ctTrackerCalendar/',          cwt.CTTrackerCalendarViewSet.as_view()),
    path('ctTrackerCalendarSessions/',  cwt.CTTrackerCalendarSessionsViewSet.as_view()),
    path('ctTrackerCalendarSave/',      cwt.CTTrackerCalendarSaveViewSet.as_view()),
    path('ctTrackerCopySeason/',        cwt.CTTrackerCopySeasonViewSet.as_view()),
    path('ctGroupTransfer/',            cgt.CTGroupTransferViewSet.as_view()),
    path('ctGroupTransferSave/',        cgt.CTGroupTransferSaveViewSet.as_view()),
    path('ctGroupTransferApply/',       cgt.CTGroupTransferApplyViewSet.as_view()),
    path('ctSessionCalendar/',          csc.CTSessionCalendarViewSet.as_view()),
    path('ctSessionCalendarSave/',      csc.CTSessionCalendarSaveViewSet.as_view()),
    path('ctCalendarTemplates/',        csc.CTCalendarTemplatesViewSet.as_view()),
    path('ctCalendarTemplate/',         csc.CTCalendarTemplateViewSet.as_view()),
    path('ctCalendarTemplateSave/',     csc.CTCalendarTemplateSaveViewSet.as_view()),
    path('ctExams/',                    cex.CTExamsViewSet.as_view()),
    path('ctExamSave/',                 cex.CTExamSaveViewSet.as_view()),
    path('ctExamLevelSave/',            cex.CTExamLevelSaveViewSet.as_view()),
    path('ctEduEv/',                    cee.CTEduEvViewSet.as_view()),
    path('ctEduSave/',                  cee.CTEduSaveViewSet.as_view()),
    path('ctTrackerEvSessions/',        cee.CTTrackerEvSessionsViewSet.as_view()),
    path('ctTrackerEvSummary/',         cee.CTTrackerEvSummaryViewSet.as_view()),
    path('ctEduEvGoals/',               cee.CTEduEvGoalsViewSet.as_view()),
    path('ctEduEvGoalSave/',            cee.CTEduEvGoalSaveViewSet.as_view()),
 
	#HSP
	path('eduGetMember/', ep.GetMemberViewSet.as_view()),
	path('hspGetFolders/', ep.HSPGetFoldersViewSet.as_view()),  
	path('hspGetLogs/', ep.HSPGetLogsViewSet.as_view()),  
	path('hspGetFaves/', ep.HSPGetFavesViewSet.as_view()),   
	path('hspUpdateLogs/', ep.HSPUpdateLogViewSet.as_view()),   
	path('hspUpdateFaves/', ep.HSPUpdateFavesViewSet.as_view()),  
	path('hspGetEdu/', ep.HSPGetActiveEdus.as_view()),   
	path('hspGetGroupAttendance/', ep.HSPGetGroupAttendance.as_view()),  
	path('hspGetMembers/', ep.HSPGetMembers.as_view()), 
	path('hspUpdateAttendance/', ep.HSPUpdateAttendanceViewSet.as_view()),  
	path('hspExamGetGroup/', ep.HSPExamGroupViewSet.as_view()),   
	path('hspExamGetMyGroup/', ep.HSPExamMyGroupViewSet.as_view()),  
	path('hspExamUpdateScore/', ep.HSPExamUpdateScoreViewSet.as_view()),
	path('hspSummary/', ep.HSPSummaryViewSet.as_view()),   
	path('hspGetMaterial/', ep.HSPGetMaterialViewSet.as_view()),
	path('hspFetchFile/', ep.HSPFetchFileViewSet.as_view()), 
	path('hspUploadFile/', ep.HSPUploadFileViewSet.as_view()),     
	path('hspGetSubmissionsInd/', ep.HSPGetSubmissionsIndViewSet.as_view()), 
	path('hspGetSubmissionsAll/', ep.HSPGetSubmissionsAllViewSet.as_view()),  
	path('hspUpdateComment/', ep.HSPUpdateCommentViewSet.as_view()),   
	path('hspGetExpIndSum/', ep.HSPDropInExpIndSumViewSet.as_view()),   
	path('hspGetExpDept/', ep.HSPDropInExpDeptViewSet.as_view()),     
	path('hspGetDeptSubmission/', ep.HSPDeptVidSubmissionViewSet.as_view()),    
	path('hspGetWeeklySessions/', ep.HSPGetEduWeeklySessionsViewSet.as_view()),   
	path('hspGetSessionScores/', ep.HSPGetEduSessionScoresViewSet.as_view()),   
	path('hspGetMWScores/', ep.HSPGetMWScoresViewSet.as_view()),    
	path('hspGetLoyaltyCard/', ep.HSPGetMemberLoyaltyCard.as_view()),    
	path('hspGetTraineeSchedule/', ep.HSPGetTraineeScheduleViewSet.as_view()),    
	path('hspLoyaltyAdminList/',  ep.HSPLoyaltyAdminListViewSet.as_view()),
	path('hspLoyaltySetClaimed/', ep.HSPLoyaltySetClaimedViewSet.as_view()),
	path('hspLoyaltySetRewards/',    ep.HSPLoyaltySetRewardsViewSet.as_view()),
	path('hspMemberLessonDetail/',   ep.HSPMemberLessonDetailViewSet.as_view()),
	path('hspAdminSetAttendance/',   ep.HSPAdminSetAttendanceViewSet.as_view()),
	path('hspExemptList/',           ep.HSPExemptListViewSet.as_view()),
	path('hspSetExempt/',            ep.HSPSetExemptViewSet.as_view()),
	path('hspEduAdminMaterials/',    ep.HSPEduAdminMaterialsViewSet.as_view()),
	path('hspEduAdminGroups/',       ep.HSPEduAdminGroupsViewSet.as_view()),
	path('hspEduAdminSaveMaterial/', ep.HSPEduAdminSaveMaterialViewSet.as_view()),
	path('hspEduAdminSaveGroup/',    ep.HSPEduAdminSaveGroupViewSet.as_view()),
	path('hspTraineeBlock/',            ep.HSPTraineeBlockViewSet.as_view()),
	path('hspTraineeAdminBlocks/',      ep.HSPTraineeAdminBlocksViewSet.as_view()),
	path('hspTraineeAdminSaveBlock/',   ep.HSPTraineeAdminSaveBlockViewSet.as_view()),
	path('hspTraineeAdminDeleteBlock/', ep.HSPTraineeAdminDeleteBlockViewSet.as_view()),
     
	#Edu Dept BBT System
	path('eduBBTGetMember/', eb.GetMemberViewSet.as_view()),
	path('eduBBTGetBBTData/', eb.GetBBTDataViewSet.as_view()),
	path('eduBBTGetCurrentCTData/', eb.GetCurrentCTDataViewSet.as_view()),  
	path('eduBBTGetAllActiveCTData/', eb.GetAllActiveCTDataViewSet.as_view()),  
	path('eduBBTGetBB/', eb.GetBBViewSet.as_view()),  
	path('eduBBTGetCurrentCTs/', eb.GetCurrentCTsViewSet.as_view()),  
	path('eduBBTGetBBTMasterList/', eb.GetBBTMasterListViewSet.as_view()),  
	path('eduBBTCheckTransferBBT/', eb.CheckBBTTransferViewSet.as_view()),  
	path('eduBBTTransferBBT/', eb.BBTransferBBTViewSet.as_view()),  
	path('eduBBTUpdateStatus/', eb.UpdateBBTStatusViewSet.as_view()),  
	path('eduBBTCheckTransferCT/', eb.CheckCTTransferViewSet.as_view()),  
	path('eduBBTTransferCenter/', eb.BBTransferCenterViewSet.as_view()), 
	path('eduBBTGetCurrentCCT/', eb.GetCurrentCCTUIDViewSet.as_view()),   
	path('eduBBTUpdateCCTEdu/', eb.UpdateCCTEduViewSet.as_view()),   
	path('eduBBTGetBTMList/',      eb.EduGetBTMListViewSet.as_view()),
	path('eduBBTCreateBTM/',       eb.EduCreateBTMViewSet.as_view()),
	path('eduBBTUpdateBTM/',       eb.EduUpdateBTMViewSet.as_view()),
	path('eduBBTGetPotentialBTM/', eb.EduGetPotentialBTMViewSet.as_view()),
	path('eduBBTAddBTMMember/',    eb.EduAddBTMMemberViewSet.as_view()), 
  	path('eduBBTGetStudent/',      eb.EduGetStudentViewSet.as_view()),
  	path('eduBBTAddException/',    eb.EduAddBBExceptionViewSet.as_view()),
  	path('eduBBTGetCTAttendance/', eb.EduGetCTAttendanceViewSet.as_view()),
  	path('eduBBTGetWeeklyBB/',     eb.EduGetWeeklyBBViewSet.as_view()),
  	path('eduBBTGetBBTSeasonPerformance/', eb.EduGetBBTSeasonPerformanceViewSet.as_view()),
  	path('eduBBTGetCTExpectedAttendance/', eb.EduGetCTExpectedAttendanceViewSet.as_view()),
  	path('eduBBTEndLicense/',      eb.EduEndBBTLicenseViewSet.as_view()),
  	path('eduBBTGetFallenBBs/',    eb.EduGetFallenBBsViewSet.as_view()),
  	path('eduBBTGetTransferSeasons/', eb.EduGetTransferSeasonsViewSet.as_view()),
  	path('eduBBTGetGGNList/',      eb.EduGetGGNListViewSet.as_view()),
  	path('eduBBTGetLearners/',     eb.EduGetLearnersViewSet.as_view()),
  	path('eduBBTStartTeaching/',   eb.EduStartTeachingViewSet.as_view()),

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

 
	#Tribe Exam System
	path('examGetMember/', ex.GetMemberViewSet.as_view()),
	path('examGetGroupView/', ex.GetGroupViewSet.as_view()),
	path('examGetMyGroup/', ex.GetMyGroupViewSet.as_view()),
	path('examUpdateScore/', ex.UpdateExamScoreViewSet.as_view()),
	path('examUpdateScoreSheets/', ex.UpdateExamScoreSheetsViewSet.as_view()),
 
	#MLT
	path('mltGetMember/', mlt.MLTGetMemberViewSet.as_view()), 
	path('mltGetMaterial/', mlt.MLTGetMaterialViewSet.as_view()),
	path('mltFetchFile/', mlt.MLTFetchFileViewSet.as_view()), 
     
	#EV Dept Admin System
	path('evGetMember/', ev.GetMemberViewSet.as_view()),
	path('evCheckHistory/', ev.FMPCheckFruitHistoryViewSet.as_view()),
	path('evUnlockFruit/', ev.FMPUnlockFruitViewSet.as_view()), 
	path('evGetMeetings/', ev.FMPGetMeetingsViewSet.as_view()),
	path('evDeleteMeeting/', ev.FMPDeleteMeetingViewSet.as_view()),
	path('evUpdateMeeting/', ev.FMPUpdateMeetingViewSet.as_view()),
	path('evExtendLock/', ev.FMPExtendLockViewSet.as_view()), 
	path('evSeasonHistory/', ev.FMPEvSeasonHistoryViewSet.as_view()), 
	path('evGroupPerformance/', ev.FMPEvGroupPerformanceViewSet.as_view()),
  	path('evTGWPerformance/', ev.FMPEvTGWPerformanceViewSet.as_view(), name='evTGWPerformance'), 
  	path('evFruitReport/', ev.FMPEvFruitReportViewSet.as_view(), name='evFruitReport'),
  	path('evLeafCompetition/', ev.FMPEvLeafCompetitionViewSet.as_view(), name='evLeafCompetition'),
 
	#Sept Exam System
	path('sepExamGetMember/', se.GetMemberViewSet.as_view()),
	path('sepExamGetGroupView/', se.GetGroupViewSet.as_view()),
	path('sepExamGetMyGroup/', se.GetMyGroupViewSet.as_view()),
	path('sepExamUpdateScore/', se.UpdateExamScoreViewSet.as_view()),
	path('sepExamUpdateScoreSheets/', se.UpdateExamScoreSheetsViewSet.as_view()),
 
	#Church Regrouping
    path('churchRegrpGetMember/',      cr.ChurchRegrpGetMemberViewSet.as_view()),
    path('churchRegrpGetContext/',     cr.ChurchRegrpGetContextViewSet.as_view()),
    path('churchRegrpGetGroups/',      cr.ChurchRegrpGetGroupsViewSet.as_view()),
    path('churchRegrpGetTasks/',       cr.ChurchRegrpGetTasksViewSet.as_view()),
    path('churchRegrpGetTaskRefs/',    cr.ChurchRegrpGetTaskRefsViewSet.as_view()),
    path('churchRegrpGetMembers/',     cr.ChurchRegrpGetMembersViewSet.as_view()),
    path('churchRegrpGetRequests/',    cr.ChurchRegrpGetRequestsViewSet.as_view()),
    path('churchRegrpSearchMembers/',  cr.ChurchRegrpSearchMembersViewSet.as_view()),
    path('churchRegrpSaveRequest/',    cr.ChurchRegrpSaveRequestViewSet.as_view()),
    path('churchRegrpResolve/',        cr.ChurchRegrpResolveViewSet.as_view()),
    path('churchRegrpSetDeptLeader/',  cr.ChurchRegrpSetDeptLeaderViewSet.as_view()),
    path('churchRegrpMoveGroup/',      cr.ChurchRegrpMoveGroupViewSet.as_view()),
    path('churchRegrpGroupHistory/',   cr.ChurchRegrpGroupHistoryViewSet.as_view()),
    path('churchRegrpArchive/',        cr.ChurchRegrpArchiveViewSet.as_view()),
    path('churchRegrpSetGroupRule/',   cr.ChurchRegrpSetGroupRuleViewSet.as_view()),
    path('churchRegrpSetMemberProfile/', cr.ChurchRegrpSetMemberProfileViewSet.as_view()),
    path('churchRegrpProfileHistory/', cr.ChurchRegrpProfileHistoryViewSet.as_view()),
    path('churchRegrpCTGetMembers/',   cr.ChurchRegrpCTGetMembersViewSet.as_view()),
    path('churchRegrpCTGetGroups/',    cr.ChurchRegrpCTGetGroupsViewSet.as_view()),
    path('churchRegrpCTMove/',         cr.ChurchRegrpCTMoveViewSet.as_view()),
    path('churchRegrpCTSetLeader/',    cr.ChurchRegrpCTSetLeaderViewSet.as_view()),
    path('churchRegrpCTHistory/',      cr.ChurchRegrpCTHistoryViewSet.as_view()),
    path('churchRegrpCTSaveGroup/',    cr.ChurchRegrpCTSaveGroupViewSet.as_view()),
    path('churchRegrpGetSubdivisions/', cr.ChurchRegrpGetSubdivisionsViewSet.as_view()),
    path('churchRegrpSetSubdivLeader/', cr.ChurchRegrpSetSubdivLeaderViewSet.as_view()),
    path('churchRegrpSetSubdivRole/',  cr.ChurchRegrpSetSubdivRoleViewSet.as_view()),
    path('churchRegrpSetFeedbackLeader/', cr.ChurchRegrpSetFeedbackLeaderViewSet.as_view()),
    path('churchRegrpSetDeptCategory/', cr.ChurchRegrpSetDeptCategoryViewSet.as_view()),
    path('churchRegrpEditDates/',      cr.ChurchRegrpEditDatesViewSet.as_view()),
    path('churchRegrpGetHistory/',     cr.ChurchRegrpGetHistoryViewSet.as_view()),
    path('churchRegrpNotifyMoves/',    cr.ChurchRegrpNotifyMovesViewSet.as_view()),
    path('churchRegrpMemberSheet/',    cr.ChurchRegrpMemberSheetViewSet.as_view()),   # needs X-Sync-Key
    path('churchRegrpTransferDigest/', cr.ChurchRegrpTransferDigestViewSet.as_view()), # needs X-Sync-Key
    path('churchRegrpTelegramAnswer/', cr.ChurchRegrpTelegramAnswerViewSet.as_view()), # needs X-Sync-Key (Codey worker)

 
]