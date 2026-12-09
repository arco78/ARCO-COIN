import asyncio
import hashlib
import hmac
import json
import logging
import os
import sqlite3
import time
from urllib.parse import parse_qsl

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("arco")

BASE = os.path.dirname(os.path.abspath(__file__))
BOT_TOKEN = os.environ["BOT_TOKEN"]
OWNER_ID = int(os.getenv("OWNER_ID", "6546431946"))
CHANNEL = os.getenv("CHANNEL", "@arco_muzzz")
WEBAPP_URL = (os.getenv("WEBAPP_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
DB_PATH = os.getenv("DB_PATH", os.path.join(BASE, "arco.db"))

REGEN = 2.0            # energiya tiklanishi (1 soniyada)
OFFLINE_CAP = 10800    # oflayn daromad maksimal 3 soat
TURBO_SECONDS = 20
TURBO_COOLDOWN = 3600
SIGNUP_BONUS = 2500
INVITE_BONUS = 5000
CHANNEL_REWARD = 25000
L1_PCT, L2_PCT = 0.10, 0.05

# ---------------------------------------------------------------- DB
CON = sqlite3.connect(DB_PATH, check_same_thread=False)
CON.row_factory = sqlite3.Row
CON.execute(
    """CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY, username TEXT, name TEXT,
    balance REAL DEFAULT 0, energy REAL DEFAULT 1500,
    tap_lvl INTEGER DEFAULT 1, en_lvl INTEGER DEFAULT 1, pr_lvl INTEGER DEFAULT 0,
    last_ts REAL DEFAULT 0, last_tap REAL DEFAULT 0,
    turbo_until REAL DEFAULT 0, turbo_used REAL DEFAULT 0,
    ref1 INTEGER, ref2 INTEGER, ref_earned REAL DEFAULT 0,
    daily_ts REAL DEFAULT 0, streak INTEGER DEFAULT 0,
    task_channel INTEGER DEFAULT 0, created REAL DEFAULT 0)"""
)
CON.commit()

FIELDS = [
    "username", "name", "balance", "energy", "tap_lvl", "en_lvl", "pr_lvl",
    "last_ts", "last_tap", "turbo_until", "turbo_used", "ref_earned",
    "daily_ts", "streak", "task_channel",
]


def get_row(uid):
    r = CON.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    return dict(r) if r else None


def create_user(uid, username, name, ref=None):
    now = time.time()
    ref1 = ref2 = None
    if ref and ref != uid:
        inv = get_row(ref)
        if inv:
            ref1 = ref
            ref2 = inv.get("ref1")
            CON.execute(
                "UPDATE users SET balance=balance+?, ref_earned=ref_earned+? WHERE id=?",
                (INVITE_BONUS, INVITE_BONUS, ref),
            )
    CON.execute(
        "INSERT INTO users(id,username,name,balance,energy,last_ts,ref1,ref2,created) VALUES(?,?,?,?,?,?,?,?,?)",
        (uid, username, name, SIGNUP_BONUS, 1500, now, ref1, ref2, now),
    )
    CON.commit()
    return get_row(uid)


def save(u):
    sets = ",".join(f"{k}=?" for k in FIELDS)
    CON.execute(f"UPDATE users SET {sets} WHERE id=?", [u[k] for k in FIELDS] + [u["id"]])
    CON.commit()


# ---------------------------------------------------------------- Game logic
def tap_value(u): return 4 + u["tap_lvl"]
def max_energy(u): return 1000 + 500 * u["en_lvl"]
def profit_hr(u): return 500 * u["pr_lvl"]


def cost(u, kind):
    if kind == "tap": return int(500 * 1.8 ** (u["tap_lvl"] - 1))
    if kind == "energy": return int(400 * 1.7 ** (u["en_lvl"] - 1))
    return int(2000 * 1.6 ** u["pr_lvl"])


def refresh(u, now):
    dt = max(0, now - (u["last_ts"] or now))
    u["energy"] = min(max_energy(u), u["energy"] + dt * REGEN)
    u["balance"] += profit_hr(u) * min(dt, OFFLINE_CAP) / 3600
    u["last_ts"] = now


def state(u, now, app):
    c = CON.execute
    l1 = c("SELECT COUNT(*) FROM users WHERE ref1=?", (u["id"],)).fetchone()[0]
    l2 = c("SELECT COUNT(*) FROM users WHERE ref2=?", (u["id"],)).fetchone()[0]
    turbo_left = max(0, u["turbo_until"] - now)
    cd = 0 if turbo_left > 0 else max(0, u["turbo_used"] + TURBO_COOLDOWN - now)
    return {
        "balance": u["balance"], "energy": u["energy"], "max_energy": max_energy(u),
        "regen": REGEN, "tap_value": tap_value(u), "profit_hr": profit_hr(u),
        "turbo_left": turbo_left, "turbo_cd": cd, "turbo_mult": 5,
        "tap_lvl": u["tap_lvl"], "en_lvl": u["en_lvl"], "pr_lvl": u["pr_lvl"],
        "cost_tap": cost(u, "tap"), "cost_energy": cost(u, "energy"), "cost_profit": cost(u, "profit"),
        "name": u["username"] or u["name"] or "player",
        "l1": l1, "l2": l2, "ref_earned": u["ref_earned"], "l1_pct": 10, "l2_pct": 5,
        "link": f"https://t.me/{app['bot_username']}?start=ref_{u['id']}",
        "daily_wait": max(0, u["daily_ts"] + 86400 - now), "streak": u["streak"],
        "task_channel": u["task_channel"], "channel": CHANNEL,
        "daily_next": 1000 * min(u["streak"] + 1, 10),
        "channel_reward": CHANNEL_REWARD,
    }


# ---------------------------------------------------------------- Auth
def check_init(init_data):
    try:
        data = dict(parse_qsl(init_data, keep_blank_values=True))
        h = data.pop("hash", None)
        s = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, s.encode(), hashlib.sha256).hexdigest()
        if not h or not hmac.compare_digest(calc, h):
            return None
        if time.time() - int(data.get("auth_date", 0)) > 86400:
            return None
        return json.loads(data["user"]), data.get("start_param", "")
    except Exception:
        return None


def parse_ref(p):
    if p and p.startswith("ref_") and p[4:].isdigit():
        return int(p[4:])
    return None


def authed(fn):
    async def handler(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"error": "bad request"}, status=400)
        res = check_init(body.get("initData", ""))
        if not res:
            return web.json_response({"error": "auth"}, status=401)
        tg_user, start_param = res
        uid = tg_user["id"]
        u = get_row(uid)
        if not u:
            u = create_user(uid, tg_user.get("username"), tg_user.get("first_name"), parse_ref(start_param))
        else:
            u["username"] = tg_user.get("username") or u["username"]
            u["name"] = tg_user.get("first_name") or u["name"]
        now = time.time()
        refresh(u, now)
        out = await fn(u, body, request.app, now)
        save(u)
        if isinstance(out, dict) and "error" not in out and "rows" not in out:
            out = {"state": state(u, now, request.app), **out}
        elif isinstance(out, dict) and "error" in out:
            out["state"] = state(u, now, request.app)
        return web.json_response(out)
    return handler


