from app.models.schemas import Issue, MLAnalysis, ReviewResponse
from app.services.ml_analyzer import ml_analyze
from app.services.rule_engine import RuleEngine


class CodeReviewer:
    def __init__(self) -> None:
        self.rule_engine = RuleEngine()

    def review(self, code: str) -> ReviewResponse:
        if not code or not code.strip():
            raise ValueError("No code provided. Please send non-empty Python code in the 'code' field.")

        issues, suggestions = self.rule_engine.analyze(code)
        suggestions = self.rule_engine._deduplicate(suggestions)
        prediction = ml_analyze(code)
        print("ML Prediction:", prediction)

        message = None
        if not issues:
            message = "No major issues found"

        return ReviewResponse(
            issues=[Issue(type=issue.issue_type, message=issue.message) for issue in issues],
            suggestions=suggestions,
            ml_analysis=MLAnalysis(prediction=prediction),
            message=message,
        )
