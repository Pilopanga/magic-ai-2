"""Prepare only generated directories; optionally download the local ASR model."""
import argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument("--whisper",action="store_true")
 args=parser.parse_args()
 for name in ("data","reports","uploads","models","tools"):
  (ROOT/name).mkdir(exist_ok=True)
 if args.whisper:
  from huggingface_hub import snapshot_download
  snapshot_download("Systran/faster-whisper-base",local_dir=str(ROOT/"models/whisper-base"))
if __name__=="__main__":main()
