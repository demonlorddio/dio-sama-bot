import os
import time
import logging
import asyncio
import collections
import json
import jwt
import aiohttp
from aiohttp import web
import aiohttp_cors
import psutil
import discord

START_TIME = time.time()
log_handler = None

class WebSocketLogHandler(logging.Handler):
    def __init__(self, capacity=300):
        super().__init__()
        self.buffer = collections.deque(maxlen=capacity)
        self.websockets = set()
        self.loop = None

    def emit(self, record):
        try:
            msg = self.format(record)
            entry = {
                "timestamp": record.created,
                "level": record.levelname,
                "message": msg,
                "logger": record.name
            }
            self.buffer.append(entry)
            if self.loop and self.websockets and self.loop.is_running():
                asyncio.run_coroutine_threadsafe(self.broadcast(entry), self.loop)
        except Exception:
            self.handleError(record)

    async def broadcast(self, entry):
        data = json.dumps(entry)
        to_remove = set()
        for ws in list(self.websockets):
            try:
                await ws.send_str(data)
            except Exception:
                to_remove.add(ws)
        self.websockets -= to_remove

def get_allowed_admins():
    raw = os.getenv("ALLOWED_ADMIN_IDS", "")
    return [x.strip() for x in raw.split(",") if x.strip()]

def get_cors_frontend_url():
    cors = os.getenv("CORS_ORIGIN", "http://localhost:3000")
    origins = [x.strip() for x in cors.split(",") if x.strip()]
    return origins[0] if origins else "http://localhost:3000"

def create_jwt(user_data):
    secret = os.getenv("JWT_SECRET", "super_secret_jwt_key_change_in_production")
    payload = {
        "id": str(user_data["id"]),
        "username": user_data.get("username", ""),
        "avatar": user_data.get("avatar", ""),
        "exp": int(time.time()) + (86400 * 7)
    }
    return jwt.encode(payload, secret, algorithm="HS256")

def verify_jwt(request):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise web.HTTPUnauthorized(reason="Missing or invalid Authorization header")
    token = auth_header.split(" ")[1]
    secret = os.getenv("JWT_SECRET", "super_secret_jwt_key_change_in_production")
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return payload
    except Exception:
        raise web.HTTPUnauthorized(reason="Invalid or expired token")

async def handle_health(request):
    return web.json_response({"status": "healthy", "service": "Dio-Sama Bot API", "timestamp": time.time()})

async def handle_auth_login(request):
    client_id = os.getenv("DISCORD_CLIENT_ID", "")
    redirect_uri = os.getenv("DISCORD_REDIRECT_URI", "")
    
    if not client_id or not redirect_uri:
        return web.json_response({
            "error": "Bot OAuth configuration missing. Please set DISCORD_CLIENT_ID and DISCORD_REDIRECT_URI in environment variables."
        }, status=500)

    scope = "identify"
    discord_auth_url = f"https://discord.com/api/oauth2/authorize?client_id={client_id}&redirect_uri={redirect_uri}&response_type=code&scope={scope}"
    
    # Redirect browser directly to Discord OAuth page
    raise web.HTTPFound(discord_auth_url)

async def handle_auth_callback(request):
    frontend_url = get_cors_frontend_url()

    # Extract code from query params (browser redirect) or JSON body
    code = request.query.get("code")
    if not code and request.can_read_body:
        try:
            data = await request.json()
            code = data.get("code")
        except Exception:
            pass

    if not code:
        raise web.HTTPFound(f"{frontend_url}/login?error=missing_code")
    
    client_id = os.getenv("DISCORD_CLIENT_ID", "")
    client_secret = os.getenv("DISCORD_CLIENT_SECRET", "")
    redirect_uri = os.getenv("DISCORD_REDIRECT_URI", "")

    token_url = "https://discord.com/api/oauth2/token"
    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    async with aiohttp.ClientSession() as session:
        async with session.post(token_url, data=payload, headers=headers) as resp:
            if resp.status != 200:
                logging.error(f"Failed to exchange Discord code: {await resp.text()}")
                raise web.HTTPFound(f"{frontend_url}/login?error=auth_failed")
            tokens = await resp.json()

        access_token = tokens.get("access_token")
        async with session.get("https://discord.com/api/users/@me", headers={"Authorization": f"Bearer {access_token}"}) as user_resp:
            if user_resp.status != 200:
                raise web.HTTPFound(f"{frontend_url}/login?error=auth_failed")
            user_data = await user_resp.json()

    user_id = str(user_data.get("id"))
    allowed_admins = get_allowed_admins()
    if allowed_admins and user_id not in allowed_admins:
        logging.warning(f"Unauthorized login attempt by Discord ID: {user_id}")
        raise web.HTTPFound(f"{frontend_url}/login?error=unauthorized")

    jwt_token = create_jwt(user_data)
    
    # If request came via browser redirect, redirect back to Vercel dashboard with token
    raise web.HTTPFound(f"{frontend_url}/login?token={jwt_token}")

