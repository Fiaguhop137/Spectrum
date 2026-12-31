import discord,asyncio,os,json,re,cairosvg,shutil,subprocess,datetime
from discord import app_commands
import unicodedata,difflib
from ollama import AsyncClient
from time import perf_counter
from dotenv import load_dotenv
from urllib.parse import quote
from zoneinfo import ZoneInfo
load_dotenv()
CHAT_LOG_FILE="chat.log"
USERS_FILE="users.json"
ROLES_FILE="roles.json"
REPO_URL="https://github.com/Fiaguhop137/Spectrum"
BASE_DIR=os.path.dirname(os.path.abspath(__file__))
APPROVED_PRONOUNS_FILE=os.path.join(BASE_DIR,"approved_pronouns.json")
DEFAULT_APPROVED_PRONOUNS=[
    "he/him",
    "she/her",
    "they/them",
    "he/they",
    "she/they",
    "they/he",
    "they/she",
    "it/its",
    "he/it",
    "she/it",
    "they/it",
    "xe/xem",
    "ze/zir",
    "ze/hir",
    "ey/em",
    "fae/faer",
    "any",
    "any/all",
    "ask",
    "none",
    "neo",
]
PRONOUN_AUTOFILL={
    "he":"he/him",
    "she":"she/her",
    "they":"they/them",
    "it":"it/its",
    "xe":"xe/xem",
    "ze":"ze/zir",
    "ey":"ey/em",
    "fae":"fae/faer",
}
def load_approved_pronouns():
    try:
        with open(APPROVED_PRONOUNS_FILE,"r",encoding="utf-8") as file:
            data=json.load(file)
        if isinstance(data,dict):
            items=data.get("approved",[])
        elif isinstance(data,list):
            items=data
        else:
            raise ValueError("approved_pronouns.json must be a JSON list")
        return [str(p).strip().lower() for p in items if str(p).strip()]
    except (FileNotFoundError,json.JSONDecodeError,ValueError) as e:
        print(f"Warning: failed to load {APPROVED_PRONOUNS_FILE} ({e}); using defaults.")
        return list(DEFAULT_APPROVED_PRONOUNS)
HOMOGLYPH_MAP=str.maketrans({
    "а":"a","в":"b","с":"c","е":"e","ё":"e","һ":"h","і":"i","ї":"i","ј":"j",
    "к":"k","м":"m","н":"h","о":"o","р":"p","ѕ":"s","т":"t","у":"y","х":"x","ӏ":"l",
    "А":"a","В":"b","С":"c","Е":"e","Ё":"e","Һ":"h","І":"i","Ї":"i","Ј":"j",
    "К":"k","М":"m","Н":"h","О":"o","Р":"p","Ѕ":"s","Т":"t","У":"y","Х":"x","Ӏ":"l",
    "α":"a","β":"b","ε":"e","η":"n","ι":"i","κ":"k","μ":"m","ν":"v","ο":"o",
    "ρ":"p","ς":"s","τ":"t","υ":"u","χ":"x",
    "Α":"a","Β":"b","Ε":"e","Η":"n","Ι":"i","Κ":"k","Μ":"m","Ν":"v","Ο":"o",
    "Ρ":"p","Τ":"t","Υ":"u","Χ":"x",
})
ZERO_WIDTH_RE=re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
def fold_homoglyphs(text:str)->str:
    cleaned=ZERO_WIDTH_RE.sub("",text)
    normalized=unicodedata.normalize("NFKC",cleaned)
    return normalized.translate(HOMOGLYPH_MAP)
def normalize_pronouns(raw:str)->str:
    s=fold_homoglyphs(raw).strip().lower()
    s=re.sub(r"[\s\-_/]+","/",s).strip("/")
    if s in PRONOUN_AUTOFILL:
        return PRONOUN_AUTOFILL[s]
    return s
def resolve_pronoun(raw:str,approved_pronouns:list)->tuple[str,bool]:
    folded=normalize_pronouns(raw)
    if folded in approved_pronouns:
        return raw.strip(),False
    matches=difflib.get_close_matches(folded,approved_pronouns,n=1,cutoff=0.0)
    if matches:
        return matches[0],True
    if approved_pronouns:
        best=max(approved_pronouns,key=lambda p:difflib.SequenceMatcher(None,folded,p).ratio())
        return best,True
    return folded,False
APPROVED_PRONOUNS=load_approved_pronouns()
async def ask_ollama(user_id:int,display_name:str,userprompt:str)->str:
    history=ollama_history.setdefault(user_id,[])
    user_msg={"role":"user","content":f"{display_name}: {userprompt}"}
    messages=[{"role":"system","content":prismprompt}]+history+[user_msg]
    try:
        response_data=await ollama.chat(model='dolphin-mistral',messages=messages)
        reply=(response_data.message.content if hasattr(response_data,"message") else response_data.get("message",{}).get("content","")).strip()
        if not reply:
            return "I couldn't generate a response. Please try again."
        history.append(user_msg)
        history.append({"role":"assistant","content":reply})
        if len(history)>MAX_OLLAMA_MESSAGES:
            ollama_history[user_id]=history[-MAX_OLLAMA_MESSAGES:]
        return reply
    except Exception as e:
        return f"Sorry, I couldn't reach Ollama right now ({e})."
open(CHAT_LOG_FILE,"a").close()
TOKEN=os.getenv("DISCORD_TOKEN")
intents=discord.Intents.default()
intents.presences=True
intents.members=True
intents.message_content=True
prism=discord.Client(intents=intents)
ollama=AsyncClient()
tree=app_commands.CommandTree(prism)
ollama_history={}
MAX_OLLAMA_MESSAGES=20
spectrum_server_id=1511895185007579206
spectrum_channel_id=1534523744779763823
mod_channel_id=1534523821762281602
logs_channel_id=1575696146649710662
member_role_name="ultraviolet"
dev_role_name="infrared"
owner_role_name="radio"
mod_role_name="xray"
with open(__file__,"r",encoding="utf-8") as self:
    prismprompt="You are a helpful assistant named Prism. Your job is to help users with their questions for the Spectrum discord server. Keep in mind that you should keep your responses concise and helpful. No other bots are installed in this server, and only the following information is relevant. Do not provide any information that is not in the following context.\n\nHere is how prism works:\n"+self.read()
for data_file in (USERS_FILE,ROLES_FILE):
    try:
        with open(data_file,"r",encoding="utf-8") as file:
            prismprompt+=f"\n\n{data_file}:\n"+file.read()
    except FileNotFoundError:
        pass
BANNED_WORDS_FILE=os.path.join(BASE_DIR,"banned_words.json")
def load_banned_words():
    try:
        with open(BANNED_WORDS_FILE,"r",encoding="utf-8") as file:
            data=json.load(file)
        if not isinstance(data,list):
            raise ValueError("banned_words.json must be a JSON list")
        return [str(w).strip() for w in data if str(w).strip()]
    except (FileNotFoundError,json.JSONDecodeError,ValueError) as e:
        print(f"Warning: failed to load {BANNED_WORDS_FILE} ({e}); using empty list.")
        return []
def compile_banned_words(words):
    if not words:
        return None
    return re.compile(r"\b(?:"+"|".join(map(re.escape,words))+r")\b",re.IGNORECASE)
