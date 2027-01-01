"""Vijana Africa synthetic incident intake prototype. Loopback by default, never a public field service."""
import argparse
import datetime
from contextlib import contextmanager
import hashlib
import hmac
import json
import os
import pathlib
import re
import secrets
import sqlite3
import ssl
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT=pathlib.Path(__file__).resolve().parent
SCHEMA="org.vijanaafrica.safereport.incident.v1"
CATEGORIES={"forced_displacement","child_labor","forced_labor","sexual_violence","physical_violence","armed_conflict","smuggling","mining_abuse","property_seizure","humanitarian_need","human_trafficking","abduction","intimidation","hazardous_mining","environmental_harm","other"}
SENSITIVE={"child_labor","sexual_violence","forced_labor","physical_violence","armed_conflict","human_trafficking","abduction","intimidation","hazardous_mining"}
FIELDS={"title","narrative","date","location","affected","actors","needs"}
KEYS=FIELDS|{"schema","synthetic","status","requires_editorial_review","source_type","urgency","categories","language","safeguarding_review_required"}
LIMIT=65536
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def validate(d):
    if not isinstance(d,dict) or set(d)!=KEYS or d["schema"]!=SCHEMA or d["synthetic"] is not True or d["status"]!="unverified" or d["requires_editorial_review"] is not True:raise ValueError()
    if d["source_type"] not in ("witness","secondhand","document","unspecified") or d["urgency"] not in ("urgent","routine","unspecified") or d["language"] not in ("en","fr","sw","mixed","unspecified"):raise ValueError()
    cats=d["categories"]
    if not isinstance(cats,list) or not cats or any(not isinstance(c,str) or c not in CATEGORIES for c in cats) or len(set(cats))!=len(cats):raise ValueError()
    if d["safeguarding_review_required"] is not bool(set(cats)&SENSITIVE):raise ValueError()
    for field in FIELDS:
        v=d[field]
        if v is None and field not in {"title","narrative"}:continue
        if not isinstance(v,str) or not v.strip() or len(v)>(6500 if field=="narrative" else 400):raise ValueError()
        # Defense-in-depth, not a privacy guarantee; reject explicit email or handles and coordinates.
        if re.search(r'[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}|(?<!\w)@[\w.]{2,}|[+-]?\d{1,2}\.\d{3,}\s*,\s*[+-]?\d{1,3}\.\d{3,}',v):raise ValueError()
    if len(canonical(d).encode())>LIMIT:raise ValueError()
    return d

