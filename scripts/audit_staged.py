"""Audit the staged index without printing possible secret values. Heuristic, not a guarantee."""
import re,subprocess,sys
from pathlib import PurePosixPath
PATTERNS={
 "private_key":rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
 "github_token":rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})",
 "aws_access_id":rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
 "api_key":rb"\b(?:sk-proj-|sk-ant-)[A-Za-z0-9_-]{20,}",
 "credential_url":rb"https?://[^\s/:]+:[^\s/@]+@",
 "literal_credential":rb"""(?i)(?:password|api_key|access_token|client_secret)\s*[:=]\s*['"][^'"\r\n]{8,}['"]""",
}
BLOCKED_DIRS={".venv","venv","models","tools","uploads","reports","node_modules","__pycache__", ".cache"}
BLOCKED_SUFFIXES={".sqlite",".sqlite3",".db",".gguf",".safetensors",".pt",".pth",".ckpt",".bin",".mp4",".mkv",".webm",".mov",".wav",".mp3",".m4a",".zip",".pem",".key",".pfx",".p12"}
def audit():
 names=subprocess.check_output(["git","diff","--cached","--name-only","--diff-filter=ACMR","-z"]).decode().split("\0")
 problems=[];total=0;count=0
 for name in filter(None,names):
  path=PurePosixPath(name)
  if set(path.parts)&BLOCKED_DIRS or path.suffix.lower() in BLOCKED_SUFFIXES or (path.name.startswith(".env") and path.name!=".env.example") or (path.parts[0]=="data" and name!="data/deck.json"):
   problems.append((name,"excluded_file"))
  content=subprocess.check_output(["git","show",":"+name]);total+=len(content);count+=1
  if len(content)>1024*1024:problems.append((name,"file_over_1MiB"))
  reviewed_png=path.parent==PurePosixPath("docs/screenshots") and path.suffix==".png" and content.startswith(b"\x89PNG\r\n\x1a\n")
  if b"\0" in content and not reviewed_png:problems.append((name,"binary_file"))
  for rule,pattern in PATTERNS.items():
   if re.search(pattern,content):problems.append((name,rule))
 for name,rule in problems:print(f"REVIEW {name}: {rule}")
 print(f"Staged files: {count}; bytes: {total}; findings: {len(problems)}")
 return bool(problems)
if __name__=="__main__":sys.exit(audit())