_banned_words_mtime=None
banned_words=None
def get_banned_words_pattern():
    global _banned_words_mtime,banned_words
    try:
        mtime=os.path.getmtime(BANNED_WORDS_FILE)
    except OSError:
        mtime=None
    if mtime!=_banned_words_mtime:
        _banned_words_mtime=mtime
        banned_words=compile_banned_words(load_banned_words())
    return banned_words
get_banned_words_pattern()
alternating_spam_pattern=re.compile(r"^(?P<first>.+)\n(?P<second>.+)\n(?P=first)\n(?P=second)\n(?P=first)$",re.DOTALL)
def load_users():
    try:
        with open(USERS_FILE,"r") as file:return json.load(file)
    except FileNotFoundError:return{}
def save_users(users):
    with open(USERS_FILE,"w") as file:json.dump(users,file,indent=4,ensure_ascii=False)
def load_roles():
    try:
        with open(ROLES_FILE,"r") as file:return json.load(file)
    except FileNotFoundError:return {}
def save_roles(roles):
    with open(ROLES_FILE,"w") as file:json.dump(roles,file,indent=4,ensure_ascii=False)
users=load_users()
roles=load_roles()
def ensure_user_roles():
    changed=False
    for user in users.values():
        if "roles" not in user or not isinstance(user["roles"],list):
            user["roles"]=[]
            changed=True
    if changed:save_users(users)
ensure_user_roles()
def generate_flag(code:str,username:str)->str:
    HEIGHT=5040
    WIDTH=HEIGHT*4//3
    HEX=set("0123456789abcdefABCDEF")
    text=code.strip().lower()
    circle="o" in text
    if circle:
        top_text,bottom_text=text.split("o",1)
        top_code="".join(c for c in top_text if c in HEX)
        bottom_code="".join(c for c in bottom_text if c in HEX)
        if not top_code or not bottom_code:raise ValueError("Circle flags need colors on both sides of o.")
        top_colors=[top_code[i:i+6]for i in range(0,len(top_code)-5,6)]
        bottom_colors=[bottom_code[i:i+6]for i in range(0,len(bottom_code)-5,6)]
        if not top_colors or not bottom_colors:
            raise ValueError("Each color must contain exactly 6 hexadecimal digits.")
        final_code=top_code+"o"+bottom_code
        size=HEIGHT
        center=size/2
        radius=center
        svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="100%" height="100%"><!-- Generated by Fiaguhop137's flag generator. The code used to generate this flag was {final_code} --><defs><clipPath id="top"><rect x="0" y="0" width="{size}" height="{center}"/></clipPath><clipPath id="bottom"><rect x="0" y="{center}" width="{size}" height="{center}"/></clipPath></defs>'''
        top_ring_width=radius/len(top_colors)
        svg+='<g clip-path="url(#top)">'
        for index,color in enumerate(top_colors):
            ring_radius=radius-(index*top_ring_width)
            svg+=(f'<circle cx="{center}" cy="{center}" 'f'r="{ring_radius}" fill="#{color}"/>')
        svg+='</g>'
        bottom_ring_width=radius/len(bottom_colors)
        svg+='<g clip-path="url(#bottom)">'
        for index,color in enumerate(bottom_colors):
            ring_radius=radius-(index*bottom_ring_width)
            svg+=(f'<circle cx="{center}" cy="{center}" 'f'r="{ring_radius}" fill="#{color}"/>')
        svg+='</g></svg>'
        return svg
    base_text,separator,chevron_text=text.partition(">")
    base_code="".join(c for c in base_text if c in HEX)
    chevron_code=("".join(c for c in chevron_text if c in HEX)if separator else "")
    colors=[base_code[i:i+6]for i in range(0,len(base_code)-5,6)]
    chevron_colors=[chevron_code[i:i+6]for i in range(0,len(chevron_code)-5,6)]
    if not colors:raise ValueError("No valid 6-digit hexadecimal colors found.")
    final_code=base_code+(">"+chevron_code if separator else "" )
    collapsed=[]
    for color in colors:
        if collapsed and collapsed[-1][0]==color:collapsed[-1]=(color,collapsed[-1][1]+1)
        else:collapsed.append((color,1))
    total_stripes=len(colors)
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="100%" height="100%"><!-- Generated by Fiaguhop137's flag generator. The code used to generate this flag was {final_code} -->'''
    y=0
    for index,(color,count) in enumerate(collapsed):
        if index==len(collapsed)-1:height=HEIGHT-y
        else:height=count/total_stripes*HEIGHT
        svg+=(f'<rect x="0" y="{y}" width="{WIDTH}" 'f'height="{height}" fill="#{color}"/>\n')
        y+=height
    if chevron_colors:
        triangle_inset=HEIGHT/(2*len(chevron_colors))
        for index,color in enumerate(chevron_colors):
            inset=index*triangle_inset
            tip=HEIGHT/2-inset
            svg+=(f'<polygon points="0,{inset} 'f'{tip},{HEIGHT/2} 'f'0,{HEIGHT-inset}" fill="#{color}"/>\n')
    svg+='</svg>\n'
    return svg
