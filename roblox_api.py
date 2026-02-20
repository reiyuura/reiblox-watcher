import requests

BASE_USERS = "https://users.roblox.com/v1/users"
BASE_FRIENDS = "https://friends.roblox.com/v1/users"


# ================= RESOLVE MANY =================
def _resolve_users(user_ids):
    """Batch resolve Roblox user ids → name/display"""
    if not user_ids:
        return {}

    r = requests.post(
        "https://users.roblox.com/v1/users",
        json={"userIds": user_ids},
        timeout=10
    )

    data = r.json().get("data", [])
    mapping = {}

    for u in data:
        name = u.get("displayName") or u.get("name") or "Unknown"
        mapping[u["id"]] = name

    return mapping


# ================= GENERIC LIST FETCH =================
def _fetch_user_ids(url):
    r = requests.get(url, timeout=10)
    data = r.json().get("data", [])
    return [u["id"] for u in data]


def _build_users(user_ids):
    names = _resolve_users(user_ids)

    users = []
    for uid in user_ids:
        name = names.get(uid, "Unknown")
        users.append({
            "id": uid,
            "name": name,
            "profile": f"https://www.roblox.com/users/{uid}/profile"
        })
    return users


# ================= RESOLVE USERNAME =================
def resolve_username(username: str):
    r = requests.post(
        "https://users.roblox.com/v1/usernames/users",
        json={"usernames": [username], "excludeBannedUsers": True},
        timeout=10
    )
    data = r.json().get("data", [])
    return data[0] if data else None


# ================= USER INFO =================
def get_user_info(user_id: int):
    info = requests.get(
        f"{BASE_USERS}/{user_id}",
        timeout=10
    ).json()

    friends = requests.get(
        f"{BASE_FRIENDS}/{user_id}/friends/count",
        timeout=10
    ).json()

    followers = requests.get(
        f"{BASE_FRIENDS}/{user_id}/followers/count",
        timeout=10
    ).json()

    following = requests.get(
        f"{BASE_FRIENDS}/{user_id}/followings/count",
        timeout=10
    ).json()

    return {
        "id": info["id"],
        "username": info["name"],
        "display": info.get("displayName") or info["name"],
        "description": info.get("description"),
        "created": info.get("created"),
        "banned": info.get("isBanned", False),
        "friends": friends.get("count", 0),
        "followers": followers.get("count", 0),
        "following": following.get("count", 0)
    }


def get_friend_count(user_id: int):
    r = requests.get(
        f"https://friends.roblox.com/v1/users/{user_id}/friends/count",
        timeout=10
    )
    return r.json().get("count", 0)

# ================= FRIENDS =================
def get_friends(user_id: int):
    ids = _fetch_user_ids(f"{BASE_FRIENDS}/{user_id}/friends")
    return _build_users(ids)


# ================= FOLLOWERS =================
def get_followers(user_id: int):
    ids = _fetch_user_ids(f"{BASE_FRIENDS}/{user_id}/followers")
    return _build_users(ids)


# ================= FOLLOWING =================
def get_following(user_id: int):
    ids = _fetch_user_ids(f"{BASE_FRIENDS}/{user_id}/followings")
    return _build_users(ids)