# ---------------------------------------------------------------- API
@authed
async def h_state(u, body, app, now):
    return {}


@authed
async def h_tap(u, body, app, now):
    n = int(body.get("taps", 0) or 0)
    n = max(0, min(n, int(u["energy"]), 60))
    allowed = 30 + ((now - u["last_tap"]) * 20 if u["last_tap"] else 0)
    n = min(n, int(allowed))
    if n:
        mult = 5 if u["turbo_until"] > now else 1
        earn = n * tap_value(u) * mult
        u["balance"] += earn
        u["energy"] -= n
        u["last_tap"] = now
        if u.get("ref1"):
            pass
        row = CON.execute("SELECT ref1, ref2 FROM users WHERE id=?", (u["id"],)).fetchone()
        if row and row["ref1"]:
            b = earn * L1_PCT
            CON.execute("UPDATE users SET balance=balance+?, ref_earned=ref_earned+? WHERE id=?", (b, b, row["ref1"]))
        if row and row["ref2"]:
            b = earn * L2_PCT
            CON.execute("UPDATE users SET balance=balance+?, ref_earned=ref_earned+? WHERE id=?", (b, b, row["ref2"]))
    return {}


@authed
async def h_turbo(u, body, app, now):
    if u["turbo_until"] > now:
        return {"error": "Turbo allaqachon yoniq"}
    if now - u["turbo_used"] < TURBO_COOLDOWN:
        return {"error": "Turbo hali tayyor emas"}
    u["turbo_until"] = now + TURBO_SECONDS
    u["turbo_used"] = now
    return {"msg": "Turbo x5 yoqildi!"}


