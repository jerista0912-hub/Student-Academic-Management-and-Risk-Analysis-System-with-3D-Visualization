import warnings


def predict_student(attendance, average_marks, gender):
    """Deprecated compatibility helper for the legacy student dashboard."""
    warnings.warn(
        "digital_twin.ai_engine.predict_student is deprecated; use "
        "ai_engine.services.analyze_student_semester instead.",
        DeprecationWarning,
        stacklevel=2,
    )

    if attendance >= 90 and average_marks >= 85:
        prediction = "Excellent Performance"
        recommendation = "Keep maintaining your excellent performance."
        avatar_model = "victory.glb"

    elif attendance >= 80 and average_marks >= 60:
        prediction = "Good Performance"
        recommendation = "Attend classes regularly and practice previous question papers."
        avatar_model = "idle.glb"

    elif attendance >= 75 and average_marks >= 40:
        prediction = "Needs Improvement"
        recommendation = "Increase attendance and spend at least 2 hours daily on studies."
        avatar_model = "idle.glb"

    else:
        prediction = "At Risk"
        recommendation = "Meet your faculty advisor immediately and improve attendance and marks."
        avatar_model = "idle.glb"

    return prediction, recommendation, avatar_model