CONFIG = {
    # Your Discord bot token from https://discord.com/developers/applications
    "token": "",

    # List of sites to monitor — can also be managed at runtime with !addsite
    "sites": [
        "https://example.com",
    ],

    # How often to check sites in seconds (also set in the @tasks.loop above)
    "check_interval": 60,
}