@authed
async def h_upgrade(u, body, app, now):
    kind = body.get("kind")
    if kind not in ("tap", "energy", "profit"):
        return {"error": "noto'g'ri"}
    c = cost(u, kind)
    if u["balance"] < c:
        return {"error": "Coin yetarli emas"}
    u["balance"] -= c
    if kind == "tap": u["tap_lvl"] += 1
    elif kind == "energy": u["en_lvl"] += 1
    else: u["pr_lvl"] += 1
    return {"msg": "Yaxshilandi!"}


@authed
async def h_daily(u, body, app, now):
    if now - u["daily_ts"] < 86400:
        return {"error": "Hali erta, keyinroq keling"}
    u["streak"] = u["streak"] + 1 if now - u["daily_ts"] < 172800 else 1
    reward = 1000 * min(u["streak"], 10)
    u["balance"] += reward
    u["daily_ts"] = now
    return {"msg": f"+{reward} $ARCO"}


@authed
async def h_channel(u, body, app, now):
    if u["task_channel"]:
        return {"error": "Allaqachon olingan"}
    try:
        m = await app["bot"].get_chat_member(CHANNEL, u["id"])
        ok = m.status in ("member", "administrator", "creator")
    except Exception as e:
        log.warning("get_chat_member: %s", e)
        ok = False
    if not ok:
        return {"error": f"Avval {CHANNEL} kanaliga obuna bo'ling"}
    u["task_channel"] = 1
    u["balance"] += CHANNEL_REWARD
    return {"msg": f"+{CHANNEL_REWARD} $ARCO"}


@authed
async def h_top(u, body, app, now):
    rows = CON.execute(
        "SELECT id, username, name, balance FROM users ORDER BY balance DESC LIMIT 20"
    ).fetchall()
    out = [{"name": r["username"] or r["name"] or "player", "balance": r["balance"], "me": r["id"] == u["id"]} for r in rows]
    place = CON.execute("SELECT COUNT(*)+1 FROM users WHERE balance>?", (u["balance"],)).fetchone()[0]
    return {"rows": out, "place": place, "state": state(u, now, app)}


async def index(request):
    return web.FileResponse(os.path.join(BASE, "static", "index.html"))


async def health(request):
    return web.Response(text="ok")


# ---------------------------------------------------------------- Bot
dp = Dispatcher()


def open_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🪙 ARCO Coin o'ynash", web_app=WebAppInfo(url=WEBAPP_URL))]]
    )


@dp.message(CommandStart())
async def start(m: Message, command: CommandObject):
    ref = parse_ref(command.args)
    if not get_row(m.from_user.id):
        create_user(m.from_user.id, m.from_user.username, m.from_user.first_name, ref)
    await m.answer(
        "🎄 ARCO Coin'ga xush kelibsiz!\n\nTanga ustiga bosing, $ARCO ishlang, "
        "do'stlaringizni taklif qiling (10% / 5%) va reytingda 1-o'rinni egallang!",
        reply_markup=open_kb(),
    )


@dp.message(Command("stats"))
async def stats(m: Message):
    if m.from_user.id != OWNER_ID:
        return
    n, total = CON.execute("SELECT COUNT(*), COALESCE(SUM(balance),0) FROM users").fetchone()
    await m.answer(f"👥 Foydalanuvchilar: {n}\n💰 Jami $ARCO: {int(total):,}")


async def main():
    if not WEBAPP_URL:
        raise SystemExit("WEBAPP_URL yoki RENDER_EXTERNAL_URL kerak")
    bot = Bot(BOT_TOKEN)
    me = await bot.get_me()
    app = web.Application()
    app["bot"] = bot
    app["bot_username"] = me.username
    app.router.add_get("/", index)
    app.router.add_get("/health", health)
    for name, h in [("state", h_state), ("tap", h_tap), ("turbo", h_turbo), ("upgrade", h_upgrade),
                    ("daily", h_daily), ("channel", h_channel), ("top", h_top)]:
        app.router.add_post(f"/api/{name}", h)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "10000"))).start()
    try:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text="ARCO Coin", web_app=WebAppInfo(url=WEBAPP_URL))
        )
    except Exception as e:
        log.warning("menu button: %s", e)
    await bot.delete_webhook(drop_pending_updates=True)
    log.info("Bot ishga tushdi: @%s | %s", me.username, WEBAPP_URL)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
