import time
from datetime import datetime
import random
from db import conn, cur
from roblox_api import get_friend_count, get_friends
from logger import log


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def duration_str(ms_diff):
    days = ms_diff // 86400000
    if days <= 0:
        return "<1 hari"
    return f"{days} hari"


def check_user(app, chat_id, user_id, username):
    ts = int(time.time() * 1000)

    current = get_friends(user_id)

    cur.execute("""
        SELECT friend_id, username, first_seen
        FROM friends
        WHERE owner_id=? AND is_active=1
    """, (user_id,))
    rows = cur.fetchall()

    old = {r[0]: {"name": r[1], "first_seen": r[2]} for r in rows}
    current_ids = {f["id"] for f in current}

    new_list = []
    removed_list = []

    # NEW
    for f in current:
        if f["id"] not in old:
            cur.execute("""
                INSERT OR REPLACE INTO friends
                VALUES (?, ?, ?, ?, ?, 1)
            """, (user_id, f["id"], f["name"], ts, ts))

            new_list.append({
                "id": f["id"],
                "name": f["name"],
                "profile": f"https://www.roblox.com/users/{f['id']}/profile"
            })
        else:
            cur.execute("""
                UPDATE friends
                SET last_seen=?, is_active=1
                WHERE owner_id=? AND friend_id=?
            """, (ts, user_id, f["id"]))

    # REMOVED
    for fid, data in old.items():
        if fid not in current_ids:
            cur.execute("""
                UPDATE friends
                SET is_active=0, last_seen=?
                WHERE owner_id=? AND friend_id=?
            """, (ts, user_id, fid))

            removed_list.append({
                "id": fid,
                "name": data["name"],
                "profile": f"https://www.roblox.com/users/{fid}/profile",
                "first_seen": data["first_seen"]
            })

    conn.commit()

    # LOG
    log(f"{username} +{len(new_list)} -{len(removed_list)}")

    # SEND NEW
    if new_list:
        lines = [
            f"• [{u['name']}]({u['profile']})"
            for u in new_list
        ]

        text = f"""👤 {username} menambahkan teman baru
🕒 {now_str()}

""" + "\n".join(lines)

        app.loop.create_task(
            app.send_message(
                chat_id,
                text,
                disable_web_page_preview=True
            )
        )

    # SEND REMOVED
    if removed_list:
        lines = []
        for u in removed_list:
            dur = duration_str(ts - u["first_seen"])
            lines.append(
                f"• [{u['name']}]({u['profile']}) (±{dur})"
            )

        text = f"""❌ {username} menghapus teman
🕒 {now_str()}

""" + "\n".join(lines)

        app.loop.create_task(
            app.send_message(
                chat_id,
                text,
                disable_web_page_preview=True
            )
        )


def monitor_loop(app, chat_id, poll_minutes):
    log("Adaptive monitor started")

    NORMAL_MIN = 240      # 4 min
    NORMAL_MAX = 420      # 7 min
    FAST_INTERVAL = 60    # 1 min
    FAST_CYCLES_MAX = 5

    fast_cycles = 0
    last_counts = {}

    while True:
        cur.execute("""
            SELECT roblox_user_id, username
            FROM watched_users
            WHERE is_active=1
        """)
        users = cur.fetchall()

        change_detected = False

        for uid, uname in users:
            try:
                current_count = get_friend_count(uid)
                prev_count = last_counts.get(uid)

                if prev_count is None:
                    last_counts[uid] = current_count
                    continue

                # COUNT CHANGE → FULL CHECK
                if current_count != prev_count:
                    log(f"{uname} count change {prev_count}->{current_count}")
                    check_user(app, chat_id, uid, uname)
                    change_detected = True

                last_counts[uid] = current_count

            except Exception as e:
                log(f"Monitor error {uname}: {e}")

        # ADAPTIVE INTERVAL
        if change_detected:
            fast_cycles = FAST_CYCLES_MAX
            sleep_sec = FAST_INTERVAL
            log("Burst mode")
        elif fast_cycles > 0:
            fast_cycles -= 1
            sleep_sec = FAST_INTERVAL
            log(f"Burst continue ({fast_cycles})")
        else:
            sleep_sec = random.randint(NORMAL_MIN, NORMAL_MAX)
            log("Normal mode")

        log(f"Sleep {sleep_sec}s")
        time.sleep(sleep_sec)