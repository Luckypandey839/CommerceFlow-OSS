import concurrent.futures
import hashlib
import json
import re
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from commerceflow.modules.verification import VerificationService
from commerceflow.server import create_server

class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.sqlite"
        self.service = VerificationService(self.path)

    def test_issue_and_persist_without_raw_codes(self):
        batch = self.service.issue("Demo", "LOT-1", 8)
        codes = batch["codes"]
        self.assertEqual(len(set(codes)), 8)
        for code in codes:
            self.assertRegex(code, r"^[0-9A-F]{8}(-[0-9A-F]{8}){3}$")
        with sqlite3.connect(self.path) as db:
            rows = {r[0] for r in db.execute("SELECT digest FROM codes")}
        self.assertEqual(rows, {hashlib.sha256(c.replace("-","").encode()).hexdigest() for c in codes})
        self.assertEqual(VerificationService(self.path).summary()["issued"],8)

    def test_first_repeat_and_summary(self):
        code = self.service.issue("Demo", "LOT-1", 2)["codes"][0]
        self.assertEqual(self.service.verify(code.lower().replace("-",""))["status"],"first_check")
        result = self.service.verify(code)
        self.assertEqual(result["status"],"repeat_check")
        self.assertEqual(result["checks"],2)
        self.assertEqual(result["reference"],"LOT-1")
        summary = self.service.summary()
        self.assertEqual((summary["issued"],summary["checked"],summary["checks"]),(2,1,2))

    def test_unknown_and_bad_input(self):
        self.assertEqual(self.service.verify("0"*32),{"status":"not_found"})
        for value in (None, [], "bad", "G"*32):
            with self.assertRaises(ValueError):
                self.service.verify(value)
        for qty in (0, 501, True, "2", 1.5):
            with self.assertRaises(ValueError):
                self.service.issue("Demo","LOT-1",qty)
        with self.assertRaises(ValueError):
            self.service.issue(" ","LOT-1",1)
        self.assertEqual(self.service.summary()["issued"],0)

    def test_concurrent_verification_one_first(self):
        code = self.service.issue("Demo","LOT-2",1)["codes"][0]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(self.service.verify,[code]*12))
        self.assertEqual(sum(r["status"]=="first_check" for r in results),1)
        self.assertEqual(sorted(r["checks"] for r in results), list(range(1,13)))

    def test_summary_batches(self):
        self.service.issue("Product A","A",2)
        b = self.service.issue("Product B","B",1)
        self.service.verify(b["codes"][0])
        rows = self.service.summary()["batches"]
        self.assertEqual([r["reference"] for r in rows],["B","A"])
        self.assertEqual([r["checked"] for r in rows],[1,0])

class HttpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.token = "test-only-token-" + "x"*32
        self.server = create_server("127.0.0.1",0,Path(self.temp.name)/"http.sqlite",self.token)
        self.thread = threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.shutdown)
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def shutdown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def request(self,path,data=None,token=None,raw=None):
        headers = {}
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        if data is not None or raw is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base+path,data=raw if raw is not None else (json.dumps(data).encode() if data is not None else None),headers=headers)
        try:
            response = urllib.request.urlopen(req,timeout=5)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            body = response.read()
            return response.status, response.headers, body

    def test_public_and_assets(self):
        for path in ("/","/styles.css","/app.js","/api/v1/health"):
            status, headers, body = self.request(path)
            self.assertEqual(status,200)
            self.assertTrue(body)
            self.assertEqual(headers["Cache-Control"],"no-store")
        self.assertEqual(self.request("/missing")[0],404)

    def test_admin_auth_and_flow(self):
        path = "/api/v1/admin/batches"
        payload = {"product":"Sample","reference":"TEST-001","quantity":2}
        self.assertEqual(self.request(path,payload)[0],401)
        self.assertEqual(self.request(path,payload,"wrong")[0],401)
        self.assertEqual(self.request("/api/v1/admin/summary")[0],401)
        status, _, body = self.request(path,payload,self.token)
        self.assertEqual(status,201)
        code = json.loads(body)["codes"][0]
        for expected in ("first_check","repeat_check"):
            status,_,body = self.request("/api/v1/verify",{"code":code})
            self.assertEqual(status,200)
            self.assertEqual(json.loads(body)["status"],expected)
        status,_,body = self.request("/api/v1/admin/summary",token=self.token)
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)["checks"],2)
        self.assertNotIn(code.encode(),body)

    def test_invalid_json_and_payload(self):
        self.assertEqual(self.request("/api/v1/verify",raw=b"{")[0],400)
        self.assertEqual(self.request("/api/v1/verify",raw=b"[]")[0],400)
        self.assertEqual(self.request("/api/v1/verify",{"code":"? "})[0],400)
        self.assertEqual(self.request("/api/v1/verify",raw=b"x"*9000)[0],413)

    def test_reject_weak_token(self):
        with self.assertRaises(ValueError):
            create_server("127.0.0.1",0,Path(self.temp.name)/"bad.sqlite","short")

if __name__ == "__main__":
    unittest.main()
