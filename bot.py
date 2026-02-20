import time
import threading
from pyrogram import Client, filters, idle
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from config import API_ID, API_HASH, BOT_TOKEN, CHAT_ID, POLL_MINUTES
from roblox_api import (
    resolve_username,
    get_user_info,
    get_friends,
    get_followers,
    get_following
)
from db import cur, conn
from monitor import monitor_loop
from logger import log


app = Client(
    "roblox_watcher_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN
)


# ================= HELP =================
def help_text():
    return """🤖 Roblox Watcher

/adduser <username>
/removeuser <username>
/list
/about <username>
"""


# ================= START =================
@app.on_message(filters.command("start") & filters.user(CHAT_ID))
async def start(_, msg):
    log("/start")
    await msg.reply(help_text())


@app.on_message(filters.command("help") & filters.user(CHAT_ID))
async def help_cmd(_, msg):
    log("/help")
    await msg.reply(help_text())


# ================= ADD =================
@app.on_message(filters.command("adduser") & filters.user(CHAT_ID))
async def adduser(_, msg):
    if len(msg.command) < 2:
        await msg.reply("Contoh: /adduser reiyuura")
        return

    username = msg.command[1]
    log(f"/adduser {username}")

    data = resolve_username(username)
    if not data:
        await msg.reply("User tidak ditemukan")
        return

    # SAVE WATCH USER
    cur.execute("""
        INSERT OR REPLACE INTO watched_users
        VALUES (?, ?, ?, 1)
    """, (data["id"], data["name"], int(time.time()*1000)))

    # SNAPSHOT FRIENDS
    friends = get_friends(data["id"])
    ts = int(time.time() * 1000)

    for f in friends:
        cur.execute("""
            INSERT OR REPLACE INTO friends
            VALUES (?, ?, ?, ?, ?, 1)
        """, (data["id"], f["id"], f["name"], ts, ts))

    conn.commit()

    await msg.reply(
        f"""✅ Mulai pantau {data['name']}

Teman saat ini: {len(friends)}

Mode watching aktif 👀"""
    )

# ================= REMOVE =================
@app.on_message(filters.command("removeuser") & filters.user(CHAT_ID))
async def removeuser(_, msg):
    if len(msg.command) < 2:
        await msg.reply("Contoh: /removeuser reiyuura")
        return

    username = msg.command[1]
    log(f"/removeuser {username}")

    cur.execute("""
        UPDATE watched_users SET is_active=0
        WHERE username=?
    """, (username,))
    conn.commit()

    await msg.reply(f"🗑️ Stop pantau {username}")


# ================= LIST =================
@app.on_message(filters.command("list") & filters.user(CHAT_ID))
async def listuser(_, msg):
    log("/list")

    cur.execute("""
        SELECT username FROM watched_users
        WHERE is_active=1
    """)
    rows = cur.fetchall()

    if not rows:
        await msg.reply("Belum ada user")
        return

    txt = "\n".join("• " + r[0] for r in rows)
    await msg.reply("👀 Watch list:\n" + txt)


# ================= ABOUT =================
@app.on_message(filters.command("about") & filters.user(CHAT_ID))
async def about(_, msg):
    if len(msg.command) < 2:
        await msg.reply("Contoh: /about reiyuura")
        return

    username = msg.command[1]
    log(f"/about {username}")

    data = resolve_username(username)
    if not data:
        await msg.reply("User tidak ditemukan")
        return

    await send_about(msg, data["id"])


async def send_about(msg, user_id):
    info = get_user_info(user_id)

    text = f"""Roblox user information:

User_id: {info['id']}
Alias: {info['username']}
Display_name: {info['display']}
Description: {info['description'] or 'None'}
Is_banned: {info['banned']}

Friends: {info['friends']}
Followers: {info['followers']}
Following: {info['following']}

Join_date: {info['created']}

Profile URL:
https://www.roblox.com/users/{info['id']}/profile
"""

    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Friends", callback_data=f"friends:{user_id}"),
            InlineKeyboardButton("Followers", callback_data=f"followers:{user_id}")
        ],
        [
            InlineKeyboardButton("Following", callback_data=f"following:{user_id}")
        ]
    ])

    await msg.reply(text, reply_markup=kb)


# ================= CALLBACK =================
@app.on_callback_query(filters.user(CHAT_ID))
async def callbacks(_, query):
    data = query.data
    log(f"Button {data}")

    action, user_id = data.split(":")
    user_id = int(user_id)

    if action == "friends":
        await show_list(query, user_id, "friends")

    elif action == "followers":
        await show_list(query, user_id, "followers")

    elif action == "following":
        await show_list(query, user_id, "following")

    elif action == "back":
        await show_about(query, user_id)


async def show_list(query, user_id, mode):
    if mode == "friends":
        data = get_friends(user_id)
        title = "Friends"

    elif mode == "followers":
        data = get_followers(user_id)
        title = "Followers"

    elif mode == "following":
        data = get_following(user_id)
        title = "Following"

    if not data:
        text = f"{title}: kosong"
    else:
        names = [
    f"[{u['name']}]({u['profile']})"
    for u in data[:30]
]
        text = f"{title}:\n• " + "\n• ".join(names)

    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅ Back", callback_data=f"back:{user_id}")]
    ])

    await query.message.edit_text(
    text,
    reply_markup=kb,
    disable_web_page_preview=True
)


async def show_about(query, user_id):
    info = get_user_info(user_id)

    text = f"""Roblox user information:

User_id: {info['id']}
Alias: {info['username']}
Display_name: {info['display']}
Description: {info['description'] or 'None'}
Is_banned: {info['banned']}

Friends: {info['friends']}
Followers: {info['followers']}
Following: {info['following']}

Join_date: {info['created']}

Profile URL:
https://www.roblox.com/users/{info['id']}/profile
"""

    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Friends", callback_data=f"friends:{user_id}"),
            InlineKeyboardButton("Followers", callback_data=f"followers:{user_id}")
        ],
        [
            InlineKeyboardButton("Following", callback_data=f"following:{user_id}")
        ]
    ])

    await query.message.edit_text(text, reply_markup=kb)


# ================= MAIN =================
def main():
    app.start()

    t = threading.Thread(
        target=monitor_loop,
        args=(app, CHAT_ID, POLL_MINUTES),
        daemon=True
    )
    t.start()

    log("Bot jalan...")
    idle()


if __name__ == "__main__":
    main()