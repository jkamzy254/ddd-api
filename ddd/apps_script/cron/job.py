from django.db import close_old_connections, connection


def ct_add_classes():
    print("Printing Connection as Cursor for spCTScheduleAddClasses")
    with connection.cursor() as cursor:
        cursor.execute("EXEC spCTScheduleAddClasses")
    print("Just ran Connection as Cursor for spCTScheduleAddClasses")


def ct_transfer_run_due():
    """
    Applies approved student transfers whose effective date has arrived.

    spCTCreateTransfer applies a same-day transfer immediately, so this only
    ever picks up future-dated ones — which become due at midnight, which is why
    a 02:15 run is early enough. Nobody reads a roster between midnight and 2am.

    Idempotent: it selects only Status = 'Approved' AND EffectiveDate <= today,
    and applying a row sets it to 'Applied'. Running it twice does the work once.

    DO NOT wrap this call in transaction.atomic(). spCTTransferApply issues an
    unqualified ROLLBACK TRANSACTION in its CATCH block, which rolls back to
    @@TRANCOUNT 0 — destroying an outer transaction rather than just its own.
    Django's COMMIT would then fail with error 3902. The procedure manages its
    own transaction per transfer; it does not need one around it.
    """
    # A scheduler thread lives for the life of the process and never goes
    # through Django's request cycle, so nothing ever closes its connection.
    # After 24 hours idle the server has usually dropped it, and the 02:15 run
    # dies on a closed connection. Reaping first costs nothing and removes a
    # failure that only shows up in production, overnight, intermittently.
    close_old_connections()

    with connection.cursor() as cursor:
        cursor.execute("EXEC spCTTransferRunDue")

        # No rowset at all would mean the proc bailed before its final SELECT.
        row = cursor.fetchone() if cursor.description else None

        if row is None:
            print("ct_transfer_run_due: no summary returned")
            return

        summary = dict(zip([c[0] for c in cursor.description], row))

    # Due / Applied / Failed / RunAt / Res / Ok
    print("ct_transfer_run_due: %s (due=%s applied=%s failed=%s)" % (
        summary.get("Res"), summary.get("Due"),
        summary.get("Applied"), summary.get("Failed"),
    ))

    if not summary.get("Ok"):
        # Left approved and past its date — the next run retries it, but this
        # is the line to grep for if a student is on the wrong roll.
        print("ct_transfer_run_due: SOME TRANSFERS DID NOT APPLY — check CTTransferLogTable")


def ct_close_finished():
    """
    Sessions past their EndDate become inactive; their open staff rows close
    on that date; courses whose sessions have all ended become inactive.
    Idempotent — see spCTCloseFinished. Student schedule rows are left alone
    here; pass @CloseStudents = 1 once you have seen a dry run.
    """
    close_old_connections()

    with connection.cursor() as cursor:
        cursor.execute("EXEC spCTCloseFinished @DryRun = 0, @CloseStaff = 1, @CloseStudents = 0")
        row = cursor.fetchone() if cursor.description else None
        if row is None:
            print("ct_close_finished: no summary returned")
            return
        summary = dict(zip([c[0] for c in cursor.description], row))

    print("ct_close_finished: %s" % summary.get("Res"))

# =============================================================================
# Season history — Django side. Four pieces, each goes into an existing file.
# Run server/season_history.sql first; the job calls spEVSeasonHistoryAdd.
# =============================================================================


# -----------------------------------------------------------------------------
# 1. cron/job.py — add alongside the other jobs (imports are already there)
# -----------------------------------------------------------------------------

def ev_season_history_add():
    """
    Snapshots every Melbourne season whose ClosingDate has passed into
    SeasonHistoryTable, one row per season.

    Runs daily rather than on Wednesdays: most seasons close on a Wednesday but
    not all of them (2021-12-19, 2022-12-19), and a daily run picks up a night
    the server was down. On the other 364 nights it finds nothing missing and
    adds nothing.

    Idempotent and safe under several workers — the procedure takes a range
    lock and SeasonID is unique. Do not wrap in transaction.atomic(); the
    procedure owns its transaction.
    """
    close_old_connections()

    with connection.cursor() as cursor:
        cursor.execute("EXEC spEVSeasonHistoryAdd")
        row = cursor.fetchone() if cursor.description else None
        if row is None:
            print("ev_season_history_add: no summary returned")
            return
        summary = dict(zip([c[0] for c in cursor.description], row))

    # Added / Names / Res / Ok / RunAt
    print("ev_season_history_add: %s" % summary.get("Res"))

    if not summary.get("Ok"):
        print("ev_season_history_add: SNAPSHOT FAILED — nothing was added, the next run retries")


        
def hsp_loyalty_refresh():
    """
    Recomputes every current member's lesson points and blind boxes into
    HSPLoyaltyPointTable, so the admin list and the member card read a table
    instead of running HSPMemberLoyaltyFunction ~1085 times on demand.

    Never touches Claimed — an admin's edit survives the refresh.

    Safe under several workers: the procedure takes an app lock, so one worker
    does the work and the others report 'Skipped'. Idempotent, so a missed
    night is simply caught up by the next run. Do not wrap in
    transaction.atomic(); the procedure owns its transaction.
    """
    close_old_connections()

    with connection.cursor() as cursor:
        cursor.execute("EXEC spHSPBulkUpdateLoyaltyPoints")
        row = cursor.fetchone() if cursor.description else None
        if row is None:
            print("hsp_loyalty_refresh: no summary returned")
            return
        summary = dict(zip([c[0] for c in cursor.description], row))

    # Inserted / Updated / Res / Ok
    print("hsp_loyalty_refresh: %s" % summary.get("Res"))


# =============================================================================
# CT class reports (sql/38). The work is in views/ct_class_report.py, beside
# the views that post a report by hand; these run it on the clock. Imported
# when they run, so a problem in that module cannot stop the scheduler starting.
# =============================================================================

def ct_report_reminders():
    """
    22:00 Melbourne: today's classes whose report nobody has posted go to
    their GSN and Main JDSN on Telegram: the report, with a link to the class
    to edit it. They send it on to the SMN themselves.

    Safe under several workers: each class is claimed by one INSERT
    (CTReportReminderTable), so it is sent once. Prints
    Classes / Sent / Total / NoTelegram.
    """
    from ..views.ct_class_report import ct_report_reminders as run
    run()

def ct_attendance_auto_absent():
    """
    Hourly from 05:00 Melbourne: for today's classes, a student with no mark
    yet whose last two classes are both marked Absent is marked Absent, with
    the reason of their latest absence that has one (sql/50). Each is marked
    this way once per class, so a JDSN who changes the mark is not overruled.

    Safe under several workers: the procedure takes an app lock, so one run
    marks and the others skip. Do not wrap in transaction.atomic(); the
    procedure owns its transaction.
    """
    close_old_connections()

    with connection.cursor() as cursor:
        cursor.execute("EXEC dbo.spCTAttendanceAutoAbsent")
        rows = cursor.fetchall() if cursor.description else []
        cols = [c[0] for c in cursor.description] if cursor.description else []

    if rows and cols and cols[0] == "Done" and len(cols) == 2:
        print("ct_attendance_auto_absent: %s" % rows[0][0])   # another worker's run had the lock
    else:
        print("ct_attendance_auto_absent: %d marked absent" % len(rows))
