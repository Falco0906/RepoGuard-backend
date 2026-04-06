# AI Code Reviewer Backend

FastAPI backend that reviews Python code using AST-based rule checks and an optional Hugging Face text-generation pipeline.

## Features

- `POST /review` accepts Python code and returns issues plus suggestions
- `GET /health` returns a simple readiness check
- `GET /test-review` runs the reviewer on a hardcoded sample snippet
- `POST /scan-repo` clones and scans a GitHub repository for Python issues
- Rule checks for:
  - unused variables
  - long functions over 50 lines
  - deep loop nesting
  - `eval()` usage
  - missing `try/except` blocks in functions
- Optional AI-generated suggestion via `transformers.pipeline("text2text-generation")`
- CORS enabled for local frontend integration

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The API will be available at `http://127.0.0.1:8000`.

To enable the optional Hugging Face suggestion step:

```bash
pip install -r requirements-ai.txt
```

## Example request

```bash
curl -X POST http://127.0.0.1:8000/review \
  -H "Content-Type: application/json" \
  -d '{"code":"def run(x):\n    y = 2\n    return eval(\"x + 1\")"}'
```

```bash
curl http://127.0.0.1:8000/test-review
```

```bash
curl -X POST http://127.0.0.1:8000/scan-repo \
  -H "Content-Type: application/json" \
  -d '{"repo_url":"https://github.com/user/repo"}'
```