async def handle_auth_me(request):
    user = verify_jwt(request)
    return web.json_response({"user": user})

async def handle_status(request):
    verify_jwt(request)
    bot = request.app["bot"]

    uptime = time.time() - START_TIME
    ping_ms = round(bot.latency * 1000, 2) if bot.latency else 0
    process = psutil.Process(os.getpid())
    ram_mb = round(process.memory_info().rss / (1024 * 1024), 2)
    cpu_percent = psutil.cpu_percent(interval=None)

    guild_count = len(bot.guilds)
    total_members = sum(g.member_count or 0 for g in bot.guilds)
    voice_connections = len(bot.voice_clients)
    cogs_loaded = list(bot.cogs.keys())

    return web.json_response({
        "bot": {
            "name": str(bot.user) if bot.user else "Dio-Sama",
            "id": str(bot.user.id) if bot.user else "",
            "status": "online",
            "latency_ms": ping_ms,
            "uptime_seconds": round(uptime, 2),
            "cogs": cogs_loaded,
            "guild_count": guild_count,
            "member_count": total_members
        },
        "system": {
            "memory_mb": ram_mb,
            "cpu_percent": cpu_percent
        }
    })

async def handle_guilds(request):
    verify_jwt(request)
    bot = request.app["bot"]
    guilds_data = []

    for guild in bot.guilds:
        channels = [
            {"id": str(c.id), "name": c.name, "type": str(c.type)}
            for c in guild.text_channels
        ]
        roles = [
            {"id": str(r.id), "name": r.name, "color": str(r.color)}
            for r in guild.roles
        ]
        guilds_data.append({
            "id": str(guild.id),
            "name": guild.name,
            "icon": str(guild.icon.url) if guild.icon else None,
            "member_count": guild.member_count,
            "channels": channels,
            "roles": roles
        })

    return web.json_response({"guilds": guilds_data})

async def handle_get_messages(request):
    verify_jwt(request)
    bot = request.app["bot"]
    channel_id = request.query.get("channel_id")
    limit = int(request.query.get("limit", 50))

    if not channel_id:
        return web.json_response({"error": "channel_id required"}, status=400)

    try:
        channel = bot.get_channel(int(channel_id))
        if not channel:
            channel = await bot.fetch_channel(int(channel_id))
    except Exception as e:
        return web.json_response({"error": f"Channel not found: {str(e)}"}, status=404)

    try:
        messages = []
        async for msg in channel.history(limit=limit):
            messages.append({
                "id": str(msg.id),
                "content": msg.content,
                "author": {
                    "id": str(msg.author.id),
                    "name": msg.author.name,
                    "display_name": msg.author.display_name,
                    "avatar": str(msg.author.display_avatar.url) if msg.author.display_avatar else None,
                    "bot": msg.author.bot
                },
                "timestamp": msg.created_at.isoformat(),
                "embeds": [
                    {
                        "title": e.title,
                        "description": e.description,
                        "color": e.color.value if e.color else None
                    } for e in msg.embeds
                ] if msg.embeds else []
            })
        return web.json_response({"messages": messages})
    except Exception as e:
        return web.json_response({"error": f"Failed to fetch messages: {str(e)}"}, status=500)

async def handle_send_message(request):
    verify_jwt(request)
    bot = request.app["bot"]
    data = await request.json()

    channel_id = data.get("channel_id")
    content = data.get("content") or data.get("message")
    embed_data = data.get("embed")

    if not channel_id:
        return web.json_response({"error": "channel_id is required"}, status=400)

    try:
        channel = bot.get_channel(int(channel_id))
        if not channel:
            channel = await bot.fetch_channel(int(channel_id))
    except Exception as e:
        return web.json_response({"error": f"Channel not found: {str(e)}"}, status=404)

    embed = None
    if embed_data:
        color_val = embed_data.get("color", "0x3b82f6")
        if isinstance(color_val, str):
            color_val = int(color_val, 16) if color_val.startswith("0x") else int(color_val)
        embed = discord.Embed(
            title=embed_data.get("title"),
            description=embed_data.get("description"),
            color=color_val
        )

    try:
        sent_msg = await channel.send(content=content, embed=embed)
        return web.json_response({"status": "success", "channel_id": str(channel_id), "message_id": str(sent_msg.id)})
    except Exception as e:
        return web.json_response({"error": f"Failed to send message: {str(e)}"}, status=500)

async def handle_warnings(request):
    verify_jwt(request)
    import cmds
    warnings_store = getattr(cmds, "warnings", {})
    
    warnings_list = []
    for guild_id, users in warnings_store.items():
        for user_id, warn_list in users.items():
            for w in warn_list:
                warnings_list.append({
                    "user_id": str(user_id),
                    "guild_id": str(guild_id),
                    "reason": str(w) if not isinstance(w, dict) else w.get("reason", "Warning"),
                })

    return web.json_response({"warnings": warnings_list})

