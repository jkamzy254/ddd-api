import asyncio

from dotenv import load_dotenv, find_dotenv
import os
load_dotenv(find_dotenv())

from .responses import Responses as R
from .responses.sqlcodes import SQLCodes
import warnings
import logging
import re
import html
import traceback

from telegram import ForceReply, Update, Bot, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

from .responses.regrouping_handler import ptb_church_regrp_button
from .responses.ct_report_handler import ptb_ct_report_button, ptb_ct_report_command

bot = Bot(token=os.environ.get('CODEY_BOT_TOKEN'))

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
# set higher logging level for httpx to avoid all GET and POST requests being logged
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

# Define a few command handlers. These usually take the two arguments update and 
# context.
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user
    await update.message.reply_html(
        rf"Hi {user.mention_html()}!",
        reply_markup=ForceReply(selective=True),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /help is issued."""
    await update.message.reply_text("Help!")




async def run_blocking(func, *args):
    """Run slow database code in a worker thread, so the bot keeps answering other users meanwhile."""
    return await asyncio.get_running_loop().run_in_executor(None, func, *args)


async def send_response(message, context, response):
    """Send a bot_responses() reply to the chat that `message` belongs to."""
    if isinstance(response, list):
        print(response)
        response, new_message, recipient_id = response
        print(response)
        pm = 'Markdown' if new_message.startswith('Telegram user') else 'HTML'
        print(f"Parse_mode = {pm}")
        await context.bot.sendMessage(chat_id=recipient_id, text=new_message, parse_mode=pm)
    else:
        PREFIXES = ('Markdown@@', 'MarkdownV2@@', 'HTML@@')
        if response.startswith(PREFIXES):
            pm, _, response = response.partition('@@')
        else:
            pm = 'HTML'

    if len(response) <= 4096:
        if pm in ('Markdown', 'MarkdownV2'):
            print(f'Using {pm}')
            replacements = [('<b>','*'),('</b>','*'),('<i>','_'),('</i>','_'),('<pre>','```'),('</pre>','```')]
            if pm == 'MarkdownV2':
                replacements += [('<u>','__'),('</u>','__')]
            else:
                replacements += [('<u>',''),('</u>','')]
            for old, new in replacements:
                response = response.replace(old, new)
            await message.reply_text(response, parse_mode=pm)
        else:
            print('Using HTML')
            await message.reply_text(response, parse_mode='HTML')

    elif len(response) <= 49152:
        print('Splitting message into chunks of 4096 characters due to Telegram limit')
        response = re.sub(r'</?(?:b|i|u|pre)>', '', response)
        # Only send chunks that actually have content
        for i in range(0, len(response), 4096):
            chunk = response[i:i+4096]
            if chunk:
                await message.reply_text(f'<pre>{chunk}</pre>', parse_mode='HTML')
    else:
        await message.reply_text("Maximum character limit (49152) exceeded", parse_mode='HTML')


async def send_season_picker(message, original_text):
    """Ask which season to use: one button per active season. Pressing one runs the command for that season."""
    seasons = await run_blocking(SQLCodes.active_seasons)
    if not seasons:
        await message.reply_text("There are no active seasons right now.")
        return

    buttons = []
    for sid, name in seasons:
        data = f"season|{sid}|{original_text}"
        if len(data.encode('utf-8')) > 64:   # Telegram's limit for button data
            await message.reply_text("That command is too long to use with the season buttons.")
            return
        buttons.append([InlineKeyboardButton(name, callback_data=data)])   # one button per row

    await message.reply_text("📅 Which season?", reply_markup=InlineKeyboardMarkup(buttons))


async def handle_season_choice(update, context):
    """A season button was pressed (season|<sid>|<command>): run the command for that season."""
    query = update.callback_query
    await query.answer()   # stops the loading spinner on the button

    _, sid, original_text = query.data.split('|', 2)   # maxsplit 2 keeps "bbstatus|name" intact

    # Only accept seasons that are still active. This also stops tampered button data reaching SQL.
    active = dict(await run_blocking(SQLCodes.active_seasons))
    if sid not in active:
        await query.edit_message_text("That season is no longer active. Please send the command again.")
        return

    await query.edit_message_text(f"📅 {active[sid]}")   # replaces the buttons with the chosen season

    id = query.message.chat.id
    tname = str(update.effective_chat.first_name)
    print(f'[{tname}/{id}] {original_text} (season {sid})')
    response = await run_blocking(R.bot_responses, id, tname, original_text, sid)
    await send_response(query.message, context, response)


async def handle_message(update, context):
    warnings.filterwarnings('ignore')
    id = update.message.chat.id
    tname = str(update.effective_chat.first_name)
    text = str(update.message.text)
    print(f'[{tname}/{id}] {text}')
    # response = R.bot_responses(id,tname,text)
    response = await run_blocking(R.bot_responses, id, tname, text)

    if isinstance(response, dict) and response.get('picker') == 'season':   # R.SEASON_PICKER: ask which season first
        await send_season_picker(update.message, text)
        return

    await send_response(update.message, context, response)


async def error(update, context):
    err = context.error
    tb = ''.join(traceback.format_exception(type(err), err, err.__traceback__))

    # Note: Update can be None for polling/network errors
    msg = getattr(update, 'effective_message', None)
    user = getattr(update, 'effective_user', None)
    who = f"{user.first_name}/{user.id}" if user else 'unknown'
    text = msg.text if msg and msg.text else '(no message)'

    print('\n' + '=' * 70)
    print(f"ERROR handling [{who}] {text!r}")
    print(tb)
    print('=' * 70 + '\n')

    # Tell the user something went wrong
    if msg:
        try:
            await msg.reply_text("Sorry, something went wrong with that command.")
        except Exception:
            pass

    # Send IT end of traceback
    try:
        await context.bot.send_message(
            chat_id=659275499, # Scott
            text=(f"<b>⚠️ Codey error</b>\n[{html.escape(who)}] {html.escape(text)}\n\n"
                  f"<pre>{html.escape(tb[-3500:])}</pre>"),
            parse_mode='HTML')
    except Exception as e:
        print(f"Couldn't send error alert: {e!r}")



def main():
    """Start the bot."""
    # Create the Application and pass it your bot's token.
    token = os.environ.get('CODEY_BOT_TOKEN')
    application = Application.builder().token(token).concurrent_updates(True).build()

    # on different commands - answer in Telegram
    # application.add_handler(CommandHandler("start", start))
    # application.add_handler(CommandHandler("help", help_command))

    # on non command i.e message - echo the message on Telegram
    # application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))
    # Church Regrouping Accept/Decline buttons (crg:a:<id> / crg:d:<id>). Keep this ahead of
    # any CallbackQueryHandler added later without a pattern, or it would take these presses.
    application.add_handler(CallbackQueryHandler(ptb_church_regrp_button, pattern=r'^crg:'))
    # CT Attendance class reports (moved from Centri): /ctreport, /ctgroup and the report
    # buttons (ctr:...). Ahead of handle_message, which takes every text, commands included.
    application.add_handler(CommandHandler(['ctreport', 'ctgroup'], ptb_ct_report_command))
    application.add_handler(CallbackQueryHandler(ptb_ct_report_button, pattern=r'^ctr:'))
    # Season buttons (season|<sid>|<command>), sent when a report needs a season chosen first
    application.add_handler(CallbackQueryHandler(handle_season_choice, pattern=r'^season\|'))
    application.add_handler(MessageHandler(filters.TEXT, handle_message))
    application.add_error_handler(error)

    # Run the bot until the user presses Ctrl-C
    # application.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)
    application.run_polling(allowed_updates=Update.ALL_TYPES)

    return application


# if __name__ == "__main__":
#     main()