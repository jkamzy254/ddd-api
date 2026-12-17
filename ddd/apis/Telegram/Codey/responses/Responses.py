from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import html
import re
from .sqlcodes import SQLCodes

SEASON_PICKER = {'picker': 'season'}   # tells main.py to show the season buttons before running the command

def more_than_60_days_ago(date_str): # For functions where user can specify date, this prevents attempting to access archived data
    given_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    return given_date < date.today() - timedelta(days=60)


def bot_responses(id, tname, input_text, sid_override=None):
    season = {}   # the season commands fill this in, so the reply can show which season it is for
    response = _bot_responses(id, tname, input_text, sid_override, season)
    return add_report_header(response, season)


def title_lines(lines):
    """How many lines the reply's title takes: up to the first line where its tags are all closed again."""
    open_tags = 0
    for n, line in enumerate(lines, 1):
        for closing, _ in re.findall(r'<(/?)(b|i|u|pre|code)>', line):
            open_tags += -1 if closing else 1
        if open_tags <= 0:
            return n
    return 1


def add_report_header(response, season):
    """Put the season (for season commands) and the time it was run under the reply's title, like hspreport and bbstatus."""
    if not isinstance(response, str):   # season buttons, or a message for someone else
        return response
    prefix = ''
    for p in ('Markdown@@', 'MarkdownV2@@', 'HTML@@'):
        if response.startswith(p):
            prefix, response = p, response[len(p):]
            break
    lines = response.split('\n')
    if '<b>' not in lines[0]:   # plain replies such as errors or "No members found" have no title
        return prefix + response

    header = []
    if season:
        name = SQLCodes.season_label(season['sid'], season['ct'], season['last'], season['no_mw'])
        header.append(f"<i>📅 {html.escape(name)}</i>")
    header.append(f"<i>{datetime.now(ZoneInfo('Australia/Melbourne')).strftime('%a %d %b, %I:%M %p')}</i>")

    n = title_lines(lines)
    return prefix + '\n'.join(lines[:n] + header + lines[n:])