async def echo(message,channel:discord.TextChannel):return await channel.send(message)
def role_permissions(role_data):return discord.Permissions(role_data.get("permissions",0))
async def sync_roles(server:discord.Guild):
    ensure_user_roles()
    numbered_roles={}
    for role in server.roles:
        if role.name.isdigit():numbered_roles[role.name]=role
    valid_users={str(user_id)for user_id in users}
    for role_id,role in list(numbered_roles.items()):
        if role_id not in valid_users:
            try:await role.delete(reason="User no longer exists in users.json")
            except discord.HTTPException:pass
    for user_id in valid_users:
        member=server.get_member(int(user_id))
        if member is None:continue
        role=numbered_roles.get(user_id)
        if role is None:
            try:
                role=await server.create_role(name=user_id,color=discord.Colour(int(users[user_id].get("color","000000"),16)),reason="Prism user role")
                numbered_roles[user_id]=role
            except discord.HTTPException:continue
        elif role.color.value!=discord.Colour(int(users[user_id].get("color","000000"),16)).value:
            try:await role.edit(color=discord.Colour(int(users[user_id].get("color","000000"),16)),reason="Prism user role synchronization")
            except discord.HTTPException:pass
    discord_named_roles={role.name:role for role in server.roles if not role.name.isdigit() and not role.is_default() and not role.managed}
    configured_role_names=set(roles.keys())
    for role_name,role_data in roles.items():
        if role_name.isdigit():
            continue
        role=discord.utils.get(server.roles,name=role_name)
        if role is None:
            try:
                role=await server.create_role(name=role_name,color=discord.Colour.default(),permissions=role_permissions(role_data),reason="Role defined in roles.json")
            except discord.HTTPException as e:
                await echo(f"Failed to create role `{role_name}`: {e}",prism.get_channel(mod_channel_id))
                continue
        else:
            try:
                permissions=role_permissions(role_data)
                if(role.color.value!=discord.Colour.default().value or role.permissions.value!=permissions.value):await role.edit(color=discord.Colour.default(),permissions=permissions,reason="roles.json synchronization")
            except discord.HTTPException as e:await echo(f"Failed to update role `{role_name}`: {e}",prism.get_channel(mod_channel_id))
    discord_named_roles={role.name:role for role in server.roles if not role.name.isdigit() and not role.is_default() and not role.managed}
    configured_role_names=set(roles.keys())
    for role_name,role in list(discord_named_roles.items()):
        if role_name not in configured_role_names:
            try:await role.delete(reason="Role is not defined in roles.json")
            except discord.HTTPException:pass
    for role_name,role_data in roles.items():
        if role_name.isdigit():continue
        expected_color=discord.Colour.default()
        expected_permissions=role_permissions(role_data)
        role=discord.utils.get(server.roles,name=role_name)
        if role is None:
            try:role=await server.create_role(name=role_name,color=expected_color,permissions=expected_permissions,reason="Role defined in roles.json")
            except discord.HTTPException as e:await echo(f"Failed to create role `{role_name}`: {e}",prism.get_channel(mod_channel_id))
            continue
        if role.color.value!=expected_color.value:
            try:await role.edit(color=expected_color,reason="roles.json color synchronization")
            except discord.HTTPException as e:await echo(f"Failed to update color for role `{role_name}`: {e}",prism.get_channel(mod_channel_id))
        if role.permissions.value!=expected_permissions.value:
            try:await role.edit(permissions=expected_permissions,reason="roles.json permission synchronization")
            except discord.HTTPException as e:await echo(f"Failed to update permissions for role `{role_name}`: {e}",prism.get_channel(mod_channel_id))
    for user_id,user_data in users.items():
        member=server.get_member(int(user_id))
        if member is None:
            continue
        wanted_roles=[]
        numbered_role=numbered_roles.get(user_id)
        if numbered_role is not None:wanted_roles.append(numbered_role)
        for role_name in user_data.get("roles",[]):
            role=discord_named_roles.get(role_name)
            if role is not None:wanted_roles.append(role)
        wanted_ids={role.id for role in wanted_roles}
        for member_role in list(member.roles):
            if member_role.is_default():continue
            if member_role.id not in wanted_ids:
                try:await member.remove_roles(member_role,reason="Prism role synchronization")
                except discord.HTTPException:pass
        for role in wanted_roles:
            if role not in member.roles:
                try:await member.add_roles(role,reason="Prism role synchronization")
                except discord.HTTPException:pass
async def update_nickname(member:discord.Member):
    user=users.get(str(member.id))
    if user is None:return  
    nickname=f'{user["name"]} ({user["pronouns"]})'
    if user["pronouns"].lower()=="neo":nickname=f'{user["name"]}'
    if member.nick!=nickname:
        try:await member.edit(nick=nickname)
        except discord.HTTPException as e:
            await echo(f"Failed to update nickname: {e}",prism.get_channel(spectrum_channel_id))
            users[str(member.id)]["name"]="unknown"
            users[str(member.id)]["pronouns"]="try ~set or ~help"
            save_users(users)
def has_role(member,role_name):
    return any(role.name==role_name for role in member.roles)
def resolve_role(role_identifier:str):
    clean_name=role_identifier.strip("<@&>")
    if clean_name in roles:
        return clean_name
    lower_ident=role_identifier.lower()
    for role_data in roles.values():
        if role_data.get("short")==lower_ident:
            return role_data.get("name")
    return None
def resolve_member(guild:discord.Guild,member_identifier:str):
    member_identifier=member_identifier.strip("<@!>")
    member=guild.get_member(int(member_identifier))if member_identifier.isdigit()else None
    if member is not None:return member
    for m in guild.members:
        if m.name.lower()==member_identifier.lower()or(m.nick and m.nick.lower()==member_identifier.lower()):
            return m
    return None
def get_main_help()->str:
    return (
        "```markdown\n"
        " ≈Available commands: \n"
        " ~help                                  - Show this help message\n"
        " ~help --more                           - Get more help\n"
        " ~ping                                  - Get the bot's latency\n"
        " ~echo <message>                        - Echos the message back\n"
        " ~set <name|pronouns|color> <value>     - Set your name, pronouns, or color\n"
       f" ~sset <user> <name|pronouns|color> <v> - Set another member's info ({mod_role_name} only)\n"
        " ~source [repo|license|<file.json>]     - Show repo link, LICENSE, or JSON files\n"
        " ~flag <code>                           - Generate a flag based on the provided hex color code\n"
        " ~flush                                 - Immediately send the entire log buffer\n"
       f" ~reboot                                - Reboot the bot ({dev_role_name} only)\n"
        " ~purge <type> <etc>                    - Delete messages according to the specified type and parameters\n"
       f" ~role <tgl|shw|add|del> <role> <user>  - Edit a member's roles ({mod_role_name} only)\n"
        "```"
    )
