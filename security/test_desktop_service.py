"""Verify private desktop endpoint session and child lifetime, without model weights."""
import http.client
import json
import pathlib
import subprocess
import sys
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class DesktopServiceTests(unittest.TestCase):
    def test_private_handshake_and_parent_close(self):
        with subprocess.Popen([sys.executable,str(ROOT/"advanced/server.py"),"--desktop","--standard-only","--port","0"],
               stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True) as p:
            try:
                line=p.stdout.readline()
                self.assertTrue(line.startswith("SAFEREPORT_READY "))
                data=json.loads(line.removeprefix("SAFEREPORT_READY "))
                self.assertFalse(data["ready"])
                self.assertGreater(data["port"],0)
                token=data["session"]
                self.assertGreaterEqual(len(token),40)
                def request(headers):
                    c=http.client.HTTPConnection("127.0.0.1",data["port"],timeout=3)
                    try:
                        c.request("GET","/api/status",headers=headers)
                        r=c.getresponse();return r.status,r.read()
                    finally:c.close()
                self.assertEqual(request({})[0],403)
                self.assertEqual(request({"X-SafeReport-Session":"bad"})[0],403)
                status,body=request({"X-SafeReport-Session":token})
                self.assertEqual(status,200)
                self.assertEqual(json.loads(body)["ready"],False)
                c=http.client.HTTPConnection("127.0.0.1",data["port"],timeout=3)
                c.request("POST","/api/ner",'{"text":"fictional"}',{"Origin":f'http://127.0.0.1:{data["port"]}',"X-SafeReport":"1","Content-Type":"application/json"})
                r=c.getresponse();self.assertEqual(r.status,403);r.read();c.close()
                p.stdin.close()
                self.assertEqual(p.wait(timeout=5),0)
            finally:
                if p.poll() is None:p.kill();p.wait()
if __name__=="__main__":unittest.main()
