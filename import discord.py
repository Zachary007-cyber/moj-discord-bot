import discord
from discord.ext import commands, tasks # <--- Dodano tasks
from discord import app_commands
from discord.ui import View, Select

# --- 1. KONFIGURACJA ---

# 🛑 TU WKLEJ NOWY TOKEN (STARY ZOSTAŁ UJAWNIONY I JEST NIEBEZPIECZNY)
TOKEN = 'TMTQ2NzA5ODQ4NzU5MzEwNzYwMQ.Grsl8s.VuQpD9OQoIPW9F0xM0K4mlct0TaGs2a52ECYVU' 

ID_KANAL_POWITALNY = 1466883187522142238
ID_KANAL_CENNIK = 1466883197005730056
ID_ROLA_PING = 1467597315945795861

# --- KONFIGURACJA LICZNIKÓW ---
# ID kanałów tekstowych, z których liczymy wiadomości (to te, które podałeś)
ID_ZRODLO_LEGIT = 1466883216593129666  
ID_ZRODLO_OPINIE = 1466883218061136187

# ⚠️ TU WPISZ ID KANAŁÓW, KTÓRE MAJĄ ZMIENIAĆ NAZWĘ (Te z kłódką ze zdjęcia)
# Kliknij Prawym na kanał "legit check -> 50" i wybierz Kopiuj ID
ID_LICZNIK_LEGIT_WYSWIETLANIE = 000000000000000000 
# Kliknij Prawym na kanał "opinie klientów -> 40" i wybierz Kopiuj ID
ID_LICZNIK_OPINIE_WYSWIETLANIE = 000000000000000000 

# Linki do grafik
URL_BANNER_GLOWNY = "https://media.discordapp.net/attachments/1394490275363164190/1466905374471884985/86TM2gd.png"
URL_BANNER_METODY = "https://cdn.discordapp.com/attachments/1466883197005730056/1467167557176922217/P729ZKQ.png"
URL_BANNER_LEGIT = "https://cdn.discordapp.com/attachments/1466883193453019356/1467605515507990694/cmmdoct.png?ex=6980fda5&is=697fac25&hm=edbf66eda16496cdbf9bbcc28afc462c324623eb6c9705c8c0aa0dc9b67637b7&animated=true"
URL_BANNER_RESTOCK = "https://cdn.discordapp.com/attachments/1466883193453019356/1467600344405250242/VOx4Pd0.png?ex=6980f8d4&is=697fa754&hm=a1f4af6ff1f5d509e3cb90cfd501796a334cf272d0a8ca807b0673c5f3cb179a&animated=true"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='$', intents=intents)

# --- 2. KLASY I WIDOKI ---

class CennikDropdown(Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Produkty Discord", description="Nitro, Boosty, Dekoracje", emoji="🔮"),
            discord.SelectOption(label="Konta", description="Streaming, VPN, Bukmacherka", emoji="📱"),
            discord.SelectOption(label="Gry i Doładowania", description="Klucze, waluty w grach", emoji="🎮"),
            discord.SelectOption(label="Social Boost", description="YT, TikTok, IG", emoji="📈"),
            discord.SelectOption(label="Metody i Dostawcy", description="Sprawdź metody", emoji="🛡️"),
        ]
        super().__init__(
            placeholder="Kliknij, aby zobaczyć naszą ofertę!",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="kyoto:cennik_dropdown"
        )

    async def callback(self, interaction: discord.Interaction):
        if self.values[0] == "Produkty Discord":
            desc = "▫️ **N1TRO GIFT**\n▫️ **N1TRO TRIAL**\n▫️ **S3RVER B00ST**\n▫️ **DEKORACJE**"
        elif self.values[0] == "Konta":
            desc = "▫️ **STREAMING** (Netflix, Disney+)\n▫️ **VPN**\n▫️ **BUKMACHERKA**"
        elif self.values[0] == "Gry i Doładowania":
            desc = "▫️ **GRY**\n▫️ **DOŁADOWANIA DO GIER**"
        else:
            desc = "Wybierz kategorię, aby zobaczyć szczegóły."

        embed = discord.Embed(title=f"⛩️ KYOTO | {self.values[0]}", description=desc, color=0x5865F2)
        embed.set_image(url=URL_BANNER_GLOWNY)
        await interaction.response.send_message(embed=embed, ephemeral=True)

class RoleDropdown(Select):
    def __init__(self):
        options = [
            discord.SelectOption(
                label="Ping Restock", 
                description="Kliknij, aby otrzymywać powiadomienia o dostawach!", 
                emoji="📦", 
                value=str(ID_ROLA_PING)
            )
        ]
        super().__init__(
            placeholder="Wybierz rolę, aby dostać dostęp!",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="kyoto:role_dropdown"
        )

    async def callback(self, interaction: discord.Interaction):
        role_id = int(self.values[0])
        role = interaction.guild.get_role(role_id)
        if not role:
            await interaction.response.send_message("❌ Nie znaleziono roli.", ephemeral=True)
            return

        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"❌ Zabrano rolę **{role.name}**.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"✅ Nadano rolę **{role.name}**!", ephemeral=True)

