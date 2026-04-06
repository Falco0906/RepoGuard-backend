from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from git import GitCommandError, Repo

from app.models.schemas import MLAnalysis, RepoFileAnalysis, RepoIssue, RepoScanResponse
from app.services.ml_analyzer import ml_analyze
from app.services.rule_engine import RuleEngine

MAX_FILE_SIZE_BYTES = 500 * 1024
MAX_FILES = 20
MAX_SCAN_DEPTH = 3
CLONE_TIMEOUT_SECONDS = 30


class RepoScanError(Exception):
    pass


class InvalidRepoUrlError(RepoScanError):
    pass


class PrivateRepoError(RepoScanError):
    pass


class RepoTimeoutError(RepoScanError):
    pass


class RepoScanner:
    def __init__(self) -> None:
        self.rule_engine = RuleEngine()

    def scan_repo(self, repo_url: str) -> RepoScanResponse:
        if not repo_url or not repo_url.strip():
            raise InvalidRepoUrlError("No repository URL provided. Please send a GitHub URL in the 'repo_url' field.")
        self._validate_repo_url(repo_url)
        temp_dir = tempfile.mkdtemp(prefix="ai-code-reviewer-")

        try:
            repo_path = self._clone_repo(repo_url, temp_dir)
            return self._scan_python_files(repo_path)
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _validate_repo_url(self, repo_url: str) -> None:
        parsed = urlparse(repo_url)
        if parsed.scheme not in {"http", "https"}:
            raise InvalidRepoUrlError("Repository URL must start with http:// or https://")

        if parsed.netloc != "github.com":
            raise InvalidRepoUrlError("Only GitHub repository URLs are supported")

        path_parts = [part for part in parsed.path.split("/") if part]
        if len(path_parts) < 2:
            raise InvalidRepoUrlError("Repository URL must look like https://github.com/user/repo")

    def _clone_repo(self, repo_url: str, temp_dir: str) -> Path:
        repo_path = Path(temp_dir) / "repo"
        print("Cloning repo...")
        try:
            Repo.clone_from(repo_url, repo_path, kill_after_timeout=CLONE_TIMEOUT_SECONDS)
        except GitCommandError as exc:
            message = str(exc).lower()
            if "timed out" in message or "timeout" in message:
                raise RepoTimeoutError("Repository clone timed out") from exc
            if "authentication" in message or "could not read username" in message or "repository not found" in message:
                raise PrivateRepoError(
                    "Repository could not be accessed. It may be private, unavailable, or the URL may be incorrect."
                ) from exc
            raise RepoScanError("Failed to clone repository") from exc
        except Exception as exc:
            if "timeout" in str(exc).lower():
                raise RepoTimeoutError("Repository clone timed out") from exc
            raise RepoScanError("Failed to clone repository") from exc

        return repo_path

    def _scan_python_files(self, repo_path: Path) -> RepoScanResponse:
        print("Scanning files...")
        files_scanned = 0
        issues: list[RepoIssue] = []
        file_analyses: list[RepoFileAnalysis] = []

        for file_path in self._iter_python_files(repo_path):
            if files_scanned >= MAX_FILES:
                break
            if not file_path.is_file():
                continue
            if file_path.stat().st_size > MAX_FILE_SIZE_BYTES:
                continue

            try:
                code = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue

            files_scanned += 1
            relative_path = str(file_path.relative_to(repo_path))
            print(f"Scanning file: {relative_path}")
            prediction = ml_analyze(code)
            file_analyses.append(
                RepoFileAnalysis(
                    file=relative_path,
                    ml_analysis=MLAnalysis(prediction=prediction) if prediction else None,
                )
            )

            try:
                file_issues, _suggestions = self.rule_engine.analyze(code)
            except SyntaxError:
                print(f"Issues found in {relative_path}: 1")
                issues.append(
                    RepoIssue(
                        file=relative_path,
                        type="Warning",
                        line=None,
                        message="File could not be analyzed due to invalid Python syntax",
                        ml_analysis=MLAnalysis(prediction=prediction) if prediction else None,
                    )
                )
                continue

            print(f"Issues found in {relative_path}: {len(file_issues)}")
            for issue in file_issues:
                issues.append(
                    RepoIssue(
                        file=relative_path,
                        type=self._normalize_issue_type(issue.issue_type),
                        line=issue.line,
                        message=issue.message,
                        ml_analysis=MLAnalysis(prediction=prediction) if prediction else None,
                    )
                )

        message = None
        if not issues:
            message = "No major issues found"

        return RepoScanResponse(
            files_scanned=files_scanned,
            total_issues=len(issues),
            issues=issues,
            file_analyses=file_analyses,
            message=message,
        )

    def _iter_python_files(self, repo_path: Path) -> list[Path]:
        python_files: list[Path] = []
        for file_path in repo_path.rglob("*.py"):
            try:
                relative_path = file_path.relative_to(repo_path)
            except ValueError:
                continue

            folder_depth = max(len(relative_path.parts) - 1, 0)
            if folder_depth > MAX_SCAN_DEPTH:
                continue

            python_files.append(file_path)
        return sorted(python_files)

    @staticmethod
    def _normalize_issue_type(issue_type: str) -> str:
        if issue_type == "Security":
            return "Security"
        if issue_type == "Bug":
            return "Bug"
        return "Warning"