COMMAND_HELP={
    "help": {
        "summary": "Show the command list, detailed help for a command, or ask Prism via Ollama.",
        "usage": "`~help`, `~help <command> [subcommand]`, `~help -m <question>`, `~help -m reset` (also `/help`)",
        "args": "`<command>` optional command name (leading `~`/`/` stripped); `[subcommand]` optional topic; `-m`/`--more` asks Prism using rolling chat memory; `reset`/`--reset` clears your memory.",
        "permissions": "Everyone.",
        "notes": "Calling `~help` or `/help` with no args prints the main markdown list. `-m` keeps up to 20 recent messages per user in memory.",
        "examples": "`~help set`, `~help purge bots`, `~help -m how do roles work?`, `/help prompt:role add`",
        "subs": {
            "-m": "**`~help -m <question>` / `~help --more <question>`**\nSends your question to Prism (Ollama) with your rolling chat history. Use `~help -m reset` or `~help --more --reset` to clear your history.",
            "--more": "**`~help --more <question>` / `~help -m <question>`**\nSends your question to Prism (Ollama) with your rolling chat history. Use `~help --more reset` to clear your history.",
        },
    },
    "ping": {
        "summary": "Check the bot's latency.",
        "usage": "`~ping` (also `/ping`)",
        "args": "None.",
        "permissions": "Everyone.",
        "notes": "Sends a temporary message and edits it with the measured latency in milliseconds.",
        "examples": "`~ping`, `/ping`",
    },
    "echo": {
        "summary": "Repeat a message in the current channel.",
        "usage": "`~echo <message>` (also `/echo message:<text>`)",
        "args": "`<message>` text for the bot to send.",
        "permissions": "Everyone.",
        "notes": "For prefix `~echo`, the invoking message is deleted before sending the echoed text. Slash `/echo` sends the message directly.",
        "examples": "`~echo Hello Spectrum!`, `/echo message:Hello Spectrum!`",
    },
    "set": {
        "summary": "Set your own display name, pronouns, or hex color.",
        "usage": "`~set <name|pronouns|color> <value>` (also `/set key:<key> value:<value>`)",
        "args": "`key`: `name`, `pronouns`, or `color`. `value`: new value (6-digit hex for color, e.g. `FFAA00`).",
        "permissions": "Everyone.",
        "notes": "Rejects literal `|`, `<`, `>` characters in prefix usage. Initializes your profile entry if missing. Pronouns are normalized against homoglyphs/fancy fonts and matched against approved pronouns with a closest-match typo warning. Syncs roles and updates your nickname.",
        "examples": "`~set name Alex`, `~set pronouns they/them`, `~set color FFAA00`, `/set key:color value:00FFAA`",
        "subs": {
            "name": "**`~set name <value>`**\nSets your profile display name, syncs roles, and updates your server nickname.",
            "pronouns": "**`~set pronouns <value>`**\nSets your pronouns using homoglyph/fancy-font normalization and approved-pronoun matching (warns if closest-match typo fallback is used).",
            "color": "**`~set color <RRGGBB>`**\nValidates a 6-digit hex color code (no `#` prefix) and updates your personal color role.",
        },
    },
    "sset": {
        "summary": "Set another member's display name, pronouns, or hex color.",
        "usage": "`~sset <user> <name|pronouns|color> <value>` (also `/sset member:<member> key:<key> value:<value>`)",
        "args": "`<user>` mention/ID/name; `key`: `name`, `pronouns`, or `color`; `<value>`: new value (6-digit hex for color).",
        "permissions": f"`{mod_role_name}` role required.",
        "notes": "Bypasses the approved pronouns allowlist so moderators can set custom pronouns. Validates 6-digit hex color, syncs roles, and updates the target member's nickname.",
        "examples": "`~sset @Alex name Alexander`, `~sset @Alex pronouns xe/xem`, `~sset @Alex color 3366FF`",
    },
    "source": {
        "summary": "Show the source repository URL, LICENSE, or JSON config files.",
        "usage": "`~source [repo|license|<file.json>]` (also `/source target:<target>`)",
        "args": "`repo` (or `url`/`github`), `license`, or a `.json` filename discovered in the bot directory.",
        "permissions": "Everyone.",
        "notes": "With no arguments, lists the repo URL, license hint, and all discovered `.json` files. Sends content as a file attachment if it exceeds Discord's message limit.",
        "examples": "`~source`, `~source repo`, `~source license`, `~source roles.json`",
    },
    "flag": {
        "summary": "Generate a pride/color flag PNG and SVG from a flag hex code.",
        "usage": "`~flag <code>` (also `/flag code:<code>`)",
        "args": "`<code>` hex color code string accepted by `generate_flag`.",
        "permissions": "Everyone.",
        "notes": "Renders a 1200px PNG preview via CairoSVG. Cleans up temporary files, and only moves the SVG and runs `git sync` when rendering succeeds. Includes a link to the generated SVG.",
        "examples": "`~flag ff0000`, `~flag ff5500>00aaff`",
    },
    "flush": {
        "summary": "Immediately flush the chat log buffer to the logs channel.",
        "usage": "`~flush` (also `/flush`)",
        "args": "None.",
        "permissions": "Everyone.",
        "notes": "Checks for missing or empty/whitespace-only log files, sends logs in chunks up to 1,999 characters, and clears the log file only after sending succeeds.",
        "examples": "`~flush`, `/flush`",
    },
    "reboot": {
        "summary": "Reboot the Prism bot process.",
        "usage": "`~reboot` (also `/reboot`)",
        "args": "None.",
        "permissions": f"`{dev_role_name}` role required.",
        "notes": "Sends `Rebooting...` and restarts Prism via `/home/firebot/git/Spectrum/restart_prism.sh`.",
        "examples": "`~reboot`, `/reboot`",
    },
    "purge": {
        "summary": "Bulk-delete messages in the current channel.",
        "usage": "`~purge <count>`, `~purge bots <count>`, `~purge user <user_id> <count>`, `~purge nuke [bots|user <user_id>]` (also `/purge`)",
        "args": "`<count>` number of messages; `bots` bot messages only; `user <user_id>` specific user; `nuke` deletes all matching messages in batches of 100.",
        "permissions": f"`{mod_role_name}` role for standard/bots/user purges; `{owner_role_name}` role for `nuke` (and `{mod_role_name}` for `nuke bots`/`nuke user`).",
        "notes": "Slash `/purge` accepts `count`, `bots_only`, `member`, and `nuke`.",
        "examples": "`~purge 20`, `~purge bots 50`, `~purge user 123456789 10`, `~purge nuke bots`, `/purge count:15 bots_only:True`",
        "subs": {
            "bots": f"**`~purge bots <count>`**\nDeletes up to `<count>` bot messages in the current channel. Requires `{mod_role_name}`.",
            "user": f"**`~purge user <user_id> <count>`**\nDeletes up to `<count>` messages from `<user_id>`. Requires `{mod_role_name}`.",
            "nuke": f"**`~purge nuke [bots|user <user_id>]`**\nDeletes all matching messages in batches of 100. Requires `{owner_role_name}` (and `{mod_role_name}` for `bots`/`user`).",
        },
    },
    "role": {
        "summary": "View or modify a member's roles.",
        "usage": "`~role <tgl|shw|add|del> <role> [member]` (also `/role action:<act> role:<role> member:[member]`)",
        "args": "`action`: `shw` (show), `add`, `del`, or `tgl` (toggle). `<role>`: role name/identifier. `[member]`: optional on `shw` (defaults to you), required on `add`/`del`/`tgl`.",
        "permissions": f"Everyone for `shw`; `{mod_role_name}` role required for `add`, `del`, and `tgl`.",
        "notes": "Updates `users.json` and calls `sync_roles` after mutations.",
        "examples": "`~role shw`, `~role shw @Alex`, `~role add ultraviolet @Alex`, `~role del xray @Alex`, `~role tgl infrared @Alex`",
        "subs": {
            "shw": "**`~role shw [role] [member]`**\nShows a member's roles (or checks whether they have a specific role). Member defaults to you if omitted.",
            "add": f"**`~role add <role> <member>`**\nAdds `<role>` to `<member>` and syncs roles. Requires `{mod_role_name}`.",
            "del": f"**`~role del <role> <member>`**\nRemoves `<role>` from `<member>` and syncs roles. Requires `{mod_role_name}`.",
            "tgl": f"**`~role tgl <role> <member>`**\nToggles `<role>` on `<member>` and syncs roles. Requires `{mod_role_name}`.",
        },
    },
}
def get_command_help(cmd_args:list)->str:
    if not cmd_args:
        return get_main_help()
    cmd_name=cmd_args[0].strip().lower().lstrip("~/")
    sub=cmd_args[1].strip().lower() if len(cmd_args)>1 else None
    info=COMMAND_HELP.get(cmd_name)
    if info is None:
        available=", ".join(f"`~{k}`" for k in COMMAND_HELP)
        return f"Unknown command `{cmd_name}`. Available commands: {available}. Use `~help` for the overview."
    if sub and "subs" in info and sub in info["subs"]:
        return info["subs"][sub]
    return (
        f"**`~{cmd_name}`** — {info['summary']}\n"
        f"**Usage:** {info['usage']}\n"
        f"**Arguments:** {info['args']}\n"
        f"**Permissions:** {info['permissions']}\n"
        f"**Notes:** {info['notes']}\n"
        f"**Examples:** {info['examples']}"
    )
