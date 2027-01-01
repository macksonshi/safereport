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
SCHEMA="org.vijanaafrica.safereport.incident.v2"
CATEGORIES={"forced_displacement","child_labor","forced_labor","sexual_violence","physical_violence","armed_conflict","smuggling","mining_abuse","property_seizure","humanitarian_need","human_trafficking","abduction","intimidation","hazardous_mining","environmental_harm","other"}
SENSITIVE={"child_labor","sexual_violence","forced_labor","physical_violence","armed_conflict","human_trafficking","abduction","intimidation","hazardous_mining"}
FIELDS={"title","narrative","date","location","affected","actors","needs"}
DATA_FIELDS=FIELDS-{"title","narrative"}
ATTR={"firsthand":"witness","secondhand":"secondhand","document":"document","mixed":"mixed","unclear":"unspecified"}
KEYS=FIELDS|{"evidence","field_evidence","category_evidence","schema","synthetic","status","requires_editorial_review","source_type","urgency","categories","language","safeguarding_review_required"}
CUES={'forced_displacement': 'forcibly displaced|forced displacement|forced to (?:leave|flee)|déplacement forcé|chassés de|kuhamishwa kwa lazima|walilazimishwa kuondoka', 'child_labor': 'child labou?r|children.{0,40}(?:work|working).{0,30}(?:mine|mining)|travail des enfants|enfants.{0,35}travaill.{0,30}mine|ajira ya watoto|watoto.{0,40}migodi', 'forced_labor': 'forced labou?r|forced to work|travail forcé|kazi ya kulazimishwa|walilazimishwa kufanya kazi', 'sexual_violence': 'sexual violence|sexual assault|\\brape[d]?\\b|violences? sexuelles?|\\bviol(?:ée?s?|s)?\\b|ubakaji|ukatili wa kingono', 'physical_violence': 'physical violence|beaten|assaulted|torture|violences? physiques?|frappé|torturé|kupigwa|mateso', 'armed_conflict': 'armed conflict|armed group|conflit armé|groupe armé|migogoro ya silaha|kundi lenye silaha', 'smuggling': 'smuggl(?:ing|ed)|contrebande|transport(?:és?|ées?)? clandestinement|clandestinement|magendo', 'mining_abuse': 'mining abuse|abus miniers|ukiukaji.{0,30}migodi|(?:child labou?r|children.{0,20}work(?:ing)?|forced labou?r|forced to work|violence|abuse|enfants.{0,20}travaill|travail forcé|watoto.{0,20}kazi).{0,65}(?:mine|mining|site minier|mgodi|migodi)|(?:mine|mining|site minier|mgodi|migodi).{0,65}(?:child labou?r|forced labou?r|violence|abuse|travail forcé|ajira ya watoto)', 'property_seizure': 'confiscat|seizure of belongings|biens saisis|mali.{0,20}kunyang', 'human_trafficking': 'human trafficking|traite des personnes|usafirishaji haramu wa watu', 'abduction': 'abduct|kidnap|enlèvement|enlevé|utekaji nyara', 'intimidation': 'intimidat|threaten|menace|vitisho', 'hazardous_mining': 'hazardous mining|unsafe mine|conditions minières dangereuses|hali hatari za uchimbaji', 'environmental_harm': "environmental harm|water pollution|pollution de l['’]eau|uchafuzi wa maji", 'humanitarian_need': "humanitarian assistance|humanitarian aid|aide humanitaire|msaada wa kibinadamu|msaada wa (?:chakula|matibabu|ulinzi|makazi)|(?:food|medical care|shelter|protection) (?:assistance|aid)|besoin(?:s)? (?:de nourriture|d[’']aide)"}
LIMIT=65536
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def validate(d):
    if not isinstance(d,dict) or set(d)!=KEYS or d["schema"]!=SCHEMA or d["synthetic"] is not True or d["status"]!="unverified" or d["requires_editorial_review"] is not True:raise ValueError()
    if d["source_type"] not in ("witness","secondhand","document","mixed","unspecified") or d["urgency"] not in ("urgent","routine","unspecified") or d["language"] not in ("en","fr","sw","mixed","unspecified"):raise ValueError()
    cats=d["categories"]
    if not isinstance(cats,list) or not cats or any(not isinstance(c,str) or c not in CATEGORIES for c in cats) or len(set(cats))!=len(cats):raise ValueError()
    if d["safeguarding_review_required"] is not bool(set(cats)&SENSITIVE):raise ValueError()
    for field in FIELDS:
        v=d[field]
        if v is None and field not in {"title","narrative"}:continue
        if not isinstance(v,str) or not v.strip() or len(v)>(6500 if field=="narrative" else 400):raise ValueError()
        # Defense-in-depth, not a privacy guarantee; reject explicit email or handles and coordinates.
        if re.search(r'[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}|(?<!\w)@[\w.]{2,}|[+-]?\d{1,2}\.\d{3,}\s*,\s*[+-]?\d{1,3}\.\d{3,}',v):raise ValueError()
    if d["title"] not in {"Reported incident","Incident signalé","Tukio lililoripotiwa"}:raise ValueError()
    evidence=d["evidence"]
    if not isinstance(evidence,list) or not 1<=len(evidence)<=120:raise ValueError()
    ids={};last=0
    for claim in evidence:
        if not isinstance(claim,dict) or set(claim)!={"id","text","attribution"} or not isinstance(claim["id"],str) or not re.fullmatch(r"E[1-9][0-9]{0,4}",claim["id"]):raise ValueError()
        n=int(claim["id"][1:])
        if n<=last or not isinstance(claim["text"],str) or not claim["text"].strip() or claim["text"]!=claim["text"].strip() or claim["attribution"] not in ATTR:raise ValueError()
        last=n;ids[claim["id"]]=claim["text"]
    if d["narrative"]!="\n\n".join(ids.values()):raise ValueError()
    types={ATTR[c["attribution"]] for c in evidence}
    if d["source_type"]!=(next(iter(types)) if len(types)==1 else "mixed"):raise ValueError()
    if not isinstance(d["field_evidence"],dict) or set(d["field_evidence"])!=DATA_FIELDS:raise ValueError()
    if not isinstance(d["category_evidence"],dict) or set(d["category_evidence"])!=set(cats):raise ValueError()
    for f in DATA_FIELDS:
        links=d["field_evidence"][f];value=d[f]
        if not isinstance(links,list) or any(not isinstance(i,str) or i not in ids for i in links) or len(set(links))!=len(links):raise ValueError()
        if value is None:
            if links:raise ValueError()
            continue
        expected=set()
        for part in value.split("; "):
            matches={i for i,text in ids.items() if part and part in text}
            if not matches:raise ValueError()
            expected|=matches
        if set(links)!=expected:raise ValueError()
    for cat in cats:
        links=d["category_evidence"][cat]
        expected=[i for i,t in ids.items() if cat=="other" or re.search(CUES[cat],t,re.I)]
        if not expected or links!=expected:raise ValueError()
    # Additional structured phone patterns; not a complete privacy scan.
    if re.search(r"(?<!\w)\+\d(?:[ .()-]*\d){7,14}(?!\d)",d["narrative"]):raise ValueError()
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
            CREATE TABLE IF NOT EXISTS alerts_v2(id TEXT PRIMARY KEY,incident_id TEXT NOT NULL,created TEXT NOT NULL,category TEXT NOT NULL,urgency TEXT NOT NULL,recipient TEXT NOT NULL,revoked INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS duplicate_candidates(id TEXT NOT NULL,other_id TEXT NOT NULL,score REAL NOT NULL,resolution TEXT NOT NULL DEFAULT 'pending',PRIMARY KEY(id,other_id));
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
                # Candidate similarity only; no automatic incident merge or evidence deletion.
                tokens=lambda r:set(re.findall(r"\w+",r["narrative"].casefold()))
                a=tokens(d)
                if len(a)>=8:
                    for existing in db.execute("SELECT id,record FROM incidents WHERE id!=? AND state NOT IN ('rejected','duplicate') ORDER BY received DESC LIMIT 1000",(id,)):
                        r=json.loads(existing["record"])
                        if r.get("schema")!=SCHEMA or not set(r["categories"])&set(d["categories"]):continue
                        b=tokens(r);score=len(a&b)/max(1,len(a|b))
                        if score>=0.65:
                            db.execute("INSERT OR IGNORE INTO duplicate_candidates(id,other_id,score) VALUES (?,?,?)",(id,existing["id"],round(score,3)))
                db.execute("INSERT INTO audit(incident_id,action,created) VALUES (?,?,?)",(id,"received",timestamp))
            row=db.execute("SELECT id,state FROM incidents WHERE digest=?",(digest,)).fetchone()
            return {"receipt":row["id"],"state":row["state"],"duplicate":not bool(cur.rowcount)}
    def list(self):
        with self.open() as db:
            return [dict(id=x["id"],received=x["received"],state=x["state"],record=json.loads(x["record"])) for x in db.execute("SELECT * FROM incidents ORDER BY CASE urgency WHEN 'urgent' THEN 0 ELSE 1 END,received DESC LIMIT 100")]
    def duplicates(self):
        with self.open() as db:return [dict(r) for r in db.execute("SELECT * FROM duplicate_candidates ORDER BY score DESC LIMIT 100")]
    def review(self,id,action,category=None,recipient=None,other=None):
        with self.open() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM incidents WHERE id=?",(id,)).fetchone()
            if not row:raise LookupError()
            d=json.loads(row["record"]);ts=now()
            if d.get("schema")!=SCHEMA:raise ValueError()
            state=row["state"]
            if action=="accept_for_review":
                if state!="pending_review":raise ValueError()
                state="editorial_review"
            elif action in {"reject","request_correction"}:
                if state not in ("pending_review","editorial_review","editorial_checked"):raise ValueError()
                state="rejected" if action=="reject" else "correction_requested"
            elif action=="editorial_check":
                if state!="editorial_review":raise ValueError()
                validate(d)
                state="editorial_checked"
            elif action in {"distinct","duplicate"}:
                if state not in {"pending_review","editorial_review","editorial_checked"}:raise ValueError()
                if not db.execute("UPDATE duplicate_candidates SET resolution=? WHERE id=? AND other_id=? AND resolution='pending'",(action,id,other)).rowcount:raise ValueError()
                if action=="duplicate":state="duplicate"
            elif action=="approve_alert":
                if state not in {"editorial_checked","alert_approved"} or category not in d["categories"] or not recipient:raise ValueError()
                if db.execute("SELECT 1 FROM duplicate_candidates WHERE id=? AND resolution='pending'",(id,)).fetchone():raise ValueError()
                if db.execute("SELECT 1 FROM alerts_v2 WHERE incident_id=? AND recipient=? AND category=? AND revoked=0",(id,recipient,category)).fetchone():raise ValueError()
                db.execute("INSERT INTO alerts_v2 VALUES (?,?,?,?,?,?,0)",(str(uuid.uuid4()),id,ts,category,d["urgency"],recipient))
                state="alert_approved"
            elif action=="revoke_alert":
                if state!="alert_approved" or not other:raise ValueError()
                if not db.execute("UPDATE alerts_v2 SET revoked=1 WHERE id=? AND incident_id=? AND revoked=0",(other,id)).rowcount:raise ValueError()
                if not db.execute("SELECT 1 FROM alerts_v2 WHERE incident_id=? AND revoked=0",(id,)).fetchone():state="editorial_checked"
            else:raise ValueError()
            db.execute("UPDATE incidents SET state=? WHERE id=?",(state,id))
            db.execute("INSERT INTO audit(incident_id,action,created) VALUES (?,?,?)",(id,action,ts))
            return {"state":state}
    def alerts(self,recipient):
        with self.open() as db:
            return [dict(r,synthetic=True,verification="unverified") for r in db.execute("SELECT id,created,category,urgency FROM alerts_v2 WHERE recipient=? AND revoked=0 ORDER BY created DESC LIMIT 100",(recipient,))]
    def alert_admin(self):
        with self.open() as db:return [dict(r) for r in db.execute("SELECT * FROM alerts_v2 ORDER BY created DESC LIMIT 100")]
    def summary(self):
        with self.open() as db:
            states={};categories={};urgent=0;total=0
            for x in db.execute("SELECT state,urgency,record FROM incidents"):
                total+=1
                states[x["state"]]=states.get(x["state"],0)+1
                if x["state"]=="pending_review" and x["urgency"]=="urgent":urgent+=1
                if x["state"] not in {"rejected","duplicate"}:
                    for code in json.loads(x["record"])["categories"]:categories[code]=categories.get(code,0)+1
            return {"synthetic":True,"verification":"unverified","scope":"Submitted records, not verified incidents or unique victims; categories can overlap","records":total,"urgent_pending":urgent,"states":states,"categories":categories}
    def stage(self):
        """A private Congo Evidence *review queue*, never a publishing schema."""
        with self.open() as db:
            rows=db.execute("""SELECT i.* FROM incidents i WHERE i.state IN ('editorial_checked','alert_approved')
                AND NOT EXISTS(SELECT 1 FROM duplicate_candidates c WHERE c.id=i.id AND c.resolution='pending')
                ORDER BY received DESC LIMIT 100""")
            return [{"candidate_id":x["id"],"source_type":"safe_report_testimony","verification":"unverified",
                "publication_eligible":False,"synthetic":True,"editorial_state":x["state"],"reported_incident":r}
                for x in rows if (r:=json.loads(x["record"])).get("schema")==SCHEMA]


class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,store,tokens,origin=None):
        if any(not isinstance(t,str) or len(t)<32 or not re.fullmatch(r"[A-Za-z0-9_-]+",t) for t in tokens.values()) or len(set(tokens.values()))!=len(tokens) or not {"submit","review","stakeholder"}<=set(tokens) or any(k not in {"submit","review","stakeholder","stakeholder_safeguarding","stakeholder_monitoring"} for k in tokens):raise ValueError("Distinct high-entropy bearer tokens required")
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
        handlers={"/api/incidents":("review",self.server.store.list),"/api/duplicates":("review",self.server.store.duplicates),"/api/alert-admin":("review",self.server.store.alert_admin),"/api/congo-evidence/staging":("review",self.server.store.stage)}
        if self.path=="/api/alerts":
            group=next((g for g in self.server.tokens if g.startswith("stakeholder") and self.authorized(g)),None)
            return self.response(200,{"items":self.server.store.alerts(group)}) if group else self.response(403,{"error":"forbidden"})
        if self.path=="/api/alert-groups":
            if self.auth("review"):self.response(200,{"items":[g for g in self.server.tokens if g.startswith("stakeholder")]})
            return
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
                if not isinstance(d,dict) or set(d)!={"id","action","category","confirmed","recipient","other"} or d["confirmed"] is not True:raise ValueError()
                if not isinstance(d["id"],str) or str(uuid.UUID(d["id"]))!=d["id"]:raise ValueError()
                if d["recipient"] is not None and (not isinstance(d["recipient"],str) or not d["recipient"].startswith("stakeholder") or d["recipient"] not in self.server.tokens):raise ValueError()
                result=self.server.store.review(d["id"],d["action"],d["category"],d["recipient"],d["other"])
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
    for group in ("stakeholder_safeguarding","stakeholder_monitoring"):
        token=os.environ.get("SAFEREPORT_"+group.upper()+"_TOKEN")
        if token:source[group]=token
    if bool(a.tls_cert)!=bool(a.tls_key) or bool(a.origin)!=bool(a.tls_cert):p.error("TLS certificate, key and origin must be configured together")
    if a.origin and (urlsplit(a.origin).scheme!="https" or urlsplit(a.origin).path or urlsplit(a.origin).query or urlsplit(a.origin).fragment):p.error("Use an exact HTTPS origin")
    os.umask(0o077)
    with Server(("127.0.0.1",a.port),Store(a.db),source,a.origin) as s:
        if a.tls_cert:
            context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(a.tls_cert,a.tls_key);s.socket=context.wrap_socket(s.socket,server_side=True)
        print("Synthetic intake: "+s.origin,flush=True)
        s.serve_forever()
if __name__=="__main__":main()