def _bot_responses(id, tname, input_text, sid_override, season):

    if len(input_text) > 50:
        print(f"Input text is too long ({len(input_text)} characters).")
        return "."

    pm = 'HTML@@'

    if input_text.lower().startswith('markdownv2'):
        input_text = input_text[10:].strip()
        print(f'MarkdownV2 detected. New input_text: {input_text}')
        pm = 'MarkdownV2@@'
    elif input_text.lower().startswith('markdown'):
        input_text = input_text[8:].strip()
        print(f'Markdown detected. New input_text: {input_text}')
        pm = 'Markdown@@'

    # === Early returns that DON'T need teledata ===
    if input_text.lower() == 'now':
        melbourne_tz = ZoneInfo("Australia/Melbourne")
        now = datetime.now(melbourne_tz)
        return now.strftime("%a %d %b, %I:%M %p")

    if id == 659275499:
        if input_text == 'Approve: #A0052#659275499#':
            return SQLCodes.approve_new_user_request('A0052', '659275499')
        if input_text.lower() == 'test1niheuigfyedfskj':
            return 'Markdown@@' + SQLCodes.test1()
        if input_text.lower() == 'test2dwuyidhcnekhdfs':
            return 'Markdown@@' + SQLCodes.test2()
        if input_text.lower() == 'error':
            return 'Markdown@@' + SQLCodes.error_test()

    if input_text.lower().startswith('register'):
        i, user, pw = input_text.split('.')
        return SQLCodes.reg_new_user_request(id, tname, user, pw)

    # === Only now do we call teledata ===
    ssn = 'phys'
    uid, name, access, g, d, r, fmp_sid, fmp_ss, bb_sid, bb_ss, phys_sid, on_sid, mw_sid = SQLCodes.teledata(id).split('/')
    original_uid, original_name, original_access = uid, name, access
    print(f"\nuid = {uid}, name = {name}, access = {access}, g = {g}, d = {d}, r = {r}, fmp_sid = {fmp_sid}, fmp_ss = {fmp_ss}, bb_sid = {bb_sid}, bb_ss = {bb_ss}, phys_sid = {phys_sid}, on_sid = {on_sid}, mw_sid = {mw_sid}")

    user_message = str(input_text).lower().replace(' ', '')

    if access == 'IT':
        if '|' in input_text:
            user_message, user_name = input_text.split('|')
            user_message = user_message.lower()
            uid, name, access, g, d, r, fmp_sid, fmp_ss, bb_sid, bb_ss = SQLCodes.namedata(user_name).split('/')
            print(f"\nIT override: uid = {uid}, name = {name}, access = {access}, g = {g}, d = {d}, r = {r}, fmp_sid = {fmp_sid}, fmp_ss = {fmp_ss}, bb_sid = {bb_sid}, bb_ss = {bb_ss}")

    if access in ('None','GGN'):
        print(f"\nAccess level {access} does not have permission to use the bot.")
        return '-'
    
    
    if access in ['All', 'MW', 'IT', 'MT', 'EDU']:
        if access in ['All', 'MW', 'IT', 'MT', 'EDU']:
            d = {'All': '%',
                'MW': 'MW[0-9]%',
                'IT': '%',
                'MT': 'D[0-9]%',
                'EDU': 'D[0-9]%',}.get(access)
            g = '%' if access in ('MT') else g
            print(f"\nAccess level {access} set d to {d} and g to {g}")
        if '//' in user_message:
            try:
                print('//')
                command, d = user_message.split('//')
                d = d.capitalize().replace('Sft', 'SFT').replace('sft', 'SFT')
                d = {'youth': 'D[0-9]%',
                     'mw': 'MW[0-9]%',
                     'nf': 'NF',
                     'church': '%'}.get(d.lower(), d)
                access = d if access not in ('MT') else access
                print(f"\nParsed command: {command}, d: {d}, access: {access}")
            except ValueError:
                print('Format error [1]')
                return 'Format error: Too many "/"s'
        elif '/' in user_message:
            try:
                command, g = user_message.lower().split('/')
                g = g.lower().replace('mw', 'MW') if g.lower().startswith('mw') else g.replace('g', 'G')
                access = 'Group' if access != 'MT' else 'MT'
            except ValueError:
                print('Format error [2]')
                return 'Format error: Too many "/"s'
            d, fmp_sid, fmp_ss, bb_sid, bb_ss = SQLCodes.groupinfo(g).split('/')
            print(f"\nGroup info for {g}: d={d}, fmp_sid={fmp_sid}, fmp_ss={fmp_ss}, bb_sid={bb_sid}, bb_ss={bb_ss}")
        else:
            command = user_message

    elif access in ['MW[0-9]%','MW','24','D[0-9]%','D1','D2','D3','D4','D5','D6','D7','D8','D9','D10','D11','D12','D13','D14','D15','D16','D17','D18','D19','D20','¹D[0-9]%','²D[0-9]%','¹D1','¹D2','¹D3','¹D4','¹D5','¹D6','¹D7','¹D8','¹D9','²D1','²D2','²D3','²D4','²D5','²D6','²D7','²D8','²D9','SFT','Geelong','Dept','M&W Dept','InnerSFT','MelbSFT','Senior','NF']:
        d = access if access not in ('Dept') else d
        print(f"\nAccess level {access} set d to {d}")
        if access in frozenset(('Senior','NF')) and '//' in user_message: # These are the "divisions" where some depts can be specified but not all
            print(f"\nAccess in frozenset ('Senior','NF') detected. Checking department access for user_message: {user_message}")
            allowed_depts = SQLCodes.accessdept(access) # Therefore, accessdept function is needed to filter which depts they can access using '//'
            print('//')
            command, d = user_message.split('//')
            if d not in allowed_depts: # Depts they cannot access
                return 'Sorry, this department is outside your division!'
        elif '/' in user_message:
            try:
                command, g = user_message.split('/')
                g = g.lower().replace('mw','MW') if g.lower().startswith('mw') else g.replace('g', 'G')
            except ValueError:
                print('Format error [3]')
                return 'Format error: Too many "/"s'
            # Only call groupinfo and deptgroup when actually needed
            d, fmp_sid, fmp_ss, bb_sid, bb_ss = SQLCodes.groupinfo(g).split('/')
            print(f"\nGroup info for {g}: d={d}, fmp_sid={fmp_sid}, fmp_ss={fmp_ss}, bb_sid={bb_sid}, bb_ss={bb_ss}")
            allowed_groups = SQLCodes.deptgroup(access if access != 'Dept' else d)
            access = 'Group' if access != 'MT' else 'MT'
            if g.lower() not in allowed_groups and user_message.lower()[:3] != 'ev/':
                return 'Sorry, this group is outside your department!'
        else:
            command = user_message

    elif access in ['Group','CUL']:
        command = user_message
        if command in ['youthtoday','youthyesterday','youthweek','youthlastweek','youthseason','depttoday','deptyesterday','deptweek','deptlastweek','deptseason','gyjntoday','gyjnyesterday','gyjnweek','gyjnlastweek','gyjnseason','oevtoday','oevyesterday','oevweek','oevlastweek','oevseason','tgwtoday','tgwyesterday','tgwweek','tgwlastweek','tgwseason','bbfull','tolfull','bblastseason','youthmxpx','bbdept']:
            return 'You are not allowed to use this function'
    
    else:
        command = user_message

    # print(f"Calling functionlog with original_uid={original_uid}, original_name={original_name}, input_text={input_text}, command={command}")
    SQLCodes.functionlog(original_uid, original_name, input_text, command)

    typed_command = command   # the command before any all/sft/phys/mw/yth prefix is stripped

    # print(f"""Final parameters before command call:
    #       UID {original_uid} --> {uid}
    #       NAME: {original_name} --> {name}
    #       ACCESS: {original_access} --> {access} //{d} /{g}
    #       fmp_sid: {fmp_sid} | fmp_ss: {fmp_ss} | bb_sid: {bb_sid} | bb_ss: {bb_ss}
    #       phys_sid: {phys_sid} | on_sid: {on_sid} | mw_sid: {mw_sid}""")

    if command.startswith('all'):
        ssn = 'all'
        fmp_sid, bb_sid = '%', '%'
        print(f"\nAccess level 'All' detected. Set ssn to 'all', fmp_sid and bb_sid to '%'.")
        command = command[3:]

    if command.startswith('sft'):
        ssn = 'sft'
        fmp_sid, bb_sid = on_sid, on_sid
        print(f"\nAccess level 'SFT' detected. Set ssn to 'sft', fmp_sid and bb_sid to '{on_sid}'.")
        command = command[3:]

    if command.startswith('phys'):
        ssn = 'phys'
        fmp_sid, bb_sid = phys_sid, phys_sid
        print(f"\nAccess level 'Physical' detected. Set ssn to 'phys', fmp_sid and bb_sid to '{phys_sid}'.")
        command = command[4:]

    if command.startswith('mw'):
        ssn = 'phys'
        fmp_sid, bb_sid = mw_sid, mw_sid
        print(f"\nAccess level 'MW' detected. Set ssn to 'phys', fmp_sid and bb_sid to '{mw_sid}'.")
        command = command[2:]

    if command.startswith('yth'):   # every open season except M&W
        ssn = 'yth'
        yth_sid = SQLCodes.youth_sid()
        if yth_sid is None:
            return "Sorry, I couldn't separate the M&amp;W season from the others. Please contact IT."
        if mw_sid in (fmp_sid, bb_sid):   # a M&W group's own start date is the M&W season's, so use the physical season's
            fmp_ss = bb_ss = SQLCodes.season_details(phys_sid)[1]
        fmp_sid, bb_sid = '%', yth_sid   # FMP keeps '%', as CodeyFMPPP already leaves M&W out of it
        print(f"\nPrefix 'yth' detected. Set ssn to 'yth', fmp_sid to '%' and bb_sid to '{yth_sid}'.")
        command = command[3:]

    # A plain season command (no all/sft/phys/mw/yth prefix) first asks which season to use.
    # The buttons then call bot_responses again with sid_override set to the chosen season.
    ask_season = sid_override is None and command == typed_command

    if sid_override is not None:   # season chosen from the buttons
        season_name, season_start = SQLCodes.season_details(sid_override)
        if season_name is None:
            return "Sorry, I couldn't find that season. Please send the command again."
        if fmp_sid != sid_override:   # when it's the group's own season, keep its own start date
            fmp_sid, fmp_ss = sid_override, season_start
        if bb_sid != sid_override:
            bb_sid, bb_ss = sid_override, season_start
        print(f"\nSeason chosen: {sid_override} ({season_name}). fmp_sid={fmp_sid}, fmp_ss={fmp_ss}, bb_sid={bb_sid}, bb_ss={bb_ss}")

    ct_labels = {'%': 'Physical + Online', phys_sid: 'Physical', on_sid: 'Online', mw_sid: 'MW'}
    if ssn == 'yth':
        ct_labels[bb_sid] = 'Physical + Online'   # the label the SQL functions know for every season but M&W
    ct = ct_labels.get(bb_sid)
    if ct is None and sid_override is None:
        print(f"\nUnrecognised bb_sid '{bb_sid}' (phys={phys_sid}, on={on_sid}, mw={mw_sid})")
        return "Sorry, I couldn't identify the season for this group. Please contact IT."
    if ct is None:
        ct = season_name   # chosen season isn't one of this group's own, so label it by name (e.g. ctmission's "{ct} CT")

    def pick_season(sid, timerange=None, fmp=False):
        """Note which season the reply is for (shown under its title); True when the season buttons should be shown first."""
        last = timerange == 'lastseason'   # last season comes from dbo.lastssnid, so it isn't one of the buttons
        no_mw = ssn == 'yth' or (fmp and sid == '%')   # FMP's '%' leaves M&W out too
        season.update(sid=sid, ct=ct, last=last, no_mw=no_mw)
        return ask_season and not last

    if command in ('hspreport','hspdivision'):
        division = 1 if command == 'hspdivision' else 0
        print(f"\nCalling hspreport with g={g}, d={d}, access={access}")
        return SQLCodes.hspreport(g, d, access, division)

    if command == 'commands':   # every access level, MT included, gets its own list
        print(f"\nAccess level {access} requested command list")
        return SQLCodes.commands(access)

    if access not in ('MT','GGN'):
        if 'phonenumber' in str(user_message):
            return "Sorry, 'phonenumber' is not a recognised command. However, to check if someone has been fished before, you may enter their phone number starting with '04' e.g. <pre>0412345678</pre> :)"
        if user_message.startswith('04'):
            print(f"\nChecking phone number {user_message} with access {access}")
            return SQLCodes.duplicate_check(user_message)

        if command in ('tfmp','youtht','deptt','gyjnt','oevt','tgwt','membert','oevt','ievt','edut','svt'):
            print(f"\nCommand {command} requested with access {access}")
            return f"Sorry, <i>{command}</i> is not a valid command. Try replacing the 'T' with one of: 'today', 'yesterday', 'week', 'last week' or 'season'.\nfor example: <pre>" + command.replace('tfmp','todayfmp').replace('youtht','youthtoday').replace('deptt','depttoday').replace('gyjnt','gyjntoday').replace('tgwt','tgwtoday').replace('membert','membertoday').replace('oevt','oevtoday').replace('ievt','ievtoday').replace('edut','edutoday').replace('svt','svtoday') + "</pre> :)"
       
        if command in ['todayfmp','yesterdayfmp','weekfmp','lastweekfmp','seasonfmp','lastseasonfmp'] or command.startswith('week') and command.endswith('fmp'):
            timerange = command[:-3]
            wn = 'None' if timerange[4:] == '' else timerange[4:]
            if pick_season(fmp_sid, timerange, fmp=True):
                return SEASON_PICKER
            print(f"\nCalling memberfmp with timerange={timerange}, g={g}, fmp_sid={fmp_sid}, fmp_ss={fmp_ss}, ct={ct}, access={access}")
            return SQLCodes.memberfmp(timerange, g, fmp_sid, fmp_ss, ct, access, wn)
        
        if command in ['todaybbt','yesterdaybbt','weekbbt','lastweekbbt','seasonbbt','lastseasonbbt','todaybbtdept','yesterdaybbtdept','weekbbtdept','lastweekbbtdept','seasonbbtdept','lastseasonbbtdept']:
            bbtdept = False
            if command.endswith('dept'):
                bbtdept = True
                command = command.removesuffix('dept')
            timerange = command[:-3]
            if pick_season(bb_sid, timerange):
                return SEASON_PICKER
            if access in ('Group','CUL'):
                print(f"\nCalling memberbbt with timerange={timerange}, g={g}, bb_sid={bb_sid}, bb_ss={bb_ss}, ct={ct}, access={access}")
                return SQLCodes.memberbbt(timerange, g, bb_sid, bb_ss, ct, access)
            else:
                print(f"\nCalling deptbbt with timerange={timerange}, g={g}, bb_sid={bb_sid}, bb_ss={bb_ss}, ct={ct}, access={access}, bbtdept={bbtdept}")
                return SQLCodes.deptbbt(timerange, d, bb_sid, bb_ss, ct, access, bbtdept)

        if command in ['todaypp','yesterdaypp','weekpp','lastweekpp','seasonpp','lastseasonpp']:
            timerange = command[:-2]
            if pick_season(fmp_sid, timerange, fmp=True):
                return SEASON_PICKER
            print(f"\nCalling memberpp with timerange={timerange}, g={g}, pp_sid={fmp_sid}, pp_ss={fmp_ss}, ct={ct}, access={access}")
            return SQLCodes.memberpp(timerange, g, fmp_sid, fmp_ss, ct, access)

        if command == 'fmstatus':
            print(f"\nCalling fmstatus with d={d}, g={g}, access={access}")
            return SQLCodes.fmstatus(d, g, '2020-01-01', access)

        if command == 'bblistold':
            if access in ('All','IT','MT','EDU') and '/' not in user_message:
                return f"To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. {command}//D3</i>, or group with <code>/G#</code> <i>e.g. {command}/G10</i>"
            print(f"\nCalling bblistold with d={d}, g={g}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bblistold(d, g, bb_sid, access)

        if command == 'bblistsold':
            if access in ('All','IT','MT','EDU') and '/' not in user_message:
                return f"To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. {command}//D3</i>, or group with <code>/G#</code> <i>e.g. {command}/G10</i>"
            print(f"\nCalling bblistsold with d={d}, g={g}, phys_sid={phys_sid}, on_sid={on_sid}, access={access}")
            return SQLCodes.bblistsold(d, g, phys_sid, on_sid, access)

        if command == 'bblist':
            if access in ('All','IT','MT','EDU') and '/' not in user_message:
                return f"To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. {command}//D3</i>, or group with <code>/G#</code> <i>e.g. {command}/G10</i>"
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling bblist with d={d}, g={g}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bblist(d, g, bb_sid, access)

        if command == 'bblists':
            if access in ('All','IT','MT','EDU') and '/' not in user_message:
                return f"To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. {command}//D3</i>, or group with <code>/G#</code> <i>e.g. {command}/G10</i>"
            print(f"\nCalling bblists with d={d}, g={g}, phys_sid={phys_sid}, on_sid={on_sid}, access={access}")
            return SQLCodes.bblists(d, g, phys_sid, on_sid, access)

        if command == 'pickfe':
            print(f"\nCalling pickfe with g={g}, d={d}, access={access}")
            return SQLCodes.pickfe(g, d, access)
        
        if command == 'bbfull':
            return "This function has been renamed to bbstatus"
        
        if command == 'bbfull2':
            return "This function has been renamed to bbstatus2"

        if command == 'bbstatus':
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling bbstatus with g={g}, d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bbstatus(g, d, bb_sid, access)

        if command == 'bbstatus2':
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling bbstatus2 with g={g}, d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bbstatus(g, d, bb_sid, access, True)

        if command.startswith('bbstatusdate'):
            dt = command.removeprefix('bbstatusdate=')
            if id not in (659275499,623868072) and more_than_60_days_ago(dt):
                return "❌ You do not have permission to view data older than 60 days. Please contact IT for assistance."
            print(f"\nCalling bbstatusdate with g={g}, d={d}, ct={ct}, dt={dt}, access={access}")
            return SQLCodes.bbstatusdate(g, d, ct, dt, access)

        if command == 'bbactive':
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling bbactive with g={g}, d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bbactive(g, d, bb_sid, access)

        if command == 'bbactive2':
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling bbactive2 with g={g}, d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bbactive2(g, d, bb_sid, access)

        if command == 'bbinactive':
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling bbinactive with g={g}, d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bbinactive(g, d, bb_sid, access)

        if command == 'bblistfe':
            if access in ('All','IT','MT','EDU') and '/' not in user_message:
                return f"To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. {command}//D3</i>, or group with <code>/G#</code> <i>e.g. {command}/G10</i>"
            print(f"\nCalling bblistfe with d={d}, g={g}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bblistfe(d, g, bb_sid, access)

        if command == 'newbbstatus':
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling newbbstatus with g={g}, d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.newbbstatus(g, d, bb_sid, access)

        if (command.startswith('newbtm') or command.startswith('newbbt') or command.startswith('newgyjnbbt')) and command.endswith('listubb'):
            q = command.removesuffix('listubb')
            if access in ('All','IT','MT','EDU') and '/' not in user_message:
                return f"To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. {command}//D3</i>, or group with <code>/G#</code> <i>e.g. {command}/G10</i>"
            print(f"\nCalling bbtlistubb with q={q}, d={d}, g={g}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bbtlistubb(q, d, g, bb_sid, access)

        if (command.startswith('newbtm') or command.startswith('newbbt') or command.startswith('newgyjnbbt')) and command.endswith('status'):
            q, i = command.split('status')
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling newbbtstatus with q={q}, g={g}, d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.newbbtstatus(q, g, d, bb_sid, access)

        if (command.startswith('btm') or command.startswith('bbt') or command.startswith('gyjnbbt') or command.startswith('prebbt')) and command.endswith('list'):
            q = command.removesuffix('list')
            if access in ('All','IT','MT','EDU') and '/' not in user_message:
                return f"To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. {command}//D3</i>, or group with <code>/G#</code> <i>e.g. {command}/G10</i>"
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling bbtlist with q={q}, d={d}, g={g}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bbtlist(q, d, g, bb_sid, access)

        if (command.startswith('btm') or command.startswith('bbt') or command.startswith('gyjnbbt') or command.startswith('prebbt')) and command.endswith('listold'):
            q = command.removesuffix('listold')
            if access in ('All','IT','MT','EDU') and '/' not in user_message:
                return f"To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. {command}//D3</i>, or group with <code>/G#</code> <i>e.g. {command}/G10</i>"
            print(f"\nCalling bbtlistold with q={q}, d={d}, g={g}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.bbtlistold(q, d, g, bb_sid, access)

        if command != 'bbtbtmstatus' and (command.startswith('btm') or command.startswith('bbt') or command.startswith('gyjnbbt') or command.startswith('prebbt')):
            if command.endswith(('status', 'status2', 'dept', 'dept2')) and pick_season(bb_sid):
                return SEASON_PICKER
            if command.endswith('status'):
                q = command.removesuffix('status')
                print(f"\nCalling bbtstatus with q={q}, g={g}, d={d}, bb_sid={bb_sid}, access={access}")
                return SQLCodes.bbtstatus(q, g, d, bb_sid, access, False)
            if command.endswith('status2'):
                q = command.removesuffix('status2')
                print(f"\nCalling bbtstatus2 with q={q}, g={g}, d={d}, bb_sid={bb_sid}, access={access}")
                return SQLCodes.bbtstatus(q, g, d, bb_sid, access, False, True)
            if command.endswith('dept'):
                q = command.removesuffix('dept')
                print(f"\nCalling bbtstatus with q={q}, g={g}, d={d}, bb_sid={bb_sid}, access={access}")
                return SQLCodes.bbtstatus(q, g, d, bb_sid, access, True)
            if command.endswith('dept2'):
                q = command.removesuffix('dept2')
                print(f"\nCalling bbtstatus with q={q}, g={g}, d={d}, bb_sid={bb_sid}, access={access}")
                return SQLCodes.bbtstatus(q, g, d, bb_sid, access, True, True)

        if (command.startswith('btm') or command.startswith('bbt') or command.startswith('gyjnbbt')) and command.endswith('active') and not command.endswith('inactive'):
            q = command.removesuffix('active')
            print(f"\nCalling bbtactive with q={q}, g={g}, d={d}, r={r}, access={access}")
            return SQLCodes.bbtactive(q, g, d, r, access)

        if (command.startswith('btm') or command.startswith('bbt') or command.startswith('gyjnbbt')) and command.endswith('inactive'):
            q, i = command.split('inactive')
            print(f"\nCalling bbtinactive with q={q}, g={g}, d={d}, r={r}, access={access}")
            return SQLCodes.bbtinactive(q, g, d, r, access)

        if (command.startswith('deptbtm') or command.startswith('deptbbt') or command.startswith('deptgyjnbbt')) and command.endswith('status'):
            q, i = command.split('status')
            i, q = q.split('dept')
            print(f"\nCalling deptbbtstatus with q={q}, d={d}, r={r}, access={access}")
            return SQLCodes.deptbbtstatus(q, d, r, access)

        if (command.startswith('deptbtm') or command.startswith('deptbbt') or command.startswith('deptgyjnbbt')) and command.endswith('active') and not command.endswith('inactive'):
            if d.endswith('[0-9]%') and '/' in user_message:
                i, d = user_message.split('/')
            q, i = command.split('active')
            i, q = q.split('dept')
            print(f"\nCalling deptbbtactive with q={q}, d={d}, r={r}, access={access}")
            return SQLCodes.deptbbtactive(q, d, r, access)

        if (command.startswith('deptbtm') or command.startswith('deptbbt') or command.startswith('deptgyjnbbt')) and command.endswith('inactive'):
            if d.endswith('[0-9]%') and '/' in user_message:
                i, d = user_message.split('/')
            q, i = command.split('inactive')
            i, q = q.split('dept')
            print(f"\nCalling deptbbtinactive with q={q}, d={d}, r={r}, access={access}")
            return SQLCodes.deptbbtinactive(q, d, r, access)

        if command.startswith('bbmission'):
            return "This function is no longer in use"
            standard = command.removeprefix('bbmission')
            standard = 'leaf' if standard == '' else standard
            if standard not in ['bbt','leaf','all','']:
                return "must select bbmission (leaf standard), bbt (bbt standard) or bbmissionall (leaf+bbt standard)"
            print(f"\nCalling bbmission with g={g}, d={d}, standard={standard}, ct={ct}, access={access}")
            return SQLCodes.bbmission(g, d, standard, ct, access)

        if command == 'classtoday':
            print(f"\nCalling classes with g={g}, d={d}, access={access}, timerange=today")
            return SQLCodes.classes(g, d, access, 'today')
        if command == 'classweek':
            print(f"\nCalling classes with g={g}, d={d}, access={access}, timerange=week")
            return SQLCodes.classes(g, d, access, 'week')

        if (command not in ('edutoday','eduyesterday','edulastweek','eduweek','eduseason','edulastseason')
                and not re.fullmatch(r'eduweek\d+', command) and command.startswith('edu')):
            day = command.removeprefix('edu')
            print(f"\nCalling edu with day={day}, g={g}, d={d}, access={access}")
            return SQLCodes.edu(day, g, d, access) if day != 'rev' else SQLCodes.edurev(g, d, access)

        if command == 'bbtmission':
            return "This function is no longer in use"
            d = '%' if access == 'EDU' else d
            print(f"\nCalling bbtmission with bb_sid={bb_sid}, d={d}, g={g}, type=se, ct={ct}, access={access}")
            return SQLCodes.bbtmission(bb_sid, d, g, 'se', ct, access)

        if command == 'bbtmissionpick':
            return "This function is no longer in use"
            d = '%' if access == 'EDU' else d
            print(f"\nCalling bbtmission with bb_sid={bb_sid}, d={d}, g={g}, type=pick, ct={ct}, access={access}")
            return SQLCodes.bbtmission(bb_sid, d, g, 'pick', ct, access)

        if command == 'bmt':
            return "This function is no longer in use"
            d = '%' if access == 'EDU' else d
            print(f"\nCalling bbtmission with bb_sid={bb_sid}, d={d}, g={g}, type=tie, ct={ct}, access={access}")
            return SQLCodes.bbtmission(bb_sid, d, g, 'tie', ct, access)

        if command.startswith('ctmission') or command.startswith('julymission'):
            if pick_season(bb_sid):
                return SEASON_PICKER
            variant = 'None'
            if command.startswith('julymission'):
                variant = 'July'
                command = command.replace('julymission','ctmission')
            plus = 0
            if '+' in command:
                command,plus = command.replace('+',''),1
            showgroups = 0
            if 'group' in command:
                command = command.replace('group','')
                showgroups = 1
            suffix = command.removeprefix('ctmission')
            leafbbt = {'all': (1,1),
                        'leaf': (1,0),
                        'bbt': (0,1),
                        '': (1,1)}.get(suffix, (1,1))
            if variant == 'July':
                print(f"\nCalling julymissionnew with bb_sid={bb_sid}, leaf={leafbbt[0]}, bbt={leafbbt[1]}, access={access}, d={d}, g={g}, ct={ct}, showgroups={showgroups}")
                return SQLCodes.julymissionnew(bb_sid, leafbbt[0], leafbbt[1], access, d, g, ct, showgroups)
            print(f"\nCalling ctmissionnew with bb_sid={bb_sid}, leaf={leafbbt[0]}, bbt={leafbbt[1]}, access={access}, d={d}, g={g}, ct={ct}, plus={plus}, showgroups={showgroups}")
            return SQLCodes.ctmissionnew(bb_sid, leafbbt[0], leafbbt[1], access, d, g, ct, plus, showgroups)
        
    # Dept and above functions
    if original_access != 'GGN' and access in ['%','MW[0-9]%','MW[0-9]%','MW','24','D[0-9]%','D1','D2','D3','D4','D5','D6','D7','D8','D9','D10','D11','D12','D13','D14','D15','D16','D17','D18','D19','D20','¹D[0-9]%','²D[0-9]%','¹D1','¹D2','¹D3','¹D4','¹D5','¹D6','¹D7','¹D8','¹D9','²D1','²D2','²D3','²D4','²D5','²D6','²D7','²D8','²D9','SFT','Geelong','Dept','M&W Dept','InnerSFT','MelbSFT','Senior','NF','¹','²','All','EDU','IT']:

        for task in ['church','youth','dept','tgw','member','gyjn','oev','iev','edu','sv','mt','cul','cult']:
            if command.startswith(task):
                timerange = command[len(task):]
                if timerange in ['today','yesterday','week','lastweek','season','lastseason'] or timerange.startswith('week'):
                    wn = 'None' if timerange[4:] == '' else timerange[4:]
                    if task in ['youth','dept','tgw','member']:
                        if pick_season(fmp_sid, timerange, fmp=True):
                            return SEASON_PICKER
                        print(f"\nCalling deptfmp with task={task}, timerange={timerange}, d={d}, fmp_sid={fmp_sid}, fmp_ss={fmp_ss}, ct={ct}, access={access}")
                        return SQLCodes.deptfmp(task, timerange, d, fmp_sid, fmp_ss, ct, access, wn)
                    if task in ['gyjn','oev','iev','edu','sv','mt','cul','cult']:
                        if pick_season(fmp_sid, timerange, fmp=True):
                            return SEASON_PICKER
                        print(f"\nCalling taskfmp with task={task}, timerange={timerange}, d={d}, fmp_sid={fmp_sid}, fmp_ss={fmp_ss}, ct={ct}, access={access}")
                        return SQLCodes.taskfmp(task, timerange, d, fmp_sid, fmp_ss, ct, access, wn)

        for task in ['church','youth','mw','dept','tgw','member','gyjn','oev','iev','edu','sv','mt','cul','cult']:
            if command.startswith(f'pp{task}'):
                timerange = command[len(f'pp{task}'):]
                if timerange in ['today','yesterday','week','lastweek','season','lastseason'] or timerange.startswith('week'):
                    wn = 'None' if timerange[4:] == '' else timerange[4:]
                    if task in ['youth','dept','tgw','member']:
                        if pick_season(fmp_sid, timerange, fmp=True):
                            return SEASON_PICKER
                        print(f"\nCalling deptpp with task={task}, timerange={timerange}, d={d}, fmp_sid={fmp_sid}, fmp_ss={fmp_ss}, ct={ct}, access={access}")
                        return SQLCodes.deptpp(task, timerange, d, fmp_sid, fmp_ss, ct, access, wn)
                    if task in ['gyjn','oev','iev','edu','sv','mt','cul','cult']:
                        if pick_season(fmp_sid, timerange, fmp=True):
                            return SEASON_PICKER
                        print(f"\nCalling taskpp with task={task}, timerange={timerange}, d={d}, fmp_sid={fmp_sid}, fmp_ss={fmp_ss}, ct={ct}, access={access}")
                        return SQLCodes.taskpp(task, timerange, d, fmp_sid, fmp_ss, ct, access, wn)

        if command in ('youthfm','deptfm'):
            print(f"\nCalling youthfm with d={d}")
            return SQLCodes.youthfm(d)
        if command == 'oldbbactive':
            print(f"\nCalling oldbbactive with d={d}")
            return SQLCodes.oldbbactive(d)
        if command == 'deptbbactive':
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling deptbbactive with d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.deptbbactive(d, bb_sid, access)
        if command == 'deptbbinactive':
            if pick_season(bb_sid):
                return SEASON_PICKER
            print(f"\nCalling deptbbinactive with d={d}, bb_sid={bb_sid}, access={access}")
            return SQLCodes.deptbbinactive(d, bb_sid, access)

        if command in ['youthmxpx','deptmxpx']:
            return "This function is no longer in use"
            print(f"\nCalling youthmxpx with d={d}")
            return SQLCodes.youthmxpx(d)

        if command == 'ctbbtmission':
            return "This function is no longer in use"
            print(f"\nCalling ctbbtmission with access={access}")
            return SQLCodes.ctbbtmission(access)

        if command.startswith('approve'):
            a, userUID, telID, i = command.split('#')
            print(f"\nCalling approve_new_user_request with userUID={userUID}, telID={telID}")
            return SQLCodes.approve_new_user_request(userUID, telID)

        if original_access in ['¹','²','All','EDU','IT']:
            if command == 'deptphone':
                print(f"\nCalling deptphone with d={d}")
                return SQLCodes.deptphone(d)

    if original_access in ('MT','IT'):
        if command.endswith('svcabsent'):
            if '/' not in user_message:
                return "To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. wedsvcabsent//D3</i>, or group with <code>/G#</code> <i>e.g. sunabsent/G10</i>"
            pm = 'MarkdownV2@@'
            filt, gd = ('Dept', d) if '//' in user_message else ('Grp', g)
            svctype = command.removesuffix('svcabsent')
            print(f"\nCalling svcabs with gd={gd}, svctype={svctype}, filt={filt}")
            return f'{pm}{SQLCodes.svcabs(gd, svctype, filt)}'

    if original_access in ('EDU','IT'):
        if command.endswith('eduabsent'):
            if '/' not in user_message:
                return "To avoid long lists, please specify dept with <code>//D#</code> <i>e.g. moneduabsent//D3</i>, or group with <code>/G#</code> <i>e.g. moneduabsent/G10</i>"
            pm = 'MarkdownV2@@'
            filt, gd = ('Dept', d) if '//' in user_message else ('Grp', g)
            edutype = command.removesuffix('eduabsent')
            print(f"\nCalling eduabs with gd={gd}, edutype={edutype}, filt={filt}")
            return f'{pm}{SQLCodes.eduabs(gd, edutype, filt)}'

    if original_access == 'IT':
        if command == 'todayfish':
            print(f"\nCalling todayfish with g={g}")
            return SQLCodes.todayfish(g)
        if command == 'weekfish':
            print(f"\nCalling weekfish with g={g}")
            return SQLCodes.weekfish(g)
        if command == 'seasonpick':
            print(f"\nCalling seasonpick with g={g}")
            return SQLCodes.seasonpick(g)
        if command == 'seasonfe':
            print(f"\nCalling seasonfe with g={g}")
            return SQLCodes.seasonfe(g)
        if command == 'todaympfe':
            print(f"\nCalling todaympfe with g={g}")
            return SQLCodes.todaympfe(g)
        if command == 'weekmpfe':
            print(f"\nCalling weekmpfe with g={g}")
            return SQLCodes.weekmpfe(g)
        if command == 'mxlist':
            print(f"\nCalling mxlist with g={g}")
            return SQLCodes.mxlist(g)
        if command == 'pxlist':
            print(f"\nCalling pxlist with g={g}")
            return SQLCodes.pxlist(g)
        if command == 'bbpick':
            print(f"\nCalling bbpick with g={g}")
            return SQLCodes.bbpick(g)
        if command == 'bbfe':
            print(f"\nCalling bbfe with g={g}")
            return SQLCodes.bbfe(g)
        if command == 'fmlist':
            print(f"\nCalling fmlist with g={g}")
            return SQLCodes.fmlist(g)

        if command == 'ev':
            i, id = user_message.split('/')
            if access == 'IT':
                print(f"\nCalling ev with id={id}")
                return SQLCodes.ev(id)
            if access in ['MW[0-9]%','MW','24','D[0-9]%','D1','D2','D3','D4','D5','D6','D7','D8','D9','D10','D11','D12','D13','D14','D15','D16','D17','D18','D19','D20','¹D[0-9]%','²D[0-9]%','¹D1','¹D2','¹D3','¹D4','¹D5','¹D6','¹D7','¹D8','¹D9','²D1','²D2','²D3','²D4','²D5','²D6','²D7','²D8','²D9','SFT','Geelong','Dept','M&W Dept','InnerSFT','MelbSFT','Senior','NF']:
                idlist = SQLCodes.idlist('dept', d)
            if access in ('Group','CUL'):
                idlist = SQLCodes.idlist('group', g)
            if int(id) in idlist:
                print(f"\nCalling ev with id={id}")
                return SQLCodes.ev(id)
            else:
                return 'Sorry, you cannot access this member ID'

    return "Sorry, I don't recognise that command. Please type 'commands' for a list of commands"