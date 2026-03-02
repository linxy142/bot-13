import discord
from discord.ext import commands
import asyncio
import os
from datetime import datetime

# ==============================================================================
# CONFIGURATION
# ==============================================================================
# Load token from .env file
from dotenv import load_dotenv
load_dotenv()
TOKEN = os.getenv("TOKEN")
WELCOME_CHANNEL_ID = 1477784477735452682
AUTO_ROLE_ID = 1477784345379868712

# Premium Embed Colors
COLOR_MAIN = 0x5865F2      # Blurple
COLOR_SUCCESS = 0x57F287   # Green
COLOR_GOLD = 0xF1C40F      # Gold for vanity/owner mentions

# ==============================================================================
# BOT CLASS
# ==============================================================================
class WelcomeBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        # Invite cache: {guild_id: {invite_code: uses}}
        self.invite_cache = {}
        # Vanity cache: {guild_id: uses}
        self.vanity_cache = {}

    async def setup_hook(self):
        print(f"--- Welcome Bot Starting ---")

    async def on_ready(self):
        print(f"Logged in as {self.user} ({self.user.id})")
        
        # Initialize invite cache
        for guild in self.guilds:
            try:
                # Cache regular invites
                invs = await guild.invites()
                self.invite_cache[guild.id] = {i.code: i.uses for i in invs}
                
                # Cache vanity URL uses if exists
                if guild.features and "VANITY_URL" in guild.features:
                    try:
                        vanity = await guild.vanity_invite()
                        self.vanity_cache[guild.id] = vanity.uses
                    except:
                        pass
                print(f"OK: Cached invites for guild: {guild.name}")
            except Exception as e:
                print(f"Warning: Could not cache invites for {guild.name}: {e}")
        
        print(f"--- Bot is Ready ---")

    async def on_member_join(self, member):
        """Simple Welcome Event"""
        channel = self.get_channel(WELCOME_CHANNEL_ID)
        if not channel:
            return

        guild = member.guild
        inviter = None
        used_vanity = False

        try:
            new_invites = await guild.invites()
            old_invites = self.invite_cache.get(guild.id, {})
            for invite in new_invites:
                if invite.code in old_invites:
                    if invite.uses > old_invites[invite.code]:
                        inviter = invite.inviter
                        break
                elif invite.uses > 0:
                    inviter = invite.inviter
                    break
            self.invite_cache[guild.id] = {i.code: i.uses for i in new_invites}

            if not inviter and "VANITY_URL" in guild.features:
                try:
                    vanity = await guild.vanity_invite()
                    old_vanity_uses = self.vanity_cache.get(guild.id, 0)
                    if vanity.uses > old_vanity_uses:
                        used_vanity = True
                        self.vanity_cache[guild.id] = vanity.uses
                except:
                    pass
        except Exception as e:
            print(f"Tracking Error: {e}")

        # --- Simple Text Message as requested ---
        welcome_msg = f"**Welcome To kali store** {member.mention}\n"
        
        if inviter:
            welcome_msg += f"**Invited By** {inviter.mention}"
        elif used_vanity:
            owner = guild.owner
            welcome_msg += f"**Invited By** {owner.mention if owner else 'Server Owner'}"
        else:
            welcome_msg += f"**Invited By** Unknown"

        try:
            await channel.send(content=welcome_msg)
        except Exception as e:
            print(f"Send Error: {e}")

        # --- Give Auto Role ---
        try:
            role = guild.get_role(AUTO_ROLE_ID)
            if role:
                await member.add_roles(role)
                print(f"OK: Gave auto-role to {member.name}")
            else:
                print(f"Warning: Auto-role {AUTO_ROLE_ID} not found.")
        except discord.Forbidden:
            print(f"Forbidden: Missing permissions to manage roles.")
        except Exception as e:
            print(f"Role Error: {e}")

    # Keep cache updated when invites are created or deleted
    async def on_invite_create(self, invite):
        if invite.guild.id in self.invite_cache:
            self.invite_cache[invite.guild.id][invite.code] = invite.uses

    async def on_invite_delete(self, invite):
        if invite.guild.id in self.invite_cache:
            self.invite_cache[invite.guild.id].pop(invite.code, None)

# ==============================================================================
# ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    bot = WelcomeBot()
    bot.run(TOKEN)