class Store:
    def __init__(self,path):
        self.path=path
        if not path.exists():
            # Private local file, no public directory. No claim of encryption at rest.
            fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        if path.is_symlink() or not path.is_file() or path.stat().st_mode&0o077:raise ValueError("Database must be a private regular file")
        with self.open() as db:
            db.executescript("""CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY,digest TEXT UNIQUE NOT NULL,received TEXT NOT NULL,state TEXT NOT NULL,urgency TEXT NOT NULL,record TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS alerts(id TEXT PRIMARY KEY,incident_id TEXT UNIQUE NOT NULL,created TEXT NOT NULL,category TEXT NOT NULL,urgency TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,incident_id TEXT NOT NULL,action TEXT NOT NULL,created TEXT NOT NULL);""")
    @contextmanager
    def open(self):
        db=sqlite3.connect(self.path,timeout=5);db.row_factory=sqlite3.Row
        try:
            with db:yield db
        finally:db.close()
    def submit(self,d):
        validate(d);payload=canonical(d);digest=hashlib.sha256(payload.encode()).hexdigest()
        with self.open() as db:
            id=str(uuid.uuid4());timestamp=now()
            cur=db.execute("INSERT OR IGNORE INTO incidents VALUES (?,?,?,?,?,?)",(id,digest,timestamp,"pending_review",d["urgency"],payload))
            if cur.rowcount:
                db.execute("INSERT INTO audit(incident_id,action,created) VALUES (?,?,?)",(id,"received",timestamp))
            row=db.execute("SELECT id,state FROM incidents WHERE digest=?",(digest,)).fetchone()
            return {"receipt":row["id"],"state":row["state"],"duplicate":not bool(cur.rowcount)}
    def list(self):
        with self.open() as db:
            return [dict(id=x["id"],received=x["received"],state=x["state"],record=json.loads(x["record"])) for x in db.execute("SELECT * FROM incidents ORDER BY CASE urgency WHEN 'urgent' THEN 0 ELSE 1 END,received DESC LIMIT 100")]
    def review(self,id,action,category=None):
        with self.open() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM incidents WHERE id=?",(id,)).fetchone()
            if not row:raise LookupError()
            d=json.loads(row["record"]);ts=now()
            if action in {"accept_for_review","reject"}:
                if row["state"]!="pending_review":raise ValueError()
                state="editorial_review" if action=="accept_for_review" else "rejected"
                db.execute("UPDATE incidents SET state=? WHERE id=?",(state,id))
            elif action=="approve_alert":
                if row["state"]!="editorial_review" or category not in d["categories"]:raise ValueError()
                # No title, source, location, date, narrative or incident ID in the stakeholder feed.
                db.execute("INSERT OR IGNORE INTO alerts VALUES (?,?,?,?,?)",(str(uuid.uuid4()),id,ts,category,d["urgency"]))
                state="alert_approved";db.execute("UPDATE incidents SET state=? WHERE id=?",(state,id))
            else:raise ValueError()
            db.execute("INSERT INTO audit(incident_id,action,created) VALUES (?,?,?)",(id,action,ts))
            return {"state":state}
    def alerts(self):
        with self.open() as db:
            return [dict(r,synthetic=True,verification="unverified") for r in db.execute("SELECT id,created,category,urgency FROM alerts ORDER BY created DESC LIMIT 100")]
    def summary(self):
        with self.open() as db:
            states={};categories={};urgent=0;total=0
            for x in db.execute("SELECT state,urgency,record FROM incidents"):
                total+=1
                states[x["state"]]=states.get(x["state"],0)+1
                if x["state"]=="pending_review" and x["urgency"]=="urgent":urgent+=1
                if x["state"]!="rejected":
                    for code in json.loads(x["record"])["categories"]:categories[code]=categories.get(code,0)+1
            return {"synthetic":True,"verification":"unverified","scope":"Submitted records, not verified incidents or unique victims; categories can overlap","records":total,"urgent_pending":urgent,"states":states,"categories":categories}
    def stage(self):
        """A private Congo Evidence *review queue*, never a publishing schema."""
        return [{"candidate_id":x["id"],"source_type":"safe_report_testimony","verification":"unverified",
                 "publication_eligible":False,"synthetic":True,"editorial_state":x["state"],"reported_incident":x["record"]} for x in self.list() if x["state"] in {"editorial_review","alert_approved"}]

