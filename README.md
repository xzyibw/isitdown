# Uptime Monitor Discord Bot

A Discord bot that monitors websites and alerts the server owner in a private channel when a site goes down.

---

## How It Works

- Every 60 seconds the bot pings each monitored website
- If a site goes down it creates a private channel only the Owner can see
- It pings the Owner by name and lists possible causes to investigate
- When the site recovers it sends a follow-up message in the same channel

---

## Setup

### 1. Install dependencies

    pip install -r requirements.txt

### 2. Create a Discord bot

1. Go to https://discord.com/developers/applications
2. Click New Application and name it
3. Go to the Bot tab and click Add Bot
4. Under Privileged Gateway Intents enable:
   - Server Members Intent
   - Message Content Intent
5. Copy the token

### 3. Configure the bot

Open config.py and replace YOUR_BOT_TOKEN_HERE with your token.

Add any sites you want to monitor to the "sites" list.

### 4. Invite the bot to your server

In the Developer Portal go to OAuth2 > URL Generator.
Select these scopes:
- bot

Select these permissions:
- Manage Channels
- Send Messages
- View Channels
- Mention Everyone

Copy the generated URL and open it in your browser to invite the bot.

### 5. Create the Owner role

In your Discord server create a role called exactly:

    Owner

Assign it to yourself. The bot looks for this role to know who to ping.

### 6. Run the bot

    python bot.py

---

## Commands

All commands require the Owner role.

| Command | Description |
|---|---|
| !addsite https://example.com | Add a site to the watchlist |
| !removesite https://example.com | Remove a site from the watchlist |
| !listsites | Show all monitored sites |
| !checksite https://example.com | Manually check a site right now |

---

## Site Persistence

When you add or remove sites with commands they are saved to sites.json so the list survives restarts.

---

## Running 24/7

To keep the bot running continuously use one of the following:

**On a VPS with systemd:**

Create /etc/systemd/system/uptime-bot.service:

    [Unit]
    Description=Uptime Monitor Discord Bot
    After=network.target

    [Service]
    ExecStart=/usr/bin/python3 /path/to/bot.py
    WorkingDirectory=/path/to/uptime-bot
    Restart=always
    User=youruser

    [Install]
    WantedBy=multi-user.target

Then run:

    sudo systemctl enable uptime-bot
    sudo systemctl start uptime-bot

**With screen (quick option):**

    screen -S uptime-bot
    python bot.py
    Ctrl+A then D to detach

---

## Folder Structure

    uptime-bot/
    |-- bot.py           Main bot logic
    |-- config.py        Token and default site list
    |-- requirements.txt Python dependencies
    |-- sites.json       Auto-generated, saves your site list
    |-- README.md        This file
