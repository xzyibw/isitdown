import discord
from discord.ext import commands, tasks
import aiohttp
import json
import os
from datetime import datetime

intents = discord.Intents.default()
intents.members = True
intents.guilds = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

down_sites = {}
SITES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sites.json")
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.py")


def load_token():
    import importlib.util
    spec = importlib.util.spec_from_file_location("config", CONFIG_FILE)
    config = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(config)
    return config.CONFIG["token"]


def load_sites():
    if os.path.exists(SITES_FILE):
        with open(SITES_FILE) as f:
            return json.load(f).get("sites", [])
    return []


def save_sites(sites):
    with open(SITES_FILE, "w") as f:
        json.dump({"sites": sites}, f, indent=2)


def has_permission(ctx):
    allowed = ["Owner", "Admin", "Administrator"]
    for role in ctx.author.roles:
        if role.name in allowed or role.permissions.administrator:
            return True
    return False


async def get_owner(guild):
    for member in guild.members:
        for role in member.roles:
            if role.name in ["Owner", "Admin", "Administrator"] or role.permissions.administrator:
                return member
    return None


async def create_alert_channel(guild, owner, url):
    safe_name = (
        url.replace("https://", "")
        .replace("http://", "")
        .replace("/", "-")
        .replace(".", "-")
        .replace(":", "-")
    )
    channel_name = f"alert-{safe_name}"[:100]

    existing = discord.utils.get(guild.text_channels, name=channel_name)
    if existing:
        return existing

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        owner: discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True
        ),
        guild.me: discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True
        )
    }

    category = discord.utils.get(guild.categories, name="Alerts")
    channel = await guild.create_text_channel(
        name=channel_name,
        overwrites=overwrites,
        category=category,
        topic=f"Uptime alerts for {url}"
    )
    return channel


async def check_site(url):
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as response:
                return response.status < 500
    except Exception:
        return False


@tasks.loop(seconds=60)
async def monitor_loop():
    sites = load_sites()
    for guild in bot.guilds:
        for url in sites:
            is_up = await check_site(url)
            was_down = down_sites.get(url, False)

            if not is_up and not was_down:
                down_sites[url] = True
                owner = await get_owner(guild)
                if owner:
                    channel = await create_alert_channel(guild, owner, url)
                    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
                    await channel.send(
                        f"{owner.mention}\n\n"
                        f"Hello {owner.display_name}, this website appears to be offline.\n\n"
                        f"Site: {url}\n"
                        f"Detected at: {timestamp}\n\n"
                        f"Please ignore this message if you are already aware of the outage.\n\n"
                        f"Please check for the following potential causes:\n"
                        f"- DDoS attack or unusual traffic spike\n"
                        f"- Server crash or out-of-memory condition\n"
                        f"- Expired SSL certificate\n"
                        f"- Database connection failure\n"
                        f"- DNS misconfiguration\n"
                        f"- Hosting provider outage\n\n"
                        f"A follow-up message will be sent here once the site recovers."
                    )

            elif is_up and was_down:
                down_sites[url] = False
                owner = await get_owner(guild)
                if owner:
                    safe_name = (
                        url.replace("https://", "")
                        .replace("http://", "")
                        .replace("/", "-")
                        .replace(".", "-")
                        .replace(":", "-")
                    )
                    channel_name = f"alert-{safe_name}"[:100]
                    channel = discord.utils.get(guild.text_channels, name=channel_name)
                    if channel:
                        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
                        await channel.send(
                            f"{owner.mention}\n\n"
                            f"Hello {owner.display_name}, good news. The site is back online.\n\n"
                            f"Site: {url}\n"
                            f"Recovered at: {timestamp}\n\n"
                            f"If the outage was caused by an attack or misconfiguration, "
                            f"now is a good time to review your server logs."
                        )


@bot.command(name="help")
async def help_command(ctx):
    await ctx.send(
        "Uptime Monitor Bot - Command List\n\n"
        "!addsite <url>       - Add a site to the watchlist\n"
        "!removesite <url>    - Remove a site from the watchlist\n"
        "!listsites           - Show all monitored sites\n"
        "!checksite <url>     - Manually check if a site is up right now\n"
        "!status              - Show how many sites are being monitored\n"
        "!help                - Show this message\n\n"
        "All commands require the Owner, Admin, or Administrator role."
    )


@bot.command(name="addsite")
async def add_site(ctx, url: str = None):
    if not has_permission(ctx):
        await ctx.send("You do not have permission to use this command.")
        return
    if not url:
        await ctx.send("Usage: !addsite https://example.com")
        return
    if not url.startswith("http"):
        await ctx.send("Please include the full URL including http:// or https://")
        return
    sites = load_sites()
    if url not in sites:
        sites.append(url)
        save_sites(sites)
        await ctx.send(f"Now monitoring: {url}")
    else:
        await ctx.send(f"Already monitoring: {url}")


@bot.command(name="removesite")
async def remove_site(ctx, url: str = None):
    if not has_permission(ctx):
        await ctx.send("You do not have permission to use this command.")
        return
    if not url:
        await ctx.send("Usage: !removesite https://example.com")
        return
    sites = load_sites()
    if url in sites:
        sites.remove(url)
        save_sites(sites)
        await ctx.send(f"Removed from monitoring: {url}")
    else:
        await ctx.send("That site is not in the watchlist.")


@bot.command(name="listsites")
async def list_sites(ctx):
    if not has_permission(ctx):
        await ctx.send("You do not have permission to use this command.")
        return
    sites = load_sites()
    if not sites:
        await ctx.send("No sites are being monitored. Use !addsite to add one.")
        return
    site_list = "\n".join(f"- {s}" for s in sites)
    await ctx.send(f"Currently monitoring:\n{site_list}")


@bot.command(name="checksite")
async def check_site_cmd(ctx, url: str = None):
    if not has_permission(ctx):
        await ctx.send("You do not have permission to use this command.")
        return
    if not url:
        await ctx.send("Usage: !checksite https://example.com")
        return
    await ctx.send(f"Checking {url}...")
    is_up = await check_site(url)
    status = "online" if is_up else "offline"
    await ctx.send(f"{url} is currently {status}.")


@bot.command(name="status")
async def status(ctx):
    if not has_permission(ctx):
        await ctx.send("You do not have permission to use this command.")
        return
    sites = load_sites()
    down = [s for s, v in down_sites.items() if v]
    await ctx.send(
        f"Monitoring {len(sites)} site(s).\n"
        f"Currently down: {len(down)} site(s).\n"
        + (("\n".join(f"- {s}" for s in down)) if down else "All sites are up.")
    )


@bot.event
async def on_ready():
    monitor_loop.start()
    print(f"Logged in as {bot.user}")
    print(f"Monitoring {len(load_sites())} site(s)")


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("Unknown command. Type !help to see all available commands.")


token = load_token()
bot.run(token)

