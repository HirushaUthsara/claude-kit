"""Fail when tracked files hold personal or company-specific details (CLAUDE.md: "Method, not facts").

  python3 .github/scripts/privacy_scan.py            scan every tracked file
  python3 .github/scripts/privacy_scan.py selftest

Pattern-based: real-looking emails, user folders, GUIDs, Azure DevOps organizations and Azure/Databricks
hostnames that aren't placeholders. Extra words to block (company, client and product names) come from the
PRIVACY_DENYLIST environment variable (comma or newline separated; set it as a repository secret so the
names themselves never land in the repo). Stdlib only.
"""
import os
import re
import subprocess
import sys

PLACEHOLDER = re.compile(r"contoso|fabrikam|example|acme|my[-_ ]?|your|<[^>]*>|\{[^}]*\}|\.\.\.|x{3,}|(\d)\1{7,}", re.I)
OK_USERS = {"you", "me", "alice", "user", "runner", "runneradmin", "username", "name", "public", "default"}
# Public, well-known Windows GUIDs (power overlays, USB selective suspend), not tenant or subscription IDs.
OK_GUIDS = {"961cc777-2547-4f9d-8174-7d86181b8a7a", "ded574b5-45a0-4f42-8737-46345c09c238",
            "2a737441-1930-4402-8d77-b2bebba308a3", "48e6b7a6-50f5-4782-a5d4-53bb8f07e226"}
OK_EMAILS = re.compile(r"noreply@anthropic\.com|@example\.(com|org)|@contoso\.com|git@github\.com|"
                       r"users\.noreply\.github\.com", re.I)
RULES = [
    ("email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I),
     lambda m: not OK_EMAILS.search(m.group(0))),
    ("user folder", re.compile(r"(?:[A-Za-z]:[\\/]+|//[a-z]/|/mnt/[a-z]/)Users[\\/]+([^\\/\s'\"`]+)|/home/([^/\s'\"`]+)"),
     lambda m: (m.group(1) or m.group(2) or "").lower() not in OK_USERS
     and not (m.group(1) or m.group(2) or "").startswith(("<", "$", "%"))),
    ("GUID", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I),
     lambda m: len(set(m.group(0).lower().replace("-", ""))) >= 9 and m.group(0).lower() not in OK_GUIDS),
    ("Azure DevOps org", re.compile(r"dev\.azure\.com/([^/\s'\")`]+)|([\w-]+)\.visualstudio\.com", re.I),
     lambda m: not PLACEHOLDER.search(m.group(0))),
    ("cloud host", re.compile(r"(?<![\w.-])[\w.-]+\.(azurewebsites\.net|azuredatabricks\.net|cloud\.databricks\.com|azurecr\.io|"
                              r"vault\.azure\.net|database\.windows\.net|blob\.core\.windows\.net|azurefd\.net|"
                              r"azurecontainerapps\.io)\b", re.I),
     lambda m: not PLACEHOLDER.search(m.group(0))),
]


def denylist():
    raw = os.environ.get("PRIVACY_DENYLIST", "")
    return [w.strip() for w in re.split(r"[,\n]", raw) if len(w.strip()) >= 3]


def scan_text(path, text, words):
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        for name, rx, bad in RULES:
            for m in rx.finditer(line):
                if bad(m):
                    found.append(f"{path}:{n}: {name}: {m.group(0)[:80]}")
        low = line.lower()
        for w in words:
            if w.lower() in low:
                found.append(f"{path}:{n}: denylisted word (from PRIVACY_DENYLIST)")
    return found


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout.decode()
    return [p for p in out.split("\0") if p]


def main():
    words, found = denylist(), []
    for path in tracked():
        if path == ".github/scripts/privacy_scan.py":  # its own patterns and test strings
            continue
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except (UnicodeDecodeError, OSError):
            continue  # binary or unreadable: nothing to scan
        found += scan_text(path, text, words)
    for line in found:
        print(line)
    print(f"privacy scan: {len(found)} finding(s); denylist words: {len(words)}")
    return 1 if found else 0


def selftest():
    bad = ["mail jane.doe@corp.lk", "adb-4829104729301847.7.azuredatabricks.net", "C:\\Users\\jdoe\\projects", "/mnt/c/Users/jdoe/x", "/home/jdoe/x",
           "sub 3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90", "https://dev.azure.com/RealOrg/Proj",
           "api-prod-01.azurewebsites.net", "corpname here"]
    good = ["noreply@anthropic.com", "C:\\Users\\you\\Documents", "//c/Users/<you>/x", "/home/user/x",
            "00000000-0000-0000-0000-00000000abcd", "11111111-2222-3333-4444-555555555555",
            "https://dev.azure.com/contoso/Proj", "dev.azure.com/<org>", "contosoprodapi01.azurewebsites.net",
            "my-api.azurewebsites.net", "git@github.com:x/y", "adb-1111111111111111.1.azuredatabricks.net",
            "/mnt/c/Users/<user>/x", "C:\\Users\\Public\\x", "961cc777-2547-4f9d-8174-7d86181b8a7a",
            "$env:USERPROFILE", "C:\\Users\\$env:USERNAME"]
    for s in bad:
        assert scan_text("t", s, ["corpname"]), f"missed: {s}"
    for s in good:
        assert not scan_text("t", s, ["corpname"]), f"false positive: {s} -> {scan_text('t', s, [])}"
    print("ok")


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["selftest"] else main())
