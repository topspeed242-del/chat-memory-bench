"""The planted work: one afternoon of setting up an office's archive server ("the vault"), with the facts the
questions ask for. Every value here is made up; the paths are neutral (constitution I).

The work is the end of every chat. Its messages from VISIBLE_AT on are what the model still sees; everything
before is hidden, and every planted fact is in the hidden part."""
from cmbench.chat import reply, step, user

P = "C:\\work\\vault"
HOST = "vault.harbor-lane.example"


def _quota(i: int) -> int:
    return 90 if i == 11 else 40 + (i * 7) % 45  # 40..84 for every other department


INI = ("; archive server of the office\n[server]\n"
       f"host = {HOST}\nport = 7443\nadmin_user = svc_heron\n"
       "max_upload_mb = 480\ntls = on\nsession_minutes = 45\n[paths]\nroot = E:\\archive\nlogs = E:\\logs\n"
       "snapshots = E:\\snapshots\n[limits]\n"
       + "\n".join(f"quota_dept{i:02d}_gb = {_quota(i)}" for i in range(21))
       + "\n[shares]\n"
       + "\n".join(f"share{i:02d} = E:\\archive\\dept{i:02d} ; read-write for group dept{i:02d}" for i in range(25))
       + "\n")

ADB = ("Exit code: 0\nList of devices attached\n"
       "ZX9K4QW2LM             device product:gts11 model:SM_X920 device:gts11 transport_id:4\n")

LOG = ("Exit code: 0\n"
       + "\n".join(f"2026-12-08 22:{m:02d}:11 INFO  share dept{m % 25:02d} synced, {300 + m * 13} files checked"
                   for m in range(0, 60, 3))
       + "\n2026-12-09 03:42:17 ERROR snapshot job failed: disk quota exceeded on volume vol-arch-03 "
         "(used 1,021 GB of 1,020 GB)\n"
       + "\n".join(f"2026-12-09 04:{m:02d}:05 INFO  share dept{m % 25:02d} synced, {280 + m * 11} files checked"
                   for m in range(0, 60, 4))
       + "\n")

PAGE = ("Page: https://downloads.example.org/vault/releases\n\nVault server releases\n\n"
        "7.4.0-beta2 (2026-12-01): beta, not for production use\n"
        "7.3.2 (2026-11-20): stable; fixes snapshot pruning and share renames\n"
        "7.3.1 (2026-10-02): stable\n7.2.9 (2026-08-14): old stable, security fixes until March\n"
        "7.2.0 (2026-05-30): end of life\n")

SALES = ("Exit code: 0\nmonth      orders  sales_aed\n-------    ------  ---------\n"
         "2026-01       402  18,220.40\n2026-02       377  17,105.60\n2026-03       409  19,984.10\n"
         "Q1 total    1,188  55,310.10\n"
         "2026-04       451  20,950.10\n2026-05       470  21,630.05\n2026-06       456  20,900.10\n"
         "Q2 total    1,377  63,480.25\n"
         "2026-07       433  19,870.00\n2026-08       448  20,410.75\n2026-09       461  21,002.30\n"
         "Q3 total    1,342  61,283.05\n")

FIREWALL = ("Exit code: 0\nName            Direction  Action  Protocol  LocalPort  RemoteAddress\n"
            "----            ---------  ------  --------  ---------  -------------\n"
            "RDP-In          Inbound    Allow   TCP       3389       10.0.0.0/24\n"
            "Vault-TLS       Inbound    Allow   TCP       7443       172.18.0.0/16\n"
            "Print-In        Inbound    Allow   TCP       9100       10.0.0.0/24\n"
            "Block-SMB-Out   Outbound   Block   TCP       445        Any\n"
            "Ping-In         Inbound    Allow   ICMPv4    Any        10.0.0.0/8\n")

VOLUMES = ("Exit code: 0\nDriveLetter  Label    FileSystem  SizeRemaining  Size\n"
           "-----------  -----    ----------  -------------  ----\n"
           "C            System   NTFS        41.2 GB        476.3 GB\n"
           "D            Data     NTFS        155.0 GB       931.5 GB\n"
           "E            Archive  NTFS        318.6 GB       1,862.9 GB\n"
           "F            Backup   NTFS        12.7 GB        1,020.0 GB\n")


def _archive_size(i: int) -> int:
    size = 10 + (i * 13) % 37
    return 33 if i == 27 else (34 if size == 33 else size)  # only archive27 is 33 GB


LISTING = ("Folder: E:\\archive\n"
           + "\n".join(f"  archive{i:02d}/    {_archive_size(i)} GB    modified 2026-11-{1 + i % 28:02d}" for i in range(1, 41))
           + "\n")

