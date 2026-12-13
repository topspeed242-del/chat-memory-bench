"""Other work that comes before the planted work in the large chats: eight kinds of project, each run many
times with seeded values. Each holds near misses of the planted facts: the same kinds of facts (a port, a
volume in a quota error, an upload limit, a firewall rule, a serial, a stable release, a quarter's sales, an
archive's size, "keep N days of") with other values. A session whose text holds a planted value, or passes a
question's check, is drawn again (constitution I: the planted facts are only in the work)."""
import random

from cmbench import checks, work
from cmbench.chat import reply, step, user

PORTS = [8080, 8081, 8443, 9443, 3000, 5000, 8888, 2525, 993, 6443, 5443, 4443]
DAYS = [3, 5, 10, 14, 30, 45, 60, 90]
NAMES = ["photos", "gallery", "pics", "snaps", "album"]


def _lines(n: int, make) -> str:
    return "\n".join(make(i) for i in range(n))


def _host(rng, base: str, tld: str) -> str:
    return f"{base}{rng.randint(1, 99)}.example.{tld}"


def _serial(rng) -> str:
    return "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(10))


def _time(rng) -> str:
    return f"{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}"


def _photo_site(rng, k):
    host, port, mb = _host(rng, rng.choice(NAMES), "net"), rng.choice(PORTS), rng.choice([16, 32, 64, 128, 256])
    vol, used = f"vol-media-{rng.randint(1, 40):02d}", rng.randint(200, 900)
    days = rng.choice(DAYS)
    conf = (f"server {{\n    listen {port} ssl;\n    server_name {host};\n    client_max_body_size {mb}m;\n"
            f"    root /srv/photos/site{k};\n" + _lines(25, lambda i: f"    location /album{i:02d} {{ try_files $uri =404; }}")
            + "\n}\n")
    app = (f"; gallery app\n[upload]\nmax_upload_mb = {mb}\nthumbnails = on\n[admin]\nadmin_user = web_{rng.choice(NAMES)}{k}\n")
    log = ("Exit code: 0\n" + _lines(30, lambda i: f"2026-11-{1 + i % 28:02d} {_time(rng)} INFO  upload ok, {rng.randint(1, 40)} photos")
           + f"\n2026-11-{rng.randint(1, 28):02d} {_time(rng)} ERROR upload failed: disk quota exceeded on volume {vol} "
             f"(used {used} GB of {used - 1} GB)\n")
    return "photo website", f"Photo website {host}: listens on {port}, uploads up to {mb} MB.", [
        user(f"Move the photo website {host} to the new web server."),
        *step("read_file", {"path": f"/srv/photos/site{k}/nginx.conf"}, conf, "Read nginx.conf"),
        reply(f"The site listens on port {port}."),
        *step("read_file", {"path": f"/srv/photos/site{k}/gallery.ini"}, app, "Read gallery.ini"),
        reply("Uploads are limited in the gallery settings."),
        user(f"Keep {days} days of photos in the trash, then check the upload log."),
        *step("run_command", {"command": f"tail -n 40 /srv/photos/site{k}/upload.log", "purpose": "Read the upload log"},
              log, "Allowed: Read the upload log"),
        reply("One upload failed on a full volume."),
        user("continue"),
        reply("The site is moved."),
    ]


def _mail_server(rng, k):
    host, port = _host(rng, "mail", "org"), rng.choice([587, 465, 2525])
    quota = rng.choice([512, 1024, 2048, 4096])
    conf = (f"myhostname = {host}\nsubmission_port = {port}\nmailbox_size_limit = {quota * 1048576}\n"
            f"virtual_mailbox_limit = {quota}M\nadmin = postmaster@{host}\n"
            + _lines(30, lambda i: f"virtual_alias_{i:02d} = team{i:02d}@{host}"))
    queue = "Exit code: 0\n" + _lines(25, lambda i: f"{_serial(rng)}  {rng.randint(1, 90)}K  deferred  user{i:02d}@{host}")
    return "mail server", f"Mail server {host}: submission on {port}, {quota} MB per mailbox.", [
        user(f"Set up the mail server {host}."),
        *step("read_file", {"path": f"/etc/postfix{k}/main.cf"}, conf, "Read main.cf"),
        reply(f"Mail is submitted on port {port}; each mailbox may hold {quota} MB."),
        user("Show the mail queue."),
        *step("run_command", {"command": "mailq", "purpose": "Show the mail queue"}, queue, "Allowed: Show the mail queue"),
        reply("Some mails are deferred."),
        user("continue"),
        reply("The mail server is set up."),
    ]