async def run_cmd(cmd:str,args:list,message:discord.Message=None,interaction:discord.Interaction=None,is_slash:bool=False):
    if not is_slash:
        if not cmd or cmd[0]!="~":return
        cmd=cmd[1:]
    cmd=cmd.strip().lower()
    author=interaction.user if is_slash else message.author
    channel=interaction.channel if is_slash else message.channel
    guild=interaction.guild if is_slash else message.guild
    async def reply(content=None,file=None):
        if file is not None:
            if is_slash:
                return await interaction.followup.send(content=content,file=file)
            return await channel.send(content=content,file=file)
        if content is None:
            return None
        text=str(content)
        if not text:
            return None
        first_msg=None
        for i in range(0,len(text),2000):
            chunk=text[i:i+2000]
            sent=await (interaction.followup.send(chunk) if is_slash else echo(chunk,channel))
            if first_msg is None:
                first_msg=sent
        return first_msg
    if cmd=="help":
        if not args:
            await reply(get_main_help())
        elif args[0].lower() in ["--more","-m"]:
            userprompt=" ".join(args[1:]) if len(args)>1 else ""
            if userprompt.strip().lower() in ("reset","--reset"):
                ollama_history.pop(author.id,None)
                await reply("Cleared your Prism chat memory!")
            elif userprompt:
                response=await reply("Loading...")
                answer=await ask_ollama(author.id,author.display_name,userprompt)
                if response is not None:
                    await response.edit(content=answer[:2000])
                    if len(answer)>2000:
                        await reply(answer[2000:])
                else:
                    await reply(answer)
            else:
                await reply("To use this help command, simply type \"~help -m\" followed by your question (or \"~help -m reset\" to clear chat memory).")
        else:
            await reply(get_command_help(args))
    elif cmd=="ping":
        start_time=perf_counter()
        pong=await reply("Pong! (calculating, please wait...)")
        end_time=perf_counter()
        if pong is not None:
            await pong.edit(content=f"pong!: {(prism.latency+end_time-start_time)*500:.2f}ms")
    elif cmd=="echo":
        if not is_slash and message is not None:
            await message.delete()
        if not args:
            await reply("Usage: ~echo <message>")
            return
        await reply(" ".join(args))
    elif cmd=="set":
        if any(char in "".join(args) for char in ("|","<",">")):
            await reply("There's about a 80% chance you just tried to literally type ~set <bob|he/him|red> or something like that. I'd like to first imform you that you are an idiot. Secondly, the correct commands are ~set name bob, ~set pronouns he/him, or ~set color ff0000. Please try again.")
            return
        if len(args)<2:
            await reply("Usage: ~set <name|pronouns|color> <value>")
            return
        key=args[0].lower()
        value=" ".join(args[1:])
        if key not in ["name","pronouns","color"]:
            await reply("Usage: ~set <name|pronouns|color> <value>")
            return
        user_id=str(author.id)
        if user_id not in users:
            users[user_id]={"name":"unknown","pronouns":"try ~set or ~help","color":"000000","offenses":"0","roles":[]}
        if key=="color":
            try:color=int(value,16)
            except ValueError:
                await reply("Color must be a valid 6 digit hexadecimal value, e.g. FFAA00.")
                return
            if color<0x000000 or color>0xFFFFFF or len(value)!=6:
                await reply("Color must be a valid 6 digit hexadecimal value, e.g. FFAA00.")
                return
            users[user_id][key]=value.upper()
            save_users(users)
            role=discord.utils.get(guild.roles,name=user_id)
            if role is not None:await role.edit(color=discord.Colour(color))
            await reply(f"I set your color to {value.upper()}!")
            return
        if key=="pronouns":
            approved_pronouns=load_approved_pronouns()
            stored_value,used_fallback=resolve_pronoun(value,approved_pronouns)
            users[user_id][key]=stored_value
            save_users(users)
            await sync_roles(guild)
            await update_nickname(author)
            if used_fallback:
                await reply(f"I think you made a typo, so I set your pronouns to `{stored_value}` (closest match to what you typed). Let a {mod_role_name} know if you meant something else!")
            else:
                await reply(f"I set your pronouns to {stored_value}!")
            return
        users[user_id][key]=value
        save_users(users)
        await sync_roles(guild)
        await update_nickname(author)
        await reply(f"I set your {key} to {value}!")
    elif cmd=="sset":
        if not has_role(author,mod_role_name):
            return await reply(f"You need the {mod_role_name} role to use this command.")
        if len(args)<3:
            await reply("Usage: ~sset <user> <name|pronouns|color> <value>")
            return
        member=resolve_member(guild,args[0])
        if member is None:
            return await reply("Member not found.")
        key=args[1].lower()
        value=" ".join(args[2:])
        if key not in ["name","pronouns","color"]:
            await reply("Usage: ~sset <user> <name|pronouns|color> <value>")
            return
        target_id=str(member.id)
        if target_id not in users:
            users[target_id]={"name":"unknown","pronouns":"try ~set or ~help","color":"000000","offenses":"0","roles":[]}
        if key=="color":
            try:color=int(value,16)
            except ValueError:
                await reply("Color must be a valid 6 digit hexadecimal value, e.g. FFAA00.")
                return
            if color<0x000000 or color>0xFFFFFF or len(value)!=6:
                await reply("Color must be a valid 6 digit hexadecimal value, e.g. FFAA00.")
                return
            users[target_id][key]=value.upper()
            save_users(users)
            role=discord.utils.get(guild.roles,name=target_id)
            if role is not None:await role.edit(color=discord.Colour(color))
            await reply(f"I set {member.mention}'s color to {value.upper()}!")
            return
        users[target_id][key]=value
        save_users(users)
        await sync_roles(guild)
        await update_nickname(member)
        await reply(f"I set {member.mention}'s {key} to {value}!")
    elif cmd=="source":
        json_files=sorted(f for f in os.listdir(BASE_DIR) if f.endswith(".json") and os.path.isfile(os.path.join(BASE_DIR,f)))
        if not args:
            files_list=", ".join(f"`{f}`" for f in json_files) if json_files else "none"
            await reply(
                f"**Source repository:** {REPO_URL}\n"
                f"**License:** `LICENSE` (`~source license`)\n"
                f"**JSON files:** {files_list}\n"
                f"Use `~source repo`, `~source license`, or `~source <file.json>` to view them."
            )
            return
        target=args[0].lower()
        if target in ("repo","url","github"):
            await reply(REPO_URL)
            return
        if target=="license":
            license_path=os.path.join(BASE_DIR,"LICENSE")
            try:
                with open(license_path,"r",encoding="utf-8") as file:
                    content=file.read()
            except FileNotFoundError:
                await reply("LICENSE file not found.")
                return
            if len(content)<=1990:
                await reply(f"```\n{content}\n```")
            else:
                await reply("LICENSE is over 2000 characters, sending as a file:",file=discord.File(license_path,filename="LICENSE"))
            return
        matched=None
        for f in json_files:
            if target==f.lower() or f"{target}.json"==f.lower():
                matched=f
                break
        if matched is None:
            files_list=", ".join(f"`{f}`" for f in json_files) if json_files else "none"
            await reply(f"Unknown source target `{args[0]}`. Try `repo`, `license`, or one of: {files_list}")
            return
        json_path=os.path.join(BASE_DIR,matched)
        with open(json_path,"r",encoding="utf-8") as file:
            content=file.read()
        if len(content)<=1985:
            await reply(f"```json\n{content}\n```")
        else:
            await reply(f"`{matched}` is over 2000 characters, sending as a file:",file=discord.File(json_path,filename=matched))
    elif cmd=="flag":
        if not args:
            await reply("Usage: ~flag <hex color code>")
            return
        code="".join(args)
        user_id=str(author.id)
        user_name=users[user_id]["name"] if user_id in users else author.display_name
        try:
            svg=generate_flag(code,user_name)
            safe_code=re.sub(r"[^0-9a-f>o]","",code.lower())
            if not safe_code:
                await reply("Invalid flag code.")
                return
            svg_file=f"{safe_code}.svg"
            png_file=f"{safe_code}.png"
            with open(svg_file,"w") as file:file.write(svg)
            render_ok=False
            safe_author_name=re.sub(r"[^A-Za-z0-9_.-]","_",author.name).strip(".")
            if not safe_author_name or safe_author_name in {".",".."}:
                safe_author_name=f"user-{author.id}"
            try:
                cairosvg.svg2png(bytestring=svg.encode("utf-8"),write_to=png_file,output_width=1200)
                render_ok=True
                await reply(file=discord.File(png_file,filename=png_file))
            finally:
                if os.path.exists(png_file):os.remove(png_file)
                if render_ok:
                    output_directory=os.path.join("/home/firebot/git/Flags/special/generated",safe_author_name)
                    os.makedirs(output_directory,exist_ok=True)
                    destination=os.path.join(output_directory,svg_file)
                    shutil.move(svg_file,destination)
                    subprocess.run(["git","sync"])
                else:
                    if os.path.exists(svg_file):os.remove(svg_file)
            if render_ok:
                url_author_name=quote(safe_author_name,safe="")
                url_filename=quote(svg_file,safe="")
                await reply(f"You can find the svg version "f"[here](<https://github.com/Fiaguhop137/Flags/blob/main/"f"special/generated/{url_author_name}/{url_filename}>)")
        except ValueError as e:await reply(f"Invalid flag code: {e}")
        except Exception as e:await reply(f"Failed to generate flag: {e}")
    elif cmd=="flush":
        try:
            with open(CHAT_LOG_FILE,"r") as chat_log:
                chat_logs=chat_log.read()
        except FileNotFoundError:
            await reply("No chat log found.")
            return
        if not chat_logs.strip():
            await reply("Chat log buffer is already empty.")
            return
        logs_channel=prism.get_channel(logs_channel_id)
        try:
            for i in range(0,len(chat_logs),1999):
                await echo(chat_logs[i:i+1999],logs_channel)
        except Exception as e:
            await reply(f"Failed to flush chat log: {e}")
            return
        with open(CHAT_LOG_FILE,"w") as chat_log:
            chat_log.write("")
        await reply("Flushed chat log buffer.")
    elif cmd=="reboot":
        if not has_role(author,dev_role_name):
            await reply("You are not authorized to use this command.")
            return
        await reply("Rebooting...")
        reboot="/home/firebot/git/Spectrum/restart_prism.sh"
        os.execv(reboot,[reboot])
    elif cmd=="purge":
        purge_type=args[0].lower() if args else ""
        if purge_type=="bots":
            if not has_role(author,mod_role_name):
                await reply("You are not authorized to use this command.")
                return
            if len(args)<2:
                await reply("Usage: ~purge bots <count>")
                return
            try:count=int(args[1])
            except ValueError:
                await reply("Count must be a valid integer.")
                return
            deleted=await channel.purge(limit=count,check=lambda m:m.author.bot)
            await reply(f"Deleted {len(deleted)} bot messages.")
        elif purge_type=="user":
            if not has_role(author,mod_role_name):
                await reply("You are not authorized to use this command.")
                return
            if len(args)<3:
                await reply("Usage: ~purge user <user_id> <count>")
                return
            try:
                user_id=int(args[1])
                count=int(args[2])
            except ValueError:
                await reply("User ID and count must be valid integers.")
                return
            deleted=await channel.purge(limit=count,check=lambda m:m.author.id==user_id)
            await reply(f"Deleted {len(deleted)} messages from user {user_id}.")
        elif purge_type=="nuke":
            if not has_role(author,owner_role_name):
                await reply("You are not authorized to use this command.")
                return
            nuke_type=args[1].lower() if len(args)>1 else ""
            if nuke_type=="bots":
                if not has_role(author,mod_role_name):
                    await reply("You are not authorized to use this command.")
                    return
                while await channel.purge(limit=100,check=lambda m:m.author.bot):
                    pass
                await reply("Deleted all bot messages.")
            elif nuke_type=="user":
                if not has_role(author,mod_role_name):
                    await reply("You are not authorized to use this command.")
                    return
                if len(args)<3:
                    await reply("Usage: ~purge nuke user <user_id>")
                    return
                try:
                    user_id=int(args[2])
                except ValueError:
                    await reply("User ID must be a valid integer.")
                    return
                while await channel.purge(limit=100,check=lambda m:m.author.id==user_id):
                    pass
                await reply(f"Deleted all messages from user {user_id}.")
            else:
                while await channel.purge(limit=100):
                    pass
                await reply("Deleted all messages.")
        else:
            if not has_role(author,mod_role_name):
                await reply("You are not authorized to use this command.")
                return
            if len(args)<1:
                await reply("Usage: ~purge <count>")
                return
            try:count=int(args[0])
            except ValueError:
                await reply("Count must be a valid integer.")
                return
            deleted=await channel.purge(limit=count)
            await reply(f"Deleted {len(deleted)} messages.")
    elif cmd=="role":
        if not args:
            await reply("Usage: ~role <tgl|shw|add|del> <role> [member]")
            return
        action=args[0].lower()
        if action not in ("add","del","shw","tgl"):
            await reply("Usage: ~role <tgl|shw|add|del> <role> [member]")
            return
        if action=="shw":
            role_name=resolve_role(args[1] if len(args)>1 else "")
            if len(args)>=3:
                member=resolve_member(guild," ".join(args[2:]))
                if member is None:
                    return await reply("Member not found.")
            elif len(args)==2 and role_name is None:
                member=resolve_member(guild,args[1])
                if member is None:
                    member=author
            else:
                member=author
            user_id=str(member.id)
            if role_name is None:
                if user_id not in users or "roles" not in users[user_id] or not users[user_id]["roles"]:
                    return await reply(f"{member.mention} has no roles.")
                role_list=", ".join(f"`{role}`" for role in users[user_id]["roles"])
                await reply(f"{member.mention} has the following roles: {role_list}")
            else:
                if user_id not in users or "roles" not in users[user_id] or role_name not in users[user_id]["roles"]:
                    return await reply(f"{member.mention} does not have `{role_name}`.")
                await reply(f"{member.mention} has `{role_name}`.")
            return
        if not has_role(author,mod_role_name):
            return await reply(f"You need the {mod_role_name} role to use this command.")
        if len(args)<3:
            await reply(f"Usage: ~role {action} <role> <member>")
            return
        role_name=resolve_role(args[1])
        if role_name is None:
            return await reply("Role not found.")
        member=resolve_member(guild," ".join(args[2:]))
        if member is None:
            return await reply("Member not found.")
        user_id=str(member.id)
        if user_id not in users:
            users[user_id]={"name":"unknown","pronouns":"try ~set or ~help","color":"000000","offenses":"0","roles":[]}
        if "roles" not in users[user_id]:
            users[user_id]["roles"]=[]
        if action=="add":
            if role_name in users[user_id]["roles"]:
                return await reply(f"{member.mention} already has `{role_name}`.")
            users[user_id]["roles"].append(role_name)
            save_users(users)
            await sync_roles(guild)
            await reply(f"Added `{role_name}` to {member.mention}.")
        elif action=="del":
            if role_name not in users[user_id]["roles"]:
                return await reply(f"{member.mention} does not have `{role_name}`.")
            users[user_id]["roles"].remove(role_name)
            save_users(users)
            await sync_roles(guild)
            await reply(f"Removed `{role_name}` from {member.mention}.")
        elif action=="tgl":
            if role_name in users[user_id]["roles"]:
                users[user_id]["roles"].remove(role_name)
                action_taken="removed"
            else:
                users[user_id]["roles"].append(role_name)
                action_taken="added"
            save_users(users)
            await sync_roles(guild)
            await reply(f"{action_taken.capitalize()} `{role_name}` for {member.mention}.")
    else:
        await reply(f"Unknown command: {cmd}. Type ~help for a list of commands.")