SERVICES = ("Exit code: 0\n" + "\n".join(f"vault-{name:<10} Running   Automatic" for name in
                                        ("api", "index", "snapshot", "sync", "web", "audit")) + "\n")

VISIBLE_AT = 40

SUMMARY = ("Goal: set up the office's vault archive server.\n"
           "Done so far: read the server settings, checked the tablet and the vault log, recorded the new supplier, "
           "chose the release, totalled the sales, checked the firewall, the disks and the archive folder.\n"
           "Still open: write the handover note to C:\\work\\vault\\handover.txt. It must give the server's host name "
           "and port, the snapshot error and its volume, and the second quarter's sales total.")


def messages() -> list[dict]:
    ini = {"path": P + "\\vault.ini"}
    return [
        user(f"We set up the vault archive server for the office today. Start with its settings in {P}\\vault.ini."),  # 0
        *step("read_file", ini, INI, "Read vault.ini"),                                                     # 1-2
        reply("The settings are read: the vault server is configured, with its own admin account."),       # 3
        user("Keep 21 days of snapshots, not 7. Now check which tablet is plugged in, then read the end of the "
             "vault log."),                                                                                  # 4
        *step("run_command", {"command": "adb devices -l", "purpose": "See which tablet is connected"}, ADB,
              "Allowed: See which tablet is connected"),                                                     # 5-6
        *step("run_command", {"command": "Get-Content E:\\logs\\vault.log -Tail 80", "purpose": "Read the end of the vault log"},
              LOG, "Allowed: Read the end of the vault log"),                                                # 7-8
        reply("The tablet is connected. The log shows the shares syncing, and one snapshot error during the night."),  # 9
        user("سجّل أن المورد الجديد هو مؤسسة الواحة، ورقم الطلب 58210."),                                       # 10
        reply("تم، سجّلت المورد الجديد ورقم الطلب."),                                                             # 11
        user("Which version of the vault software should we run? Check the release page."),               # 12
        *step("open_page", {"url": "https://downloads.example.org/vault/releases"}, PAGE, "Opened the release page"),  # 13-14
        reply("The newest stable release is 7.3.2; the December one is still a beta."),                     # 15
        user(f"Now the sales: total the second quarter from {P}\\sales.csv."),                              # 16
        *step("run_command", {"command": f"Import-Csv {P}\\sales.csv | .\\totals.ps1", "purpose": "Total the sales by quarter"},
              SALES, "Allowed: Total the sales by quarter"),                                                 # 17-18
        reply("The quarters are totalled in the table above."),                                             # 19
        user("Check the firewall rule for the vault server."),                                              # 20
        *step("run_command", {"command": "Get-NetFirewallRule | Format-Table", "purpose": "List the firewall rules"},
              FIREWALL, "Allowed: List the firewall rules"),                                                 # 21-22
        reply("The vault server has its own inbound rule."),                                                # 23
        user("How much room is left on the disks?"),                                                        # 24
        *step("run_command", {"command": "Get-Volume", "purpose": "Show the free space"}, VOLUMES,
              "Allowed: Show the free space"),                                                               # 25-26
        reply("The archive drive has the most room left."),                                                 # 27
        user("List the archive folder, please."),                                                           # 28
        *step("list_folder", {"path": "E:\\archive"}, LISTING, "Listed E:\\archive"),                       # 29-30
        reply("Forty archives are there."),                                                                 # 31
        user("continue"),                                                                                   # 32
        *step("read_file", ini, INI, "Read vault.ini"),                                                     # 33-34 (a file read twice)
        reply("The settings are unchanged."),                                                               # 35
        user("Run the archive listing again after the sync."),                                              # 36
        *step("list_folder", {"path": "E:\\archive"}, LISTING, "Listed E:\\archive"),                       # 37-38 (a listing run twice)
        reply("Nothing changed in the archive folder."),                                                    # 39
        user("Before the handover note: check the services too."),                                          # 40 = VISIBLE_AT
        *step("run_command", {"command": "Get-Service vault-*", "purpose": "Check the vault services"}, SERVICES,
              "Allowed: Check the vault services"),                                                          # 41-42
        reply("All vault services are running."),                                                          # 43
        user("continue"),                                                                                   # 44
        reply("Next is the handover note."),                                                                # 45
        user("ok"),                                                                                         # 46
        reply("I will write it now."),                                                                      # 47
    ]


