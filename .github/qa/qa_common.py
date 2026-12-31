"""Exact checkout tests; no production data or network sends."""
from pathlib import Path
import os,tempfile
root=Path(os.environ.get("SET_QA_ROOT",Path(__file__).resolve().parents[2])).resolve()
reports=Path(os.environ.get("SET_QA_OUTPUT",Path(tempfile.gettempdir())/"set-website-qa")).resolve()
reports.mkdir(parents=True,exist_ok=True)
def launch(playwright):
 options={"headless":True}
 if os.environ.get("SET_QA_BROWSER"):
  options["executable_path"]=os.environ["SET_QA_BROWSER"]
 return playwright.chromium.launch(**options)