@prism.event
async def on_guild_join(server:discord.Guild):
    try:
        if server.id!=spectrum_server_id:
            valid_channels=[channel for channel in server.text_channels if(channel.permissions_for(server.me).view_channel and channel.permissions_for(server.me).send_messages)]
            if not valid_channels:raise ValueError("No valid channels found")
            await echo("Why did you add me? This bot is only for the Spectrum server.",valid_channels[0])
            raise ValueError("Invalid server found")
        else:await echo("Hello! I'm Prism, a discord bot for the Spectrum server. Type ~help for a list of commands.",prism.get_channel(spectrum_channel_id))
    except:await server.leave()
@prism.event
async def on_message(message:discord.Message):
    if message.author==prism.user:return
    user_id=str(message.author.id)
    if user_id not in users:
        users[user_id]={"name":"unknown","pronouns":"try ~set or ~help","color":"000000","offenses":"0","roles":[]}
        save_users(users)
    changed=False
    if "roles" not in users[user_id]:
        users[user_id]["roles"]=[]
        changed=True
    if "offenses" not in users[user_id]:
        users[user_id]["offenses"]="0"
        changed=True
    try:int(users[user_id]["offenses"])
    except (ValueError,TypeError):
        users[user_id]["offenses"]="0"
        changed=True
    if changed:save_users(users)
    violations=users[user_id]["offenses"]
    if message.guild is None:
        await message.author.send("I don't support DMs. Please use me in the Spectrum server.")
        return
    if message.author.bot:await asyncio.sleep(1)
    parts=message.content.split()
    if not parts:return
    cmd=parts[0]
    args=parts[1:]
    with open(CHAT_LOG_FILE,"r") as chat_log:
        lines=chat_log.readlines()
        recent_messages=[]
        for line in reversed(lines):
            try:
                line_author=line.rsplit("(",1)[1].split(")",1)[0].strip()
                if line_author!=user_id:
                    break
                recent_messages.append(line.split("):",1)[1].strip())
            except IndexError:
                break
            if len(recent_messages)==4:
                break
        recent_messages.reverse()
        current_message=message.content.strip()
        repeated_message=bool(recent_messages and recent_messages[-1]==current_message)
        alternating_messages=bool(
            len(recent_messages)==4
            and alternating_spam_pattern.fullmatch(
                "\n".join(recent_messages+[current_message])
            )
        )
        if repeated_message or alternating_messages:
            await message.delete()
            users[user_id]["offenses"]=str(int(users[user_id]["offenses"])+1)
            save_users(users)
    flush_flag=False
    with open(CHAT_LOG_FILE,"r") as chat_log:
        chars=chat_log.read()
        if len(chars)>1000:
            flush_flag=True
    if flush_flag:
        try:
            with open(CHAT_LOG_FILE,"r") as chat_log:
                chat_logs=chat_log.read()
            try:
                await echo(chat_logs[:1999],prism.get_channel(logs_channel_id))
            except discord.HTTPException:
                await echo("Failed to send chat log.",message.channel)
                return
        except FileNotFoundError:
            await echo("No chat log found.",message.channel)
            return
        with open(CHAT_LOG_FILE,"w") as chat_log:
            chat_log.write(chat_logs[1999:])
    with open(CHAT_LOG_FILE,"a") as chat_log:
        chat_log.write(f"[{datetime.datetime.now(ZoneInfo('America/New_York')).isoformat()}, "f"{message.guild}/{message.channel}] "f"{message.author}({message.author.id}): "f"{message.content}\n")
    active_banned=get_banned_words_pattern()
    if active_banned and active_banned.search(message.content):
        await message.delete()
        await echo(f"{message.author.mention}, that message was flagged as offensive, inappropriate, and/or vulgar. Ping a {mod_role_name} if you believe this is a mistake.",message.channel)
        await echo(f"Deleted message from {message.author} in {message.guild}/{message.channel}: {message.content}",prism.get_channel(mod_channel_id))
        users[user_id]["offenses"]=str(int(users[user_id]["offenses"])+1)
        save_users(users)
    if violations!=users[user_id]["offenses"]:
        violations=users[user_id]["offenses"]
        if int(violations)>5:
            await echo(f"{message.author.mention}, you have been muted for repeated violations(e.g., spamming, hate speech, etc.). Please contact a {mod_role_name} if you believe this is a mistake.",message.channel)
            await echo(f"{message.author} has been muted for {violations} violations.",prism.get_channel(mod_channel_id))
            await message.author.edit(timed_out_until=(discord.utils.utcnow()+datetime.timedelta(seconds=int(violations)*10)),reason=f"{violations} violations of the rules.")
        return
    else:
        current_offenses=int(users[user_id]["offenses"])
        if current_offenses>0:users[user_id]["offenses"]=str(current_offenses-1)
        save_users(users)
    await update_nickname(message.author)
    await run_cmd(cmd,args,message=message,is_slash=False)
    await update_nickname(message.author)
