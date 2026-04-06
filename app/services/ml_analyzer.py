_classifier = None


def load_classifier() -> None:
    global _classifier

    if _classifier is not None:
        return

    try:
        from transformers import pipeline
    except ImportError:
        _classifier = False
        print("ML error: transformers is not installed")
        return

    try:
        print("ML model loading...")
        _classifier = pipeline(
            "text-classification",
            model="distilbert-base-uncased",
            device=-1,
        )
        print("ML model loaded successfully")
    except Exception as exc:
        _classifier = False
        print("ML error:", exc)


def ml_analyze(code: str) -> str:
    if _classifier is None:
        load_classifier()

    if _classifier is False:
        return "unknown"

    try:
        result = _classifier(code[:300])
        label = result[0]["label"]

        if "NEGATIVE" in label:
            return "buggy"
        elif "POSITIVE" in label:
            return "clean"
        else:
            return "unknown"
    except Exception as exc:
        print("ML error:", exc)
        return "unknown"
