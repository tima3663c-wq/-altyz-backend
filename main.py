from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import aiosqlite, hashlib, hmac, json, os, time, urllib.parse

BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬ_ТОКЕН_СЮДА")
DB = "/data/game.db"

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

async def init_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, username TEXT, balance INTEGER DEFAULT 1000000,
            deposited INTEGER DEFAULT 0, withdrawn INTEGER DEFAULT 0, created_at INTEGER)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS promo (
            code TEXT PRIMARY KEY, amount INTEGER, max_uses INTEGER, used INTEGER DEFAULT 0)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS promousers (
            code TEXT, user_id INTEGER)""")
        await db.commit()

def check_init_data(init_data: str):
    try:
        vals = dict(urllib.parse.parse_qsl(init_data))
        h = vals.pop("hash")
        data_check = "\n".join(f"{k}={v}" for k, v in sorted(vals.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
        if calc != h: return None
        return json.loads(vals["user"])
    except Exception: return None

async def get_user(uid: int, username: str = None):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT * FROM users WHERE id=?", (uid,))
        row = await cur.fetchone()
        if not row:
            await db.execute("INSERT INTO users(id,username,created_at) VALUES(?,?,?)",
                             (uid, username, int(time.time())))
            await db.commit()
            cur = await db.execute("SELECT * FROM users WHERE id=?", (uid,))
            row = await cur.fetchone()
        return row

@app.on_event("startup")
async def startup(): await init_db()

@app.get("/")
async def root(): return {"ok": True, "msg": "altyz backend works"}

@app.post("/me")
async def me(request: Request):
    body = await request.json()
    user = check_init_data(body.get("initData",""))
    if not user: return {"error": "bad initData"}
    row = await get_user(user["id"], user.get("username"))
    return {"id": row[0], "username": row[1], "balance": row[2],
            "deposited": row[3], "withdrawn": row[4]}