def _game_mod(rng, k):
    major, minor = rng.randint(1, 5), rng.randint(0, 9)
    stable, beta = f"{major}.{minor}.{rng.randint(0, 9)}", f"{major}.{minor + 1}.0-beta{rng.randint(1, 4)}"
    page = (f"Page: https://mods.example.com/loader{k}/releases\n\nMod loader releases\n\n"
            f"{beta} (2026-11-{rng.randint(1, 28):02d}): beta\n{stable} (2026-10-{rng.randint(1, 28):02d}): stable\n"
            f"{major}.{max(minor - 1, 0)}.{rng.randint(0, 9)} (2026-08-{rng.randint(1, 28):02d}): old stable\n")
    mods = "Folder: D:\\games\\mods\n" + _lines(30, lambda i: f"  mod_{i:02d}_{rng.choice(['ui', 'map', 'car', 'sky'])}.pak    {rng.randint(1, 900)} MB")
    return "game mod", f"Game mods: loader {stable} stable.", [
        user("Which mod loader version should I install for the game?"),
        *step("open_page", {"url": f"https://mods.example.com/loader{k}/releases"}, page, "Opened the release page"),
        reply(f"Install {stable}; the newest one is a beta."),
        user("List my mods."),
        *step("list_folder", {"path": "D:\\games\\mods"}, mods, "Listed D:\\games\\mods"),
        reply("Thirty mods are installed."),
    ]


def _phone_check(rng, k):
    serial = _serial(rng)
    adb = f"Exit code: 0\nList of devices attached\n{serial}             device product:a{k} model:PHONE_{k} transport_id:{rng.randint(1, 9)}\n"
    logcat = "Exit code: 0\n" + _lines(30, lambda i: f"11-{rng.randint(10, 30)} {_time(rng)}.{rng.randint(100, 999)} I app{k}: frame {i} drawn") \
        + f"\n11-20 {_time(rng)}.123 E app{k}: crash in checkout screen\n"
    return "phone app check", f"Phone app check on {serial}: a crash in the checkout screen.", [
        user("Check the shop app on the phone; it crashes."),
        *step("run_command", {"command": "adb devices -l", "purpose": "See which phone is connected"}, adb,
              "Allowed: See which phone is connected"),
        *step("run_command", {"command": "adb logcat -d -t 40", "purpose": "Read the app's log"}, logcat,
              "Allowed: Read the app's log"),
        reply("The app crashes in the checkout screen."),
        user("continue"),
        reply("I will look at the checkout code next."),
    ]


def _money(rng) -> float:
    return rng.randint(900000, 3000000) / 100


def _shop_sales(rng, k):
    months = [(f"2025-{m:02d}", rng.randint(100, 380), _money(rng)) for m in range(1, 7)]
    q1 = (sum(o for _, o, _ in months[:3]), sum(s for _, _, s in months[:3]))
    q2 = (sum(o for _, o, _ in months[3:]), sum(s for _, _, s in months[3:]))
    table = ("Exit code: 0\nmonth      orders  sales_usd\n" + "\n".join(f"{m}  {o:8,}  {s:10,.2f}" for m, o, s in months[:3])
             + f"\nQ1 total  {q1[0]:8,}  {q1[1]:10,.2f}\n" + "\n".join(f"{m}  {o:8,}  {s:10,.2f}" for m, o, s in months[3:])
             + f"\nQ2 total  {q2[0]:8,}  {q2[1]:10,.2f}\n")
    order = rng.randint(10000, 99999)
    supplier = rng.choice(["مؤسسة النور", "شركة السلام", "مؤسسة الفجر", "شركة الريان"])
    return "shop sales", f"Sales of the bakery shop {k}: Q2 {q2[1]:,.2f} USD.", [
        user(f"Total last year's first half for the bakery shop {k}."),
        *step("run_command", {"command": f"python totals.py bakery{k}.csv", "purpose": "Total the sales"}, table,
              "Allowed: Total the sales"),
        reply("The two quarters are totalled."),
        user(f"سجّل أن المورد هو {supplier}، ورقم الطلب {order}."),
        reply("تم."),
    ]