class CennikView(View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(CennikDropdown())

class RoleView(View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(RoleDropdown())

class MetodyView(View):
    def __init__(self):
        super().__init__(timeout=None)

# --- 3. EVENTY I PĘTLE ---

# Funkcja pętli - wykonuje się co 11 minut (Discord ma limit zmian nazw kanałów)
@tasks.loop(minutes=11)
async def aktualizuj_liczniki():
    # 1. Legit Check
    try:
        kanal_zrodlo = bot.get_channel(ID_ZRODLO_LEGIT)
        kanal_wyswietlacz = bot.get_channel(ID_LICZNIK_LEGIT_WYSWIETLANIE)
        
        if kanal_zrodlo and kanal_wyswietlacz:
            # Liczenie wiadomości (może chwilę potrwać przy tysiącach)
            messages = [msg async for msg in kanal_zrodlo.history(limit=None)]
            count = len(messages)
            
            # Nowa nazwa - dostosuj emoji i tekst do woli
            nowa_nazwa = f"✅・legit-check➡{count}"
            
            if kanal_wyswietlacz.name != nowa_nazwa:
                await kanal_wyswietlacz.edit(name=nowa_nazwa)
                print(f"🔄 Zaktualizowano licznik Legit: {count}")
    except Exception as e:
        print(f"❌ Błąd przy aktualizacji Legit Check: {e}")

    # 2. Opinie
    try:
        kanal_zrodlo = bot.get_channel(ID_ZRODLO_OPINIE)
        kanal_wyswietlacz = bot.get_channel(ID_LICZNIK_OPINIE_WYSWIETLANIE)
        
        if kanal_zrodlo and kanal_wyswietlacz:
            messages = [msg async for msg in kanal_zrodlo.history(limit=None)]
            count = len(messages)
            
            nowa_nazwa = f"⭐・opinie-klientów➡{count}"
            
            if kanal_wyswietlacz.name != nowa_nazwa:
                await kanal_wyswietlacz.edit(name=nowa_nazwa)
                print(f"🔄 Zaktualizowano licznik Opinii: {count}")
    except Exception as e:
        print(f"❌ Błąd przy aktualizacji Opinii: {e}")

@bot.event
async def on_ready():
    bot.add_view(CennikView())
    bot.add_view(MetodyView())
    bot.add_view(RoleView())
    
    # Uruchomienie licznika
    if not aktualizuj_liczniki.is_running():
        aktualizuj_liczniki.start()
    
    try:
        await bot.tree.sync()
        print(f"✅ Komendy Slash zsynchronizowane.")
    except Exception as e:
        print(f"❌ Błąd synchronizacji: {e}")
        
    print(f'✅ Bot Kyoto Sklep ONLINE jako {bot.user}!')

@bot.event
async def on_member_join(member):
    channel = bot.get_channel(ID_KANAL_POWITALNY)
    if channel:
        embed = discord.Embed(
            description=f"⛩️ **KYOTO SKLEP × NOWE OSOBY**\n\n📌 × Witaj {member.mention}!\n👤 × Jesteś **{len(member.guild.members)}** osobą.",
            color=0xff4500
        )
        embed.set_image(url=URL_BANNER_GLOWNY)
        await channel.send(content=f"{member.mention}", embed=embed)

# --- 4. KOMENDY ---

@bot.tree.command(name="ping", description="Test latencji bota")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"🏓 Pong! {round(bot.latency * 1000)}ms", ephemeral=True)

@bot.command()
@commands.has_permissions(administrator=True)
async def say(ctx, *, tresc):
    await ctx.message.delete()
    embed = discord.Embed(description=tresc, color=0xff00ea)
    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def wyslij_panel(ctx):
    embed = discord.Embed(
        title="🛒 I CENNIK PRODUKTÓW",
        description="Kliknij poniżej, aby sprawdzić aktualną ofertę sklepu!",
        color=0x2f3136
    )
    embed.set_image(url=URL_BANNER_GLOWNY)
    await ctx.send(embed=embed, view=CennikView())

@bot.command()
@commands.has_permissions(administrator=True)
async def wyslij_restock(ctx):
    embed = discord.Embed(
        title="⛩️ KYOTO SKLEP × WYBIERZ RESTOCK",
        description="👉 **× Wybierz poniżej daną rolę, aby otrzymywać powiadomienia!**\n\nKliknij w menu poniżej, aby odebrać rangę.",
        color=0xf1c40f 
    )
    embed.set_image(url=URL_BANNER_RESTOCK)
    await ctx.send(embed=embed, view=RoleView())

@bot.command()
@commands.has_permissions(administrator=True)
async def wyslij_metody(ctx):
    opis_metod = (
        "<:blik:1467173057549565985> **× BLIK**\n"
        "<:Paypal:1467173442091487417> **× PAYPAL**\n"
        "<:psc:1467173520672030983>**× PSC**\n"
        "<:ltc:1467173619816726650> **× LTC**\n"
        "<:crypto:1467174337642631414>**× CRYPTO**"
    )
    embed = discord.Embed(title="⛩️ KYOTO SKLEP × PŁATNOŚCI", description=opis_metod, color=0x9e6bff)
    embed.set_image(url=URL_BANNER_METODY)
    await ctx.send(embed=embed, view=MetodyView())

@bot.command()
@commands.has_permissions(administrator=True)
async def wyslij_legit(ctx):
    embed = discord.Embed(
        title="⛩️ KYOTO SKLEP × REAKCJE",
        description="**Reakcja :no: bez dowodu skutkuje blokadą.**",
        color=0xf1c40f
    )
    embed.set_image(url=URL_BANNER_LEGIT)
    msg = await ctx.send(embed=embed)
    await msg.add_reaction("✅")
    await msg.add_reaction("❌")

# PAMIĘTAJ O NOWYM TOKENIE!
bot.run("MTQ2NzA5ODQ4NzU5MzEwNzYwMQ.Grsl8s.VuQpD9OQoIPW9F0xM0K4mlct0TaGs2a52ECYVU")