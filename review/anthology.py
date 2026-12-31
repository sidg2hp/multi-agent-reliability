"""Independent title search across ACL and EMNLP annual collections."""
import re
import csv
from xml.etree import ElementTree as ET
from search import get

pattern = re.compile(r"position(al)? bias|multi.agent debate|(?:peer|group) (?:influence|conformity)|error propagation|sycophancy.*multi.agent|multi.agent.*sycophancy|anchoring bias",re.I)
with open("review/acl.csv","w",encoding="utf-8",newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["paper","title"])
    for year in range(2023,2026):
        for event in ["acl","emnlp"]:
            fn = f"{year}.{event}.xml"
            root = ET.fromstring(get("https://raw.githubusercontent.com/acl-org/acl-anthology/master/data/xml/"+fn,fn))
            print(fn,len(root.findall(".//paper")),flush=True)
            for vol in root.findall("volume"):
                for p in vol.findall("paper"):
                    title = "".join(p.find("title").itertext())
                    if pattern.search(title):
                        w.writerow([f"{year}.{event}-{vol.get('id')}.{p.get('id')}",title])
