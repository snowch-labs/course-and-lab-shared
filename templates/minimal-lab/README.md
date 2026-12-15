# Text lab

Predict UTF-8 storage and test the prediction with the browser's TextEncoder.
Serve only the site directory. No build or runtime dependency is needed.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open http://127.0.0.1:8000/ and try A, then é.

## Verify before review

Run in a Git checkout with staged or tracked files, Python 3.10+, Node 22+,
npm and Linux Chrome. Set CHROMIUM to the browser executable if needed.

```sh
npm ci --prefix tests --ignore-scripts --no-audit --no-fund
python3 check.py
```

The check runs a local HTTP server and a real browser. CI only verifies.
See [review evidence](REVIEW.md) and the
[shared onboarding guide](https://github.com/snowch-labs/course-and-lab-shared/blob/main/docs/creating-a-lab.md).
