import concurrent.futures
import sqlite3
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from fastapi.testclient import TestClient
from commerceflow.main import create_app
from commerceflow.qr import make_svg

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "test.db"
        self.key = "test-only-not-a-production-secret"
        self.app = create_app(self.db, self.key, "https://verify.example.test")
        self.client = TestClient(self.app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.headers = {"X-Admin-Key":self.key}

    def product(self):
        response = self.client.post("/api/v1/products", json={"sku":"DEMO-01","name":"Demo Product"}, headers=self.headers)
        self.assertEqual(response.status_code, 201)
        return response.json()["id"]

    def issue(self, quantity=1):
        response = self.client.post("/api/v1/codes", json={"product_id":self.product(),"batch":"B01","quantity":quantity}, headers=self.headers)
        self.assertEqual(response.status_code, 201)
        return response.json()["codes"]

    def verify(self, code):
        return self.client.post("/api/v1/verify", json={"code":code})

    def test_health_ui_and_openapi(self):
        self.assertEqual(self.client.get("/api/v1/health").json()["status"], "ok")
        self.assertIn("CommerceFlow", self.client.get("/").text)
        self.assertEqual(self.client.get("/static/app.js").status_code, 200)
        self.assertIn("/api/v1/verify", self.client.get("/openapi.json").json()["paths"])

    def test_admin_auth(self):
        for path in ("/products","/codes","/stats"):
            self.assertEqual(self.client.get("/api/v1"+path).status_code, 401)
        self.assertEqual(self.client.post("/api/v1/qr", json={"code":"A"*32}).status_code,401)

    def test_disabled_admin(self):
        with TestClient(create_app(Path(self.tmp.name)/"disabled.db", "")) as client:
            self.assertEqual(client.get("/api/v1/stats").status_code,503)

    def test_duplicate_product_and_validation(self):
        self.product()
        self.assertEqual(self.client.post("/api/v1/products", json={"sku":"DEMO-01","name":"Again"}, headers=self.headers).status_code,409)
        self.assertEqual(self.client.post("/api/v1/products", json={"sku":"BAD SPACE","name":" "}, headers=self.headers).status_code,422)

    def test_issue_unique_and_hash_only(self):
        codes=self.issue(10)
        self.assertEqual(len({c["code"] for c in codes}),10)
        for item in codes:
            self.assertRegex(item["code"],r"^[0-9A-F]{32}$")
            self.assertEqual(item["verification_url"],"https://verify.example.test/#code="+item["code"])
        listed=self.client.get("/api/v1/codes",headers=self.headers).json()
        self.assertNotIn("code",listed[0])
        self.assertNotIn("digest",listed[0])
        with sqlite3.connect(self.db) as conn:
            digest,hint=conn.execute("SELECT digest,hint FROM codes WHERE id=?",(codes[0]["id"],)).fetchone()
        self.assertNotEqual(digest,codes[0]["code"])
        self.assertEqual(len(digest),64)
        self.assertEqual(hint,codes[0]["code"][-6:])

    def test_first_repeat_revoke_and_statistics(self):
        item=self.issue()[0]
        first=self.verify(item["code"].lower()).json()
        self.assertEqual(first["status"],"first_scan")
        self.assertEqual(first["product"]["sku"],"DEMO-01")
        self.assertEqual(first["scan_count"],1)
        self.assertEqual(self.verify(item["code"]).json()["status"],"repeat_scan")
        self.assertEqual(self.client.post(f"/api/v1/codes/{item['id']}/revoke",headers=self.headers).status_code,200)
        revoked=self.verify(item["code"]).json()
        self.assertEqual(revoked["status"],"revoked")
        self.assertEqual(revoked["scan_count"],2)
        self.assertEqual(self.client.get("/api/v1/stats",headers=self.headers).json(),
                         {"products":1,"issued":1,"verified":1,"revoked":1,"repeat_scans":1})

    def test_invalid_unknown_and_quantity_limit(self):
        self.assertEqual(self.verify("not a code").status_code,422)
        self.assertEqual(self.verify("0"*32).json()["status"],"unknown")
        for quantity in (0,101):
            self.assertEqual(self.client.post("/api/v1/codes",json={"product_id":1,"batch":"B01","quantity":quantity},headers=self.headers).status_code,422)
        self.assertEqual(self.client.post("/api/v1/codes",json={"product_id":999,"batch":"B01"},headers=self.headers).status_code,404)

    def test_qr_svg(self):
        item=self.issue()[0]
        r=self.client.post("/api/v1/qr",json={"code":item["code"]},headers=self.headers)
        self.assertEqual(r.status_code,200)
        self.assertIn("image/svg+xml",r.headers["content-type"])
        root=ElementTree.fromstring(r.content)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertGreater(len(list(root.iter())),100)
        self.assertNotEqual(make_svg("https://verify.example.test/#code="+"A"*32),make_svg("https://verify.example.test/#code="+"B"*32))

    def test_pagination(self):
        self.issue(3)
        first=self.client.get("/api/v1/codes?limit=2",headers=self.headers).json()
        second=self.client.get("/api/v1/codes?limit=2&offset=2",headers=self.headers).json()
        self.assertEqual(len(first),2)
        self.assertEqual(len(second),1)
        self.assertNotIn(second[0]["id"],[x["id"] for x in first])

    def test_concurrent_scans(self):
        item=self.issue()[0]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda _: self.app.state.store.verify(item["code"]),range(8)))
        self.assertEqual(sum(r["status"]=="first_scan" for r in results),1)
        self.assertEqual(sorted(r["scan_count"] for r in results),list(range(1,9)))

    def test_persistence(self):
        item=self.issue()[0]
        self.verify(item["code"])
        with TestClient(create_app(self.db,self.key)) as client:
            response=client.post("/api/v1/verify",json={"code":item["code"]})
            self.assertEqual(response.json()["status"],"repeat_scan")

if __name__ == "__main__":
    unittest.main()
