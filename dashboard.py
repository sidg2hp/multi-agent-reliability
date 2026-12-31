"""Read-only loopback dashboard over curated synthetic research records."""
import csv
import io
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import crossed

ROOT=Path(__file__).resolve().parent


def snapshot():
    cases=crossed.jobs()
    dataset={"cases":[dict(name=n,task=t,gold=g) for n,t,g in cases],"models":{}}
    for name in ("q4","phi"):
        path=ROOT/f"results/crossed-{name}.json"
        metrics=crossed.summarize(name,path)
        raw=json.loads(path.read_text())
        dataset["models"][name]=dict(metrics=metrics,records=raw["cases"])
    return dataset


def download(data):
    buf=io.StringIO()
    out=csv.writer(buf)
    out.writerow(["model","case","family","gold","arm","order","first","final","tokens"])
    for name,m in data["models"].items():
        for i,(case,row) in enumerate(zip(data["cases"],m["records"],strict=True)):
            for arm,calls in row.items():
                for order,event in calls.items():
                    if order!="first":
                        out.writerow([name,i,case["name"],case["gold"],arm,order,
                                      calls["first"][0],event[0],event[1]+calls["first"][1]])
    return buf.getvalue().encode()


def server(port=8765):
    data=snapshot()
    files={"/":("text/html",(ROOT/"dashboard.html").read_bytes()),
           "/api/v1/study":("application/json",json.dumps(data).encode()),
           "/decisions.csv":("text/csv",download(data))}
    class View(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Host") not in (f"127.0.0.1:{self.server.server_port}",
                                                 f"localhost:{self.server.server_port}"):
                return self.send_error(403)
            if self.path not in files:
                return self.send_error(404)
            mime,payload=files[self.path]
            self.send_response(200)
            self.send_header("Content-Type",mime+"; charset=utf-8")
            self.send_header("Content-Length",str(len(payload)))
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(payload)
    return ThreadingHTTPServer(("127.0.0.1",port),View)


if __name__=="__main__":
    with server(int(sys.argv[1]) if len(sys.argv)>1 else 8765) as app:
        print(f"Open http://127.0.0.1:{app.server_port}/",flush=True)
        app.serve_forever()
