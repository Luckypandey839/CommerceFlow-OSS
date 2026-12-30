# Reproducible demo and browser evidence

No production data or account credentials are used. The program creates a temporary database and a randomly generated disposable administrator key. Each run registers a fictional product, generates a code, exports a CSV and downloads an SVG label. A separate decoder checks that the rendered QR image contains the correct local verification URL. A mobile browser follows that URL, checks the code twice, then checks again after revocation.

## Run the API demo

```sh
python -m pip install -e ".[test]"
python examples/demo.py
```

## Run the browser smoke test

```sh
python -m pip install -e ".[test]" playwright zxing-cpp pillow
python -m playwright install chromium
python tests/browser_smoke.py
```

On Linux, system browser dependencies may also be required (`python -m playwright install --with-deps chromium`).

The screenshots are saved in `demo-artifacts/`. Hosted CI uploads these as the **commerceflow-demo-screenshots** artifact. Open the [CI workflow](https://github.com/Luckypandey839/CommerceFlow-OSS/actions/workflows/ci.yml), select a successful run and download the artifact.

This test checks an electronically rendered QR image; it does not validate printed-label quality, physical authenticity, production security or an external deployment.
