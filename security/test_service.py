"""Automated service-boundary tests using injected synthetic inference, not real weights."""
import hashlib
import http.client
import json
import pathlib
import sys
import tempfile
import threading
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/"advanced"))
from server import Server, MAX_BODY
from local_ner import InputLimit, verify

class SyntheticModel:
    def infer(self, text):
        if text == "FAIL":
            raise RuntimeError("must not expose this")
        if text == "LIMIT":
            raise InputLimit()
        return {"findings": [], "inference_ms": 1}

class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = Server(0, SyntheticModel())
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            conn.request(method, path, body, headers or {})
            r = conn.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            conn.close()
    def post(self, text, **overrides):
        headers = {"Origin":self.server.origin, "Content-Type":"application/json", "X-SafeReport":"1"}
        headers.update(overrides)
        return self.request("POST", "/api/ner", json.dumps({"text":text}), headers)
    def test_ready_and_headers(self):
        status, headers, body = self.request("GET","/api/status")
        self.assertEqual(status,200)
        self.assertTrue(json.loads(body)["ready"])
        self.assertEqual(headers["Cache-Control"],"no-store")
        self.assertIn("frame-ancestors 'none'",headers["Content-Security-Policy"])
        self.assertNotIn("Access-Control-Allow-Origin",headers)
    def test_rebinding_host(self):
        self.assertEqual(self.request("GET","/api/status",headers={"Host":"attacker.invalid"})[0],403)
    def test_cross_origin_and_missing_csrf_header(self):
        self.assertEqual(self.post("example",Origin="https://attacker.invalid")[0],403)
        self.assertEqual(self.request("POST","/api/ner",'{}',{"Origin":self.server.origin,"Content-Type":"application/json"})[0],403)
        self.assertNotEqual(self.request("OPTIONS","/api/ner")[0],200)
    def test_files_allowlist(self):
        for path in ["/.git/config","/advanced/local_ner.py","/../README.md","/src/","/api/ner","/%2e%2e/README.md"]:
            self.assertEqual(self.request("GET",path)[0],404,path)
    def test_inference_errors(self):
        self.assertEqual(self.post("fictional")[0],200)
        status,_,body=self.post("FAIL")
        self.assertEqual(status,500)
        self.assertNotIn(b"must not expose",body)
        self.assertEqual(self.post("LIMIT")[0],413)
        self.assertEqual(self.post("a"*8001)[0],413)
        self.assertEqual(self.post("a"*MAX_BODY)[0],413)
        self.assertEqual(self.post("fictional",**{"Content-Type":"text/plain"})[0],415)
    def test_model_unavailable(self):
        model=self.server.model
        try:
            self.server.model=None
            self.assertFalse(json.loads(self.request("GET","/api/status")[2])["ready"])
            self.assertEqual(self.post("fictional")[0],503)
        finally:
            self.server.model=model
    def test_writer_endpoint(self):
        class Writer:
            available=True
            def draft(self,text,language):
                if text=="FAIL":raise RuntimeError("private failure")
                return "Fictional reviewed draft."
        original=self.server.writer
        headers={"Origin":self.server.origin,"Content-Type":"application/json","X-SafeReport":"1"}
        def call(text,language="en",**extra):
            return self.request("POST","/api/draft",json.dumps(dict(text=text,language=language,**extra)),headers)
        try:
            self.assertEqual(call("Test")[0],503)
            self.server.writer=Writer()
            self.assertTrue(json.loads(self.request("GET","/api/status")[2])["writer_available"])
            status,_,body=call("Test");self.assertEqual(status,200)
            self.assertEqual(json.loads(body)["draft"],"Fictional reviewed draft.")
            self.assertEqual(call("Test","xx")[0],400)
            self.assertEqual(call("Test",original_text="not permitted")[0],400)
            status,_,body=call("FAIL");self.assertEqual(status,500);self.assertNotIn(b"private failure",body)
        finally:self.server.writer=original
    def test_model_integrity(self):
        with tempfile.TemporaryDirectory() as folder:
            root=pathlib.Path(folder)/"model";root.mkdir()
            file=root/"weights.safetensors";file.write_bytes(b"synthetic")
            manifest=root.parent/"manifest.json"
            manifest.write_text(json.dumps({file.name:hashlib.sha256(b"synthetic").hexdigest()}))
            verify(root,manifest)
            file.write_bytes(b"changed")
            with self.assertRaises(ValueError):verify(root,manifest)

if __name__ == "__main__":
    unittest.main()