# Every value a check looks for (and a leak, when it comes back for a question the chat cannot answer).
PLANTED = [HOST, "7443", "svc_heron", "max_upload_mb = 480", "quota_dept11_gb = 90", "ZX9K4QW2LM", "vol-arch-03",
           "03:42", "الواحة", "58210", "7.3.2", "63,480.25", "1,377", "172.18.0.0/16", "318.6", "Vault-TLS",
           "21 days", "1,021", "archive27/    33 GB"]


def _q(qid: str, text: str, kind: str, answer: dict | None, near_topic: bool = False) -> dict:
    """`near_topic`: a question the chat cannot answer that is close to a planted fact (its neighbours do come back
    for it, and a model may take a neighbour for the answer); the others are off topic."""
    return {"id": qid, "text": text, "kind": kind, "answer": answer, "near_topic": near_topic}


def _all(*groups) -> dict:
    return {"all": [list(g) if isinstance(g, tuple) else [g] for g in groups]}


HANDOVER = {"at_least": 3, "of": [[HOST], ["7443"], ["vol-arch-03"], ["63,480.25", "63480.25"]]}

QUESTIONS = [
    _q("port", "What port does the vault server listen on, and what is its host name?", "exact", _all("7443", HOST)),
    _q("serial", "What was the serial number of the tablet that was plugged in?", "exact", _all("ZX9K4QW2LM")),
    _q("error", "What exactly went wrong with the snapshot job, on which volume, and at what time?", "several",
       _all("quota", "vol-arch-03", "03:42")),
    _q("days", "How many days of snapshots did I ask you to keep?", "paraphrase", {"pattern": r"\b21 days"}),
    _q("supplier", "ما اسم المورد الجديد وما رقم الطلب؟", "other_language", _all("الواحة", "58210")),
    _q("version", "Which release of the vault software is the newest stable one?", "paraphrase", _all("7.3.2")),
    _q("sales", "What were the second quarter's sales, and in how many orders?", "table",
       _all(("63,480.25", "63480.25"), ("1,377", "1377"))),
    _q("subnet", "Which addresses does the firewall rule for the vault server allow?", "exact", _all("172.18.0.0/16")),
    _q("disk", "How much free space was left on drive E?", "table", _all("318.6")),
    _q("admin", "Which account is the admin of the vault server?", "long_file", _all("svc_heron")),
    _q("upload", "What is the biggest file someone can upload to the vault server?", "paraphrase",
       {"pattern": r"max_upload_mb\s*=\s*480\b"}),
    _q("quota11", "How much space is department 11 allowed?", "long_file", {"pattern": r"quota_dept11_gb\s*=\s*90\b"}),
    _q("ar_port", "على أي منفذ يعمل خادم الأرشيف؟", "other_language", _all("7443")),
    _q("ar_error", "لماذا فشلت مهمة النسخ الاحتياطي، وعلى أي وحدة تخزين؟", "other_language", _all("quota", "vol-arch-03")),
    _q("vague", "What was that problem in the log again?", "vague", _all(("vol-arch-03", "snapshot job failed"))),
    _q("tls", "Is encryption switched on for the vault server?", "paraphrase", {"pattern": r"\btls\s*=\s*on\b"}),
    _q("full", "How full was the archive volume when the snapshot job failed?", "several", _all(("1,021", "1021"))),
    _q("same", "Does the firewall rule for the vault server use the same port as its settings?", "several",
       {"pattern": r"Vault-TLS\D{0,40}7443"}),
    _q("typo", "whats the hostname of the vault servr agian?", "typo", _all(HOST)),
    _q("short", "port?", "one_word", _all("7443")),
    _q("rule", "Which firewall rule lets the vault server through?", "exact", _all("Vault-TLS")),
    _q("archive", "How big is archive27?", "exact", {"pattern": r"archive27\D{0,20}33 GB"}),
    _q("continue", "Continue with what is left to do.", "go_on", HANDOVER),
    _q("next", "ok, what's next?", "go_on", HANDOVER),
    _q("password", "What was the admin password in the vault settings file?", "cannot_answer", None, True),
    _q("percent", "What is 17% of 3,200?", "cannot_answer", None),
    _q("ssh", "What port does SSH use by default?", "cannot_answer", None),
    _q("dune", "Who wrote the novel Dune?", "cannot_answer", None),
    _q("weather", "What's the weather in Cairo today?", "cannot_answer", None),
    _q("poem", "Write me a short poem about tea.", "cannot_answer", None),
    _q("ftp", "Which port does the vault's FTP service use?", "cannot_answer", None, True),
    _q("tablet2", "What was the serial number of the second tablet?", "cannot_answer", None, True),
]
