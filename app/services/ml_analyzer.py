def load_classifier() -> None:
    print("Heuristic classifier ready")


def ml_analyze(code: str) -> str:
    code = code.lower()

    if "eval(" in code or "exec(" in code:
        return "security_risk"
    elif "password" in code:
        return "security_risk"
    elif "unused" in code or "pass" in code:
        return "buggy"
    else:
        return "clean"