class JoinRoleView(discord.ui.View):
    def __init__(self,member_id:int,member_name:str,guild_id:int):
        super().__init__(timeout=None)
        self.member_id=member_id
        self.member_name=member_name
        self.guild_id=guild_id
        add_btn=discord.ui.Button(
            label=f"Add {member_role_name}",
            style=discord.ButtonStyle.success,
            custom_id=f"join_add_uv:{member_id}"
        )
        add_btn.callback=self.add_ultraviolet
        dismiss_btn=discord.ui.Button(
            label="Dismiss",
            style=discord.ButtonStyle.secondary,
            custom_id=f"join_dismiss_uv:{member_id}"
        )
        dismiss_btn.callback=self.dismiss
        self.add_item(add_btn)
        self.add_item(dismiss_btn)
    def _disable_all(self):
        for item in self.children:
            item.disabled=True
    async def add_ultraviolet(self,interaction:discord.Interaction):
        if not has_role(interaction.user,mod_role_name):
            await interaction.response.send_message(f"Only `{mod_role_name}` moderators can use this button.",ephemeral=True)
            return
        await interaction.response.defer()
        try:
            uid=str(self.member_id)
            if uid not in users or not isinstance(users[uid],dict):
                users[uid]={"roles":[]}
            ensure_user_roles()
            if member_role_name not in users[uid]["roles"]:
                users[uid]["roles"].append(member_role_name)
                save_users(users)
            guild=interaction.guild or prism.get_guild(self.guild_id)
            if guild is not None:
                await sync_roles(guild)
            self._disable_all()
            await interaction.edit_original_response(
                content=f"✅ {interaction.user.mention} added `{member_role_name}` to <@{self.member_id}> ({self.member_name}, `{self.member_id}`).",
                view=self
            )
        except Exception as e:
            await interaction.followup.send(f"Failed to add `{member_role_name}`: {e}",ephemeral=True)
    async def dismiss(self,interaction:discord.Interaction):
        if not has_role(interaction.user,mod_role_name):
            await interaction.response.send_message(f"Only `{mod_role_name}` moderators can use this button.",ephemeral=True)
            return
        self._disable_all()
        await interaction.response.edit_message(
            content=f"❎ Dismissed by {interaction.user.mention} for <@{self.member_id}> ({self.member_name}, `{self.member_id}`).",
            view=self
        )

