"""Nexus GitHub memory. Python 3.10+, standard library only."""
import argparse
import base64
import getpass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.request

REPO = "Tugra-okuyucu/Nexus"
REPO_ID = 1507552126
BRANCH = "main"
ROOT = Path(__file__).resolve().parent
SECTIONS = ("USER", "PREFERENCES", "GOALS", "PROJECTS", "DECISIONS", "CONTEXT", "MEMORY")
KEY = re.compile(r"[a-z][a-z0-9_-]{0,47}")
# A secondary warning, not a guarantee that a given note is non-sensitive.
RISK = re.compile(
    r"(?i)(github_pat_|gh[pousr]_|sk-[\w-]{10,}|-----BEGIN|bearer\s|eyJ[\w-]+\."
    r"|[^\s@]+@[^\s@]+|(?:\d[ .-]?){10}|(?:[a-z0-9+/=_-]{36,})"
    r"|(?:parola|şifre|password|secret|token|api[ _-]?key|iban|kimlik no|kart no)"
    r"|(?:sağlık|teşhis|hastalık|tedavi|tahlil|ilaç|banka|ev adres|maaş|kredi kart)"
    r"|(?:https?://|file:|<|>|[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]))"
)

def validate(key, value):
    if not KEY.fullmatch(key) or RISK.search(key):
        raise ValueError("Anahtar için küçük Latin harfleri, rakam, - veya _ kullanın.")
    if not value.strip() or value != value.strip() or len(value) > 360 or RISK.search(value):
        raise ValueError("Kayıt reddedildi. Tek satırda yalnızca kısa, hassas olmayan bir tercih yazın.")

def path_for(section):
    if section not in SECTIONS:
        raise ValueError("Geçersiz bölüm.")
    return f"memory/{section}.md"

def dump(section, records):
    path_for(section)
    if len(records) > 100:
        raise ValueError("Önce bu bölümü sadeleştirin.")
    lines = [f"# {section}", ""]
    for key, value in sorted(records.items()):
        validate(key, value)
        lines.append(f"- **{key}** — {value}")
    return "\n".join(lines) + "\n"

def parse(section, raw):
    if len(raw) > 150000 or not raw.startswith(f"# {section}\n\n"):
        raise ValueError("Beklenmeyen başlık veya boyut. Yazma durdu.")
    data = {}
    for line in raw.splitlines()[2:]:
        hit = re.fullmatch(r"- \*\*([a-z0-9_-]+)\*\* — (.+)", line)
        if not hit or hit[1] in data:
            raise ValueError("Biçim hatası veya yinelenen anahtar. Yazma durdu.")
        validate(hit[1], hit[2])
        data[hit[1]] = hit[2]
    if dump(section, data) != raw:
        raise ValueError("Dosya sırası veya satır biçimi beklenenden farklı.")
    return data

def modify(records, op, key, value=None):
    result = records.copy()
    if op == "add" and key in result:
        raise ValueError("Anahtar zaten var. Düzeltmek için edit kullanın.")
    if op in ("edit", "forget") and key not in result:
        raise ValueError("Kayıt bulunamadı.")
    if op == "forget":
        del result[key]
    elif op in ("add", "edit"):
        validate(key, value)
        result[key] = value
    else:
        raise ValueError("Beklenmeyen işlem.")
    return result

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def credential():
    # Never put the credential into an argument, file, or log.
    token = os.getenv("NEXUS_GITHUB_TOKEN")
    if not token:
        try:
            proc = subprocess.run(["gh", "auth", "token", "--hostname", "github.com"],
                                  capture_output=True, text=True, timeout=10)
            if proc.returncode == 0:
                token = proc.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            pass
    if not token and sys.stdin.isatty():
        token = getpass.getpass("Yalnızca bu işlem için GitHub erişim anahtarı (gizli): ")
    if not token or not token.isascii() or not re.fullmatch(r"[a-zA-Z0-9_]+", token):
        raise ValueError("GitHub oturumu bulunamadı. README içindeki erişim seçeneklerine bakın.")
    return token

class GitHub:
    def __init__(self, token):
        self.token = token
        self.opener = urllib.request.build_opener(NoRedirect())

    def api(self, suffix, body=None):
        req = urllib.request.Request("https://api.github.com/repos/" + REPO + suffix,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json",
                     "Content-Type":"application/json", "User-Agent": "NexusMemory"})
        try:
            with self.opener.open(req, timeout=20) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise ValueError(f"GitHub HTTP {error.code}. Yetkiyi veya güncel sürümü kontrol edin. Otomatik tekrar yok.") from None

    def guard(self):
        meta = self.api("")
        if not (meta.get("id") == REPO_ID and meta.get("full_name") == REPO
                and meta.get("private") is True and meta.get("visibility") == "private"
                and meta.get("default_branch") == BRANCH and meta.get("archived") is False):
            raise ValueError("Doğru, aktif ve gizli Nexus deposu doğrulanamadı. İşlem durdu.")

    def read(self, section):
        path = path_for(section)
        self.guard()
        item = self.api("/contents/" + path + "?ref=" + BRANCH)
        if (item.get("path") != path or item.get("type") != "file" or item.get("encoding") != "base64"
                or not re.fullmatch("[a-f0-9]{40}", item.get("sha", ""))):
            raise ValueError("Dosya doğrulanamadı.")
        raw = base64.b64decode(item["content"]).decode("utf-8")
        return parse(section, raw), item["sha"]

    def write(self, section, records, sha):
        path = path_for(section)
        raw = dump(section, records)
        self.guard()
        result = self.api("/contents/" + path, {
            "sha": sha, "branch": BRANCH, "message": f"Nexus: update {section}",
            "content": base64.b64encode(raw.encode()).decode()})
        current, actual = self.read(section)
        if actual != result["content"]["sha"] or current != records:
            raise ValueError("Yazma sonrası sonuç belirsiz. Tekrar denemeden depoyu kontrol edin.")
        return result["commit"]["sha"]

def run():
    if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser(description="Nexus • kişisel tercih kayıtları")
    sub = cli.add_subparsers(dest="op", required=True)
    sub.add_parser("check", help="Paket kopyasını çevrimdışı doğrula")
    show = sub.add_parser("show", help="Güncel GitHub kaydını oku")
    show.add_argument("section", choices=SECTIONS)
    for op in ("add","edit","forget"):
        cmd = sub.add_parser(op)
        cmd.add_argument("section", choices=SECTIONS)
        cmd.add_argument("key")
    a = cli.parse_args()
    if a.op == "check":
        total = sum(len(parse(s, (ROOT/path_for(s)).read_text(encoding="utf-8"))) for s in SECTIONS)
        print(f"Yerel kopya doğrulandı. {len(SECTIONS)} bölüm, {total} kayıt.")
        return
    if a.op != "show" and not sys.stdin.isatty():
        raise ValueError("Değişiklik için etkileşimli onay gerekiyor.")
    gh = GitHub(credential())
    records, sha = gh.read(a.section)
    if a.op == "show":
        print(dump(a.section, records))
        return
    print("GitHub'daki eski sürümler kalır. Hassas bilgi veya çıkarım girmeyin.")
    if a.key in records:
        print("Mevcut:", records[a.key])
    value = None if a.op == "forget" else input("Yeni kısa kayıt: ").strip()
    desired = modify(records, a.op, a.key, value)
    if desired == records:
        print("Değişiklik yok.")
        return
    print(REPO, BRANCH, a.section, a.key, "→", desired.get(a.key, "(güncel dosyadan kaldır)"))
    if input("Bu değişikliği GitHub'a yazmak için EVET yazın: ").strip() != "EVET":
        print("İptal edildi.")
        return
    commit = gh.write(a.section, desired, sha)
    print("Doğrulandı:", "https://github.com/" + REPO + "/commit/" + commit)

if __name__ == "__main__":
    try:
        run()
    except (ValueError, OSError, KeyError, EOFError, KeyboardInterrupt) as error:
        sys.exit(str(error) if isinstance(error, ValueError) else
                 "İşlem doğrulanamadı. Yeniden denemeden GitHub kaydını kontrol edin.")
