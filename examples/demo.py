"""Reproducible local API demo with entirely fictional products."""
from pathlib import Path
import secrets
import tempfile

from fastapi.testclient import TestClient

from commerceflow.main import create_app


def main():
    with tempfile.TemporaryDirectory(prefix="commerceflow-demo-") as directory:
        key = secrets.token_urlsafe(32)
        app = create_app(Path(directory) / "demo.db", key, "https://verify.example.test")
        admin = {"X-Admin-Key": key}
        with TestClient(app) as client:
            product = client.post("/api/v1/products", json={
                "sku": "DEMO-001", "name": "Fictional sample product"
            }, headers=admin)
            product.raise_for_status()
            result = client.post("/api/v1/codes", json={
                "product_id": product.json()["id"], "batch": "DEMO-B01", "quantity": 1
            }, headers=admin)
            result.raise_for_status()
            entry = result.json()["codes"][0]
            qr = client.post("/api/v1/qr", json={"code": entry["code"]}, headers=admin)
            qr.raise_for_status()
            assert qr.headers["content-type"].startswith("image/svg+xml")
            print("Product registered; one code issued; printable SVG generated.")
            for expected in ("first_scan", "repeat_scan"):
                response = client.post("/api/v1/verify", json={"code": entry["code"]})
                response.raise_for_status()
                assert response.json()["status"] == expected
                print("Verification:", response.json()["status"])
            revoke = client.post(f"/api/v1/codes/{entry['id']}/revoke", headers=admin)
            revoke.raise_for_status()
            response = client.post("/api/v1/verify", json={"code": entry["code"]})
            response.raise_for_status()
            assert response.json()["status"] == "revoked"
            print("Verification after revocation:", response.json()["status"])
            stats = client.get("/api/v1/stats", headers=admin)
            stats.raise_for_status()
            print("Synthetic demo metrics:", stats.json())
        print("Demo complete. Temporary database deleted on exit.")


if __name__ == "__main__":
    main()
