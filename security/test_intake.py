import http.client
import json
import pathlib
import sys
import tempfile
import threading
import unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"intake"))
from server import Store,Server,SCHEMA
def sample():
    return dict(schema=SCHEMA,synthetic=True,status="unverified",requires_editorial_review=True,source_type="secondhand",urgency="urgent",categories=["child_labor","mining_abuse"],language="en",safeguarding_review_required=True,title="Fictional child labor allegation",narrative="Residents reported possible child labor at a fictional mining site.",date=None,location=None,affected=None,actors=None,needs=None)
class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(pathlib.Path(self.tmp.name)/"private.sqlite")
        self.tokens={k:k+"_"+("a"*40) for k in ("submit","review","stakeholder")}
        self.s=Server(("127.0.0.1",0),self.store,self.tokens)
        self.thread=threading.Thread(target=self.s.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):
        self.s.shutdown();self.s.server_close();self.thread.join();self.tmp.cleanup()
    def req(self,path,role=None,data=None,headers=None):
        h={};h.update(headers or {})
        if role:h["Authorization"]="Bearer "+self.tokens[role]
        if data is not None:h["Content-Type"]="application/json"
        c=http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=5)
        try:
            c.request("POST" if data is not None else "GET",path,json.dumps(data) if data is not None else None,h)
            r=c.getresponse();return r.status,json.loads(r.read())
        finally:c.close()
    def test_full_flow_no_publication(self):
        status,receipt=self.req("/api/incidents","submit",sample());self.assertEqual(status,200)
        self.assertEqual(receipt["state"],"pending_review");self.assertFalse(receipt["duplicate"])
        self.assertEqual(self.req("/api/incidents","submit",sample())[1]["receipt"],receipt["receipt"])
        self.assertEqual(self.req("/api/incidents","submit")[0],403)
        self.assertEqual(self.req("/api/alerts","stakeholder")[1]["items"],[])
        action=dict(id=receipt["receipt"],action="approve_alert",category="child_labor",confirmed=True)
        self.assertEqual(self.req("/api/review","review",action)[0],400)
        self.assertEqual(self.req("/api/review","review",dict(action,action="accept_for_review",category=None))[0],200)
        self.assertEqual(self.req("/api/review","submit",action)[0],403)
        self.assertEqual(self.req("/api/review","review",dict(action,confirmed=False))[0],400)
        self.assertEqual(self.req("/api/review","review",dict(action,category="smuggling"))[0],400)
        self.assertEqual(self.req("/api/review","review",action)[0],200)
        alerts=self.req("/api/alerts","stakeholder")[1]["items"];self.assertEqual(len(alerts),1)
        self.assertEqual(set(alerts[0]),{"id","created","category","urgency","synthetic","verification"})
        self.assertNotEqual(alerts[0]["id"],receipt["receipt"])
        stage=self.req("/api/congo-evidence/staging","review")[1]["items"][0]
        self.assertFalse(stage["publication_eligible"]);self.assertTrue(stage["synthetic"])
        summary=self.req("/api/summary","review")[1];self.assertEqual(summary["records"],1);self.assertEqual(summary["categories"]["child_labor"],1);self.assertEqual(summary["urgent_pending"],0);self.assertEqual(self.req("/api/summary","stakeholder")[0],403)
        self.assertEqual(self.req("/api/congo-evidence/staging","stakeholder")[0],403)
        self.assertEqual(self.req("/api/review","review",action)[0],400)
    def test_rejects_nonfiction_and_direct_contact(self):
        for changes in [dict(synthetic=False),dict(source_type="unknown"),dict(narrative="demo@example.invalid"),dict(categories=["madeup"]),dict(safeguarding_review_required=False),dict(original_text="private")]:
            self.assertEqual(self.req("/api/incidents","submit",dict(sample(),**changes))[0],400,changes)
        self.assertEqual(self.req("/api/incidents","review",sample())[0],403)
    def test_cross_origin_host_and_access(self):
        self.assertEqual(self.req("/api/incidents","submit",sample(),{"Origin":"https://untrusted.invalid"})[0],403)
        self.assertEqual(self.req("/api/incidents","submit",sample(),{"Host":"untrusted.invalid"})[0],403)
        self.assertEqual(self.req("/api/incidents")[0],403)
        self.assertEqual(self.req("/api/alerts","review")[0],403)
        self.assertEqual(self.req("/private.sqlite")[0],404)
    def test_reject_not_forwarded(self):
        _,r=self.req("/api/incidents","submit",sample())
        self.assertEqual(self.req("/api/review","review",dict(id=r["receipt"],action="reject",category=None,confirmed=True))[0],200)
        self.assertEqual(self.req("/api/congo-evidence/staging","review")[1]["items"],[])
        self.assertEqual(self.req("/api/alerts","stakeholder")[1]["items"],[])
if __name__=="__main__":unittest.main()