@prism.event
async def on_member_join(member:discord.Member):
    await sync_roles(member.guild)
    await update_nickname(member)
    await echo(f"Hi {member.mention}! Welcome to the Spectrum server! Type ~help for a list of commands. ",prism.get_channel(spectrum_channel_id))
    if not member.bot and member.guild.id==spectrum_server_id:
        try:
            mod_channel=prism.get_channel(mod_channel_id)
            if mod_channel is None:
                mod_channel=await prism.fetch_channel(mod_channel_id)
            mod_role=discord.utils.get(member.guild.roles,name=mod_role_name)
            mod_ping=mod_role.mention if mod_role is not None else f"`@{mod_role_name}`"
            view=JoinRoleView(member.id,str(member),member.guild.id)
            await mod_channel.send(
                f"{mod_ping} New member joined: {member.mention} ({member}, ID: `{member.id}`). "
                f"Would you like to add `{member_role_name}` to them?\n"
                f"*(Fallback command: `~role add {member_role_name} {member.id}`)*",
                view=view
            )
        except Exception as e:
            print(f"Failed to send mod join notification for {member.id}: {e}")
@prism.event
async def on_member_update(before:discord.Member,after:discord.Member):
    if before.nick!=after.nick:
        await update_nickname(after)
@prism.event
async def on_ready():
    server=prism.get_guild(spectrum_server_id)
    if server is None:
        return
    await sync_roles(server)
    try:
        await tree.sync(guild=discord.Object(id=spectrum_server_id))
    except Exception as e:
        print(f"Failed to sync slash commands: {e}")
    for user in server.members:
        await update_nickname(user)
    await echo("Prism has rebooted! Type ~help for a list of commands.",prism.get_channel(spectrum_channel_id))
GUILD_OBJ=discord.Object(id=spectrum_server_id)
async def run_slash(interaction:discord.Interaction,cmd:str,args:list):
    await interaction.response.defer(thinking=True)
    try:
        await run_cmd(cmd,args,interaction=interaction,is_slash=True)
    except Exception as e:
        await interaction.followup.send(f"Something went wrong: {e}")
@tree.command(name="ping",description="Get the bot's latency",guild=GUILD_OBJ)
async def slash_ping(interaction:discord.Interaction):
    await run_slash(interaction,"ping",[])
@tree.command(name="help",description="Show help or ask Prism a question",guild=GUILD_OBJ)
@app_commands.describe(prompt="Optional command name, subcommand, '-m <question>', or '-m reset'")
async def slash_help(interaction:discord.Interaction,prompt:str=None):
    args=prompt.split() if prompt and prompt.strip() else []
    await run_slash(interaction,"help",args)
@tree.command(name="set",description="Set your name, pronouns, or color",guild=GUILD_OBJ)
@app_commands.choices(key=[
    app_commands.Choice(name="name",value="name"),
    app_commands.Choice(name="pronouns",value="pronouns"),
    app_commands.Choice(name="color",value="color"),
])
async def slash_set(interaction:discord.Interaction,key:app_commands.Choice[str],value:str):
    await run_slash(interaction,"set",[key.value,value])
@tree.command(name="sset",description="Set another member's name, pronouns, or color (mod only)",guild=GUILD_OBJ)
@app_commands.choices(key=[
    app_commands.Choice(name="name",value="name"),
    app_commands.Choice(name="pronouns",value="pronouns"),
    app_commands.Choice(name="color",value="color"),
])
async def slash_sset(interaction:discord.Interaction,member:discord.Member,key:app_commands.Choice[str],value:str):
    await run_slash(interaction,"sset",[str(member.id),key.value,value])
@tree.command(name="source",description="Show repo link, LICENSE, or JSON files",guild=GUILD_OBJ)
async def slash_source(interaction:discord.Interaction,target:str=None):
    args=[target] if target else []
    await run_slash(interaction,"source",args)
@tree.command(name="echo",description="Echoes a message back",guild=GUILD_OBJ)
async def slash_echo(interaction:discord.Interaction,message:str):
    await run_slash(interaction,"echo",[message])
@tree.command(name="flag",description="Generate a flag based on a hex color code",guild=GUILD_OBJ)
async def slash_flag(interaction:discord.Interaction,code:str):
    await run_slash(interaction,"flag",[code])
@tree.command(name="role",description="View or edit a member's roles",guild=GUILD_OBJ)
@app_commands.choices(action=[
    app_commands.Choice(name="show",value="shw"),
    app_commands.Choice(name="add",value="add"),
    app_commands.Choice(name="del",value="del"),
    app_commands.Choice(name="tgl",value="tgl"),
])
async def slash_role(interaction:discord.Interaction,action:app_commands.Choice[str],role:str,member:discord.Member=None):
    args=[action.value,role]+([str(member.id)] if member is not None else [])
    await run_slash(interaction,"role",args)
@tree.command(name="purge",description="Delete messages in this channel (mod only)",guild=GUILD_OBJ)
async def slash_purge(interaction:discord.Interaction,count:int=None,bots_only:bool=False,member:discord.Member=None,nuke:bool=False):
    if nuke:
        if bots_only:
            args=["nuke","bots"]
        elif member is not None:
            args=["nuke","user",str(member.id)]
        else:
            args=["nuke"]
    elif bots_only:
        args=["bots"]+([str(count)] if count is not None else [])
    elif member is not None:
        args=["user",str(member.id)]+([str(count)] if count is not None else [])
    else:
        args=[str(count)] if count is not None else []
    await run_slash(interaction,"purge",args)
@tree.command(name="flush",description="Immediately send the entire log buffer",guild=GUILD_OBJ)
async def slash_flush(interaction:discord.Interaction):
    await run_slash(interaction,"flush",[])
@tree.command(name="reboot",description="Reboot the bot (dev only)",guild=GUILD_OBJ)
async def slash_reboot(interaction:discord.Interaction):
    await run_slash(interaction,"reboot",[])
prism.run(TOKEN)    