class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,store,tokens,origin=None):
        if any(not isinstance(t,str) or len(t)<32 or not re.fullmatch(r"[A-Za-z0-9_-]+",t) for t in tokens.values()) or len(set(tokens.values()))!=3 or set(tokens)!={"submit","review","stakeholder"}:raise ValueError("Three distinct high-entropy bearer tokens required")
        self.store=store;self.tokens=tokens
        super().__init__(address,Handler)
        self.origin=origin or f"http://127.0.0.1:{self.server_port}"
        self.host=urlsplit(self.origin).netloc
    def handle_error(self,*args):pass

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup();self.connection.settimeout(10)
    def log_message(self,*args):pass
    def response(self,code,data,mime="application/json; charset=utf-8"):
        raw=data if isinstance(data,bytes) else canonical(data).encode("utf-8")
        self.send_response(code)
        for k,v in {"Content-Type":mime,"Content-Length":str(len(raw)),"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'","Permissions-Policy":"camera=(), microphone=(), geolocation=()"}.items():self.send_header(k,v)
        self.end_headers()
        try:self.wfile.write(raw)
        except OSError:pass
    def check(self):
        if self.headers.get_all("Host")!=[self.server.host] or self.headers.get("Sec-Fetch-Site")=="cross-site":self.response(403,{"error":"request_rejected"});return False
        return True
    def authorized(self,role):
        a=self.headers.get_all("Authorization",[])
        return len(a)==1 and a[0].isascii() and hmac.compare_digest(a[0],"Bearer "+self.server.tokens[role])
    def auth(self,role):
        if not self.authorized(role):self.response(403,{"error":"forbidden"});return False
        return True
    def do_GET(self):
        if not self.check():return
        if self.path in ("/","/portal.js","/portal.css"):
            name={"/":"index.html","/portal.js":"portal.js","/portal.css":"portal.css"}[self.path]
            mime={"/":"text/html; charset=utf-8","/portal.js":"text/javascript; charset=utf-8","/portal.css":"text/css; charset=utf-8"}[self.path]
            return self.response(200,(ROOT/name).read_bytes(),mime)
        handlers={"/api/incidents":("review",self.server.store.list),"/api/alerts":("stakeholder",self.server.store.alerts),"/api/congo-evidence/staging":("review",self.server.store.stage)}
        if self.path=="/api/summary":
            if self.auth("review"):self.response(200,self.server.store.summary())
            return
        if self.path not in handlers:return self.response(404,{"error":"not_found"})
        role,fn=handlers[self.path]
        if self.auth(role):self.response(200,{"items":fn()})
    def do_POST(self):
        if not self.check():return
        if self.headers.get_all("Origin") not in (None,[self.server.origin]) or self.headers.get_all("Content-Type")!=["application/json"] or self.headers.get("Transfer-Encoding"):
            return self.response(403,{"error":"request_rejected"})
        role="submit" if self.path=="/api/incidents" else "review" if self.path=="/api/review" else None
        if not role:return self.response(404,{"error":"not_found"})
        if not self.auth(role):return
        lengths=self.headers.get_all("Content-Length",[])
        if len(lengths)!=1 or not re.fullmatch(r"[0-9]{1,5}",lengths[0]) or not 0<int(lengths[0])<=LIMIT:return self.response(413,{"error":"invalid_size"})
        try:
            d=json.loads(self.rfile.read(int(lengths[0])))
            if role=="submit":result=self.server.store.submit(d)
            else:
                if not isinstance(d,dict) or set(d)!={"id","action","category","confirmed"} or d["confirmed"] is not True:raise ValueError()
                if not isinstance(d["id"],str) or str(uuid.UUID(d["id"]))!=d["id"]:raise ValueError()
                result=self.server.store.review(d["id"],d["action"],d["category"])
            self.response(200,result)
        except LookupError:self.response(404,{"error":"not_found"})
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):self.response(400,{"error":"invalid_record_or_transition"})
        except Exception:self.response(500,{"error":"intake_failed"})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=pathlib.Path,required=True)
    p.add_argument("--port",type=int,default=8870)
    p.add_argument("--tls-cert",type=pathlib.Path);p.add_argument("--tls-key",type=pathlib.Path)
    p.add_argument("--origin",help="Explicit HTTPS origin, only for a reviewed TLS deployment")
    a=p.parse_args()
    source={role:os.environ.get("SAFEREPORT_"+role.upper()+"_TOKEN","") for role in ("submit","review","stakeholder")}
    if bool(a.tls_cert)!=bool(a.tls_key) or bool(a.origin)!=bool(a.tls_cert):p.error("TLS certificate, key and origin must be configured together")
    if a.origin and (urlsplit(a.origin).scheme!="https" or urlsplit(a.origin).path or urlsplit(a.origin).query or urlsplit(a.origin).fragment):p.error("Use an exact HTTPS origin")
    os.umask(0o077)
    with Server(("127.0.0.1",a.port),Store(a.db),source,a.origin) as s:
        if a.tls_cert:
            context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(a.tls_cert,a.tls_key);s.socket=context.wrap_socket(s.socket,server_side=True)
        print("Synthetic intake: "+s.origin,flush=True)
        s.serve_forever()
if __name__=="__main__":main()
