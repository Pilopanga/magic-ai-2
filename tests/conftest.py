"""Avoid application import initializing the user's database."""
import os,tempfile
from pathlib import Path
_TEMP=tempfile.TemporaryDirectory(prefix="magic2-tests-")
os.environ["MAGIC2_DATABASE"]=str(Path(_TEMP.name)/"bootstrap.sqlite")