async def handle_warnings_clear(request):
    verify_jwt(request)
    data = await request.json()
    guild_id = data.get("guild_id")
    user_id = data.get("user_id")

    if not user_id:
        return web.json_response({"error": "user_id required"}, status=400)

    import cmds
    warnings_store = getattr(cmds, "warnings", {})

    u_id = int(user_id)
    cleared = False

    for g_id in list(warnings_store.keys()):
        if u_id in warnings_store[g_id]:
            warnings_store[g_id][u_id] = []
            cleared = True

    return web.json_response({"status": "success", "message": f"Cleared warnings for {user_id}"})

async def handle_moderation_action(request):
    verify_jwt(request)
    bot = request.app["bot"]
    data = await request.json()

    guild_id = data.get("guild_id")
    user_id = data.get("target_id") or data.get("user_id")
    action = data.get("action")
    reason = data.get("reason", "Action requested via Admin Dashboard")

    if not guild_id or not user_id or not action:
        return web.json_response({"error": "guild_id, user_id/target_id, and action are required"}, status=400)

    guild = bot.get_guild(int(guild_id))
    if not guild:
        return web.json_response({"error": "Guild not found"}, status=404)

    try:
        member = await guild.fetch_member(int(user_id))
    except Exception:
        member = None

    try:
        if action == "kick":
            if not member:
                return web.json_response({"error": "Member not in guild"}, status=404)
            await member.kick(reason=reason)
            return web.json_response({"status": "success", "message": f"Kicked {member.name}"})

        elif action == "ban":
            user = member or await bot.fetch_user(int(user_id))
            await guild.ban(user, reason=reason)
            return web.json_response({"status": "success", "message": f"Banned {user.name}"})

        elif action in ["chamari", "unchamari"]:
            role = discord.utils.get(guild.roles, name="chamari")
            if not role:
                return web.json_response({"error": "'chamari' role does not exist on server"}, status=400)
            if not member:
                return web.json_response({"error": "Member not in guild"}, status=404)

            if action == "chamari":
                await member.add_roles(role, reason=reason)
                return web.json_response({"status": "success", "message": f"Jailed (chamari) {member.name}"})
            else:
                await member.remove_roles(role, reason=reason)
                return web.json_response({"status": "success", "message": f"Unjailed {member.name}"})

        else:
            return web.json_response({"error": f"Unknown action: {action}"}, status=400)

    except Exception as e:
        return web.json_response({"error": f"Moderation failed: {str(e)}"}, status=500)

async def handle_system_restart(request):
    verify_jwt(request)
    logging.info("Restart triggered via Admin Dashboard API")
    
    async def _do_restart():
        await asyncio.sleep(1)
        os._exit(0)

    asyncio.create_task(_do_restart())
    return web.json_response({"status": "success", "message": "Bot process restarting..."})

async def handle_ws_logs(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)

    global log_handler
    if log_handler:
        log_handler.websockets.add(ws)
        for entry in list(log_handler.buffer):
            try:
                await ws.send_str(json.dumps(entry))
            except Exception:
                break

    try:
        async for msg in ws:
            pass
    finally:
        if log_handler:
            log_handler.websockets.discard(ws)

    return ws

def setup_api_server(bot):
    global log_handler
    log_handler = WebSocketLogHandler()
    log_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    logging.getLogger().addHandler(log_handler)

    app = web.Application()
    app["bot"] = bot

    cors = aiohttp_cors.setup(app, defaults={
        "*": aiohttp_cors.ResourceOptions(
            allow_credentials=True,
            expose_headers="*",
            allow_headers="*",
            allow_methods="*"
        )
    })

    routes = [
        ("GET", "/", handle_health),
        ("GET", "/api/auth/login", handle_auth_login),
        ("GET", "/api/auth/callback", handle_auth_callback),
        ("POST", "/api/auth/callback", handle_auth_callback),
        ("GET", "/api/auth/me", handle_auth_me),
        ("GET", "/api/status", handle_status),
        ("GET", "/api/guilds", handle_guilds),
        ("GET", "/api/messages", handle_get_messages),
        ("POST", "/api/messages/send", handle_send_message),
        ("GET", "/api/warnings", handle_warnings),
        ("POST", "/api/warnings/clear", handle_warnings_clear),
        ("POST", "/api/moderation/action", handle_moderation_action),
        ("POST", "/api/system/restart", handle_system_restart),
        ("GET", "/ws/logs", handle_ws_logs),
    ]

    for method, path, handler in routes:
        resource = app.router.add_resource(path)
        route = resource.add_route(method, handler)
        cors.add(route)

    return app

async def start_api_server(bot):
    app = setup_api_server(bot)
    port = int(os.getenv("PORT", 8080))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logging.info(f"Dio-Sama REST & WebSocket API Server running on port {port}")