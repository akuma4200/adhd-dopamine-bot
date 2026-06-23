import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiosqlite
import datetime
import pytz

import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

CHANNEL_ID = 1517600340013220065

UK = pytz.timezone("Europe/London")

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="/", intents=intents)

xp_cooldowns = {}

# ---------------- CONFIG ---------------- #

HABITS = {
    "water": ("💧 Drink Water", 15),
    "shower": ("🚿 Showered", 15),
    "outside": ("🏃 Went Outside", 20),
    "laundry": ("🧺 Did Laundry", 25),
    "clean_room": ("🧹 Cleaned Room", 25),
    "check_in": ("✔️ Checked In", 10),
    "eat_food": ("🍲 Ate Food", 25),
    "brush_teeth": ("🦷 Brushed Teeth", 15)
}


SHOP = {
    "Professional Procrastinator": (1000, "⏱️ Professional Procrastinator"),
    "custom_role": (1500, "🎨 Custom Role"),
    "vc_rename": (800, "🎙️ VC Rename")
}

# ---------------- DATABASE ---------------- #

async def db_init():
    async with aiosqlite.connect("dopamine.db") as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            dp INTEGER DEFAULT 0
        )
        """)

        await db.execute("""
        CREATE TABLE IF NOT EXISTS streaks (
            user_id INTEGER PRIMARY KEY,
            streak INTEGER DEFAULT 0,
            last_active TEXT
        )
        """)

        await db.execute("""
        CREATE TABLE IF NOT EXISTS daily (
            user_id INTEGER,
            task TEXT,
            date TEXT,
            PRIMARY KEY(user_id, task, date)
        )
        """)
        await db.commit()


def today():
    return datetime.datetime.now(UK).strftime("%Y-%m-%d")

# ---------------- DP SYSTEM ---------------- #

async def add_dp(uid, amount):
    async with aiosqlite.connect("dopamine.db") as db:
        await db.execute("""
        INSERT INTO users (user_id, dp)
        VALUES (?, ?)
        ON CONFLICT(user_id)
        DO UPDATE SET dp = dp + ?
        """, (uid, amount, amount))
        await db.commit()


async def get_dp(uid):
    async with aiosqlite.connect("dopamine.db") as db:
        async with db.execute("SELECT dp FROM users WHERE user_id=?", (uid,)) as cur:
            row = await cur.fetchone()
            return row[0] if row else 0

# ---------------- STREAK SYSTEM ---------------- #

async def update_activity(uid):
    async with aiosqlite.connect("dopamine.db") as db:
        await db.execute("""
        INSERT INTO streaks (user_id, streak, last_active)
        VALUES (?, 0, ?)
        ON CONFLICT(user_id)
        DO UPDATE SET last_active=excluded.last_active
        """, (uid, today()))
        await db.commit()


# ---------------- TASK HANDLER ---------------- #

async def complete_task(uid, task):
    async with aiosqlite.connect("dopamine.db") as db:

        try:
            await db.execute(
                "INSERT INTO daily VALUES (?, ?, ?)",
                (uid, task, today())
            )
        except:
            return False

        await db.commit()
        return True


# ---------------- BUTTON UI ---------------- #

class HabitView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def handle(self, interaction, key):
        ok = await complete_task(interaction.user.id, key)

        if not ok:
            return await interaction.response.send_message(
                "❌ Already done today!",
                ephemeral=True
            )

        await update_activity(interaction.user.id)

        dp = HABITS[key][1]
        await add_dp(interaction.user.id, dp)

        await interaction.response.send_message(
            f"✅ +{dp} DP — {HABITS[key][0]}",
            ephemeral=True
        )

    @discord.ui.button(label="💧 Water", style=discord.ButtonStyle.primary)
    async def water(self, i, b): await self.handle(i, "water")

    @discord.ui.button(label="🚿 Shower", style=discord.ButtonStyle.primary)
    async def shower(self, i, b): await self.handle(i, "shower")

    @discord.ui.button(label="🏃 Outside", style=discord.ButtonStyle.primary)
    async def outside(self, i, b): await self.handle(i, "outside")

    @discord.ui.button(label="🧺 Laundry", style=discord.ButtonStyle.primary)
    async def laundry(self, i, b): await self.handle(i, "laundry")

    @discord.ui.button(label="🧹 Clean Room", style=discord.ButtonStyle.primary)
    async def clean_room(self, i, b): await self.handle(i, "clean_room")

    @discord.ui.button(label="✔️ Check In", style=discord.ButtonStyle.secondary)
    async def check_in(self, i, b): await self.handle(i, "check_in")

    @discord.ui.button(label="🍲 Ate Food", style=discord.ButtonStyle.primary)
    async def eat_food(self, i, b): await self.handle(i, "eat_food")

    @discord.ui.button(label="🦷 Brushed Teeth", style=discord.ButtonStyle.primary)
    async def brush_teeth(self, i, b): await self.handle(i, "brush_teeth")


# ---------------- DAILY POST ---------------- #

async def post_daily():
    ch = bot.get_channel(CHANNEL_ID)

    if ch:
        embed = discord.Embed(
            title="⚡ Daily Dopamine Checklist",
            description="Complete real-life tasks and earn Dopamine Points (DP). Each task can only be claimed once per day and resets at midnight.",
            color=0x8A2BE2
        )

    embed.add_field(
        name="💧 Drink Water",
        value="+15 DP\nStay hydrated. Your brain will thank you.",
        inline=False
    )

    embed.add_field(
        name="🚿 Showered",
        value="+15 DP\nA quick win that helps you feel refreshed and ready.",
        inline=False
    )

    embed.add_field(
        name="🏃 Went Outside",
        value="+20 DP\nFresh air, sunlight, and a break from the doom-scroll.",
        inline=False
    )

    embed.add_field(
        name="🧺 Did Laundry",
        value="+25 DP\nFuture you appreciates this.",
        inline=False
    )

    embed.add_field(
        name="🧹 Cleaned Room",
        value="+25 DP\nA cleaner space means less visual clutter and stress.",
        inline=False
    )

    embed.add_field(
        name="✔️ Checked In",
        value="+10 DP\nShowed up today. That counts.",
        inline=False
    )

    embed.add_field(
        name="🍲 Ate Food",
        value="+25 DP\nFuel for the brain and body.",
        inline=False
    )

    embed.add_field(
         name="🦷 Brushed Teeth",
         value="+15 DP\nSmall task, big win.",
         inline=False
)

    embed.set_footer(
        text="ADHD HQ • Resets at Midnight UK Time"
    )

    await ch.send(embed=embed, view=HabitView())


# ---------------- STREAK LOOP ---------------- #

@tasks.loop(minutes=1)
async def streak_loop():
    now = datetime.datetime.now(UK)

    if now.hour == 0 and now.minute == 0:

        async with aiosqlite.connect("dopamine.db") as db:

            async with db.execute("SELECT user_id, streak, last_active FROM streaks") as cur:
                rows = await cur.fetchall()

            for uid, streak, last in rows:

                if last == today():
                    new = streak + 1
                else:
                    new = 0

                await db.execute("""
                UPDATE streaks
                SET streak=?, last_active=?
                WHERE user_id=?
                """, (new, today(), uid))

        await db.commit()

        ch = bot.get_channel(CHANNEL_ID)
        if ch:
            await ch.send("🔥 Streaks updated — new day started!")


# ---------------- SLASH COMMANDS ---------------- #

@bot.tree.command(name="balance")
async def balance(interaction: discord.Interaction):
    dp = await get_dp(interaction.user.id)
    await interaction.response.send_message(f"🧠 You have **{dp} DP**")


@bot.tree.command(name="leaderboard")
async def leaderboard(interaction: discord.Interaction):

    async with aiosqlite.connect("dopamine.db") as db:
        async with db.execute("SELECT user_id, dp FROM users ORDER BY dp DESC LIMIT 10") as cur:
            rows = await cur.fetchall()

    embed = discord.Embed(
        title="🏆 Dopamine Leaderboard",
        color=0x00ffcc
    )

    for i, (uid, dp) in enumerate(rows, 1):
        user = await bot.fetch_user(uid)
        embed.add_field(
            name=f"{i}. {user.name}",
            value=f"{dp} DP",
            inline=False
        )

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="shop")
async def shop(interaction: discord.Interaction):

    embed = discord.Embed(
        title="🛒 Dopamine Marketplace",
        color=0xffcc00
    )

    for k, (cost, name) in SHOP.items():
        embed.add_field(
            name=name,
            value=f"{cost} DP (`/buy {k}`)",
            inline=False
        )

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="buy")
@app_commands.describe(item="Item ID")
async def buy(interaction: discord.Interaction, item: str):

    if item not in SHOP:
        return await interaction.response.send_message("❌ Invalid item")

    cost, role_name = SHOP[item]
    dp = await get_dp(interaction.user.id)

    if dp < cost:
        return await interaction.response.send_message("❌ Not enough DP")

    async with aiosqlite.connect("dopamine.db") as db:
        await db.execute("UPDATE users SET dp=dp-? WHERE user_id=?", (cost, interaction.user.id))
        await db.commit()

    role = discord.utils.get(interaction.guild.roles, name=role_name)

    if role:
        await interaction.user.add_roles(role)

    await interaction.response.send_message(f"✅ Bought {role_name}")

@bot.event
async def on_message(message):

    if message.author.bot:
        return

    uid = message.author.id

    now = datetime.datetime.now().timestamp()

    if uid in xp_cooldowns:

        if now - xp_cooldowns[uid] < 60:
            return

    xp_cooldowns[uid] = now

    await add_dp(uid, 5)

    await bot.process_commands(message)

# ---------------- STARTUP ---------------- #

@bot.event
async def on_ready():
    await db_init()
    streak_loop.start()

    await bot.tree.sync()

    HabitView()  # registers persistent view

    await post_daily()

    print(f"Logged in as {bot.user}")

TOKEN = os.getenv("DISCORD_TOKEN")
bot.run(TOKEN)
