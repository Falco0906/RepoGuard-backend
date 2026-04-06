from typing import Optional

from pydantic import BaseModel, Field


class ReviewRequest(BaseModel):
    code: Optional[str] = Field(default=None, description="Python source code to review")


class RepoScanRequest(BaseModel):
    repo_url: Optional[str] = Field(default=None, description="GitHub repository URL")


class Issue(BaseModel):
    type: str
    message: str


class MLAnalysis(BaseModel):
    prediction: str


class ReviewResponse(BaseModel):
    issues: list[Issue]
    suggestions: list[str]
    ml_analysis: Optional[MLAnalysis] = None
    message: Optional[str] = None


class RepoIssue(BaseModel):
    file: str
    type: str
    line: Optional[int] = None
    message: str
    ml_analysis: Optional[MLAnalysis] = None


class RepoFileAnalysis(BaseModel):
    file: str
    ml_analysis: Optional[MLAnalysis] = None


class RepoScanResponse(BaseModel):
    files_scanned: int
    total_issues: int
    issues: list[RepoIssue]
    file_analyses: list[RepoFileAnalysis]
    message: Optional[str] = None
