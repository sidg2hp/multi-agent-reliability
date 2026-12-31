"""Retrieve pinned open papers for private local review. Requires pdftotext."""
import csv
import hashlib
import subprocess
from search import CACHE, get

if __name__ == "__main__":
    with open("review/screening.csv", encoding="utf8") as f:
        included = [r for r in csv.DictReader(f) if r["decision"] == "include"]
    for row in included:
        ident = row["version"]
        url = ("https://aclanthology.org/"+ident+".pdf" if row["query"] == "ACL" else
               "https://arxiv.org/pdf/"+ident)
        body = get(url, ident+".pdf")
        if hashlib.sha256(body).hexdigest() != row["pdf_sha256"]:
            raise ValueError("Check changed manuscript: "+ident)
        target = CACHE/(ident+".txt")
        if not target.exists():
            subprocess.run(["pdftotext","-enc","UTF-8",str(CACHE/(ident+".pdf")),
                            str(target)],check=True)
        if target.stat().st_size < 1000:
            raise ValueError("Inspect extraction: "+ident)
    print("Verified", len(included), "manuscripts")
