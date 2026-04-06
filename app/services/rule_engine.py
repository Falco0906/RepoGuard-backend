from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass
class ReviewIssue:
    issue_type: str
    message: str
    line: int | None = None


class FunctionAnalyzer(ast.NodeVisitor):
    def __init__(self) -> None:
        self.has_try_except = False
        self.max_loop_depth = 0
        self._loop_depth = 0

    def visit_Try(self, node: ast.Try) -> None:
        self.has_try_except = True
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self._visit_loop(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self._visit_loop(node)

    def visit_While(self, node: ast.While) -> None:
        self._visit_loop(node)

    def _visit_loop(self, node: ast.AST) -> None:
        self._loop_depth += 1
        self.max_loop_depth = max(self.max_loop_depth, self._loop_depth)
        self.generic_visit(node)
        self._loop_depth -= 1


class RuleEngine:
    def analyze(self, code: str) -> tuple[list[ReviewIssue], list[str]]:
        tree = ast.parse(code)
        issues: list[ReviewIssue] = []
        suggestions: list[str] = []

        self._check_unused_variables(tree, issues)
        self._check_eval_usage(tree, issues, suggestions)
        self._check_functions(tree, issues, suggestions)

        if not suggestions:
            suggestions.append("Code looks reasonable overall; consider adding tests for critical paths.")

        return issues, self._deduplicate(suggestions)

    def _check_unused_variables(self, tree: ast.AST, issues: list[ReviewIssue]) -> None:
        assigned: dict[str, int] = {}
        used: set[str] = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                if isinstance(node.ctx, ast.Store) and not node.id.startswith("_"):
                    assigned[node.id] = getattr(node, "lineno", 0)
                elif isinstance(node.ctx, ast.Load):
                    used.add(node.id)

        for variable_name, _line in assigned.items():
            if variable_name not in used:
                issues.append(ReviewIssue("Bug", f"Unused variable '{variable_name}'", _line))

    def _check_eval_usage(
        self,
        tree: ast.AST,
        issues: list[ReviewIssue],
        suggestions: list[str],
    ) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "eval":
                issues.append(
                    ReviewIssue(
                        "Security",
                        "Use of eval() is unsafe",
                        getattr(node, "lineno", None),
                    )
                )
                suggestions.append("Replace eval() with safer parsing or explicit dispatch logic.")

    def _check_functions(
        self,
        tree: ast.AST,
        issues: list[ReviewIssue],
        suggestions: list[str],
    ) -> None:
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue

            function_name = node.name
            function_length = self._function_length(node)
            if function_length > 50:
                issues.append(
                    ReviewIssue(
                        "Maintainability",
                        f"Function '{function_name}' is too long ({function_length} lines)",
                        getattr(node, "lineno", None),
                    )
                )
                suggestions.append("Consider breaking this function into smaller parts.")

            analyzer = FunctionAnalyzer()
            analyzer.visit(node)

            if analyzer.max_loop_depth >= 3:
                issues.append(
                    ReviewIssue(
                        "Complexity",
                        f"Function '{function_name}' has too many nested loops ({analyzer.max_loop_depth} levels)",
                        getattr(node, "lineno", None),
                    )
                )
                suggestions.append("Reduce loop nesting by extracting logic or using helper data structures.")

            if not analyzer.has_try_except:
                issues.append(
                    ReviewIssue(
                        "Robustness",
                        f"Function '{function_name}' may be missing error handling (no try/except found)",
                        getattr(node, "lineno", None),
                    )
                )
                suggestions.append("Add targeted try/except blocks around operations that can fail.")

    @staticmethod
    def _function_length(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
        end_lineno = getattr(node, "end_lineno", node.lineno)
        return end_lineno - node.lineno + 1

    @staticmethod
    def _deduplicate(items: list[str]) -> list[str]:
        seen: set[str] = set()
        unique_items: list[str] = []
        for item in items:
            if item not in seen:
                seen.add(item)
                unique_items.append(item)
        return unique_items
