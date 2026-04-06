from fastapi import APIRouter, HTTPException

from app.models.schemas import RepoScanRequest, RepoScanResponse, ReviewRequest, ReviewResponse
from app.services.repo_scanner import (
    InvalidRepoUrlError,
    PrivateRepoError,
    RepoScanError,
    RepoTimeoutError,
    RepoScanner,
)
from app.services.reviewer import CodeReviewer

router = APIRouter()
reviewer = CodeReviewer()
repo_scanner = RepoScanner()


@router.post("/review", response_model=ReviewResponse)
def review_code(payload: ReviewRequest) -> ReviewResponse:
    try:
        return reviewer.review(payload.code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SyntaxError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid Python code: {exc.msg}") from exc


@router.get("/test-review", response_model=ReviewResponse)
def test_review() -> ReviewResponse:
    sample_code = 'def test():\n    x = 5\n    eval("print(x)")\n'
    return reviewer.review(sample_code)


@router.post("/scan-repo", response_model=RepoScanResponse)
def scan_repo(payload: RepoScanRequest) -> RepoScanResponse:
    try:
        return repo_scanner.scan_repo(payload.repo_url)
    except InvalidRepoUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except PrivateRepoError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except RepoTimeoutError as exc:
        raise HTTPException(status_code=408, detail=str(exc)) from exc
    except RepoScanError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