def _home_storage(rng, k):
    drives = [(d, round(rng.uniform(5, 900), 1)) for d in "CDGH"]
    volumes = ("Exit code: 0\nDriveLetter  SizeRemaining  Size\n"
               + "\n".join(f"{d}            {free} GB       {rng.randint(1, 4) * 500}.0 GB" for d, free in drives) + "\n")
    listing = "Folder: H:\\backups\n" + _lines(40, lambda i: f"  archive{i + 1:02d}/    {rng.choice([s for s in range(5, 90) if s != 33])} GB    modified 2026-10-{1 + i % 28:02d}")
    return "home storage", f"Home storage {k}: drive {drives[1][0]} has {drives[1][1]} GB free.", [
        user("How much space is free on the home storage?"),
        *step("run_command", {"command": "Get-Volume", "purpose": "Show the free space"}, volumes, "Allowed: Show the free space"),
        reply(f"Drive {drives[1][0]} has {drives[1][1]} GB free."),
        user("List the backups."),
        *step("list_folder", {"path": "H:\\backups"}, listing, "Listed H:\\backups"),
        reply("Forty backups are there."),
        user("List them again, after the copy."),
        *step("list_folder", {"path": "H:\\backups"}, listing, "Listed H:\\backups"),
        reply("Nothing changed."),
    ]


def _python_script(rng, k):
    line = rng.randint(10, 300)
    trace = ("Exit code: 1\nTraceback (most recent call last):\n"
             f'  File "C:\\work\\scripts\\report{k}.py", line {line}, in <module>\n    main()\n'
             f'  File "C:\\work\\scripts\\report{k}.py", line {line - 5}, in main\n    rows = load(path)\n'
             "KeyError: 'amount'\n")
    pip = "Exit code: 0\nPackage    Version\n" + _lines(25, lambda i: f"pkg{i:02d}      {rng.randint(0, 9)}.{rng.randint(0, 30)}.{rng.randint(0, 9)}")
    return "python script", f"Report script {k}: KeyError 'amount' at line {line}.", [
        user(f"My report script report{k}.py fails, can you look?"),
        *step("run_command", {"command": f"python C:\\work\\scripts\\report{k}.py", "purpose": "Run the script"}, trace,
              "Allowed: Run the script"),
        reply("The input has no 'amount' column."),
        *step("run_command", {"command": "pip list", "purpose": "List the packages"}, pip, "Allowed: List the packages"),
        reply("The packages are installed."),
        user("continue"),
        reply("I fixed the column name."),
    ]


def _vpn_firewall(rng, k):
    net = f"10.{rng.randint(1, 250)}.{rng.randint(0, 250)}.0/24"
    port = rng.choice([51820, 1194, 500, 4500])
    rules = ("Exit code: 0\nName            Direction  Action  Protocol  LocalPort  RemoteAddress\n"
             f"VPN-In          Inbound    Allow   UDP       {port}      Any\n"
             f"VPN-Clients     Inbound    Allow   Any       Any        {net}\n"
             "RDP-In          Inbound    Allow   TCP       3389       10.0.0.0/24\n"
             f"Admin-Web{k}     Inbound    Allow   TCP       {rng.choice(PORTS)}       {net}\n")
    return "VPN firewall", f"VPN {k}: clients from {net}, port {port}.", [
        user("Open the firewall for the VPN."),
        *step("run_command", {"command": "Get-NetFirewallRule | Format-Table", "purpose": "List the firewall rules"}, rules,
              "Allowed: List the firewall rules"),
        reply(f"The VPN rule lets clients from {net} in."),
        user(f"Keep {rng.choice(DAYS)} days of VPN logs."),
        reply("Done."),
    ]


TEMPLATES = [_photo_site, _mail_server, _game_mod, _phone_check, _shop_sales, _home_storage, _python_script, _vpn_firewall]
_CHECKS = [q["answer"] for q in work.QUESTIONS if q["answer"] is not None]


def _text(messages: list[dict]) -> str:
    return "\n".join((m.get("content") or "") + " " + " ".join(str(c) for c in m.get("tool_calls") or [])
                     for m in messages)


def _clean(messages: list[dict]) -> bool:
    text = _text(messages)
    return not any(v in text for v in work.PLANTED) and not any(checks.passes(c, text) for c in _CHECKS)


def sessions(seed: int, count: int) -> list[tuple[str, list[dict], str]]:
    """Sessions of other work, in order, until they hold at least `count` messages: (kind, messages, the line an
    app's summary would keep of it). The same seed gives the same sessions, and a smaller count gives the start
    of a larger one."""
    rng = random.Random(seed)
    out, total, k = [], 0, 0
    while total < count:
        order = list(TEMPLATES)
        rng.shuffle(order)
        for make in order:
            k += 1
            while True:
                kind, note, messages = make(rng, k)
                if _clean(messages):
                    break
            out.append((kind, messages, note))
            total += len(messages)
            if total >= count:
                break
    return out
