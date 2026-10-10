def predict_student(
    attendance_percentage,
    internal_percentage,
    external_percentage,
    semester_mark
):
    """
    Predict student academic performance
    based on attendance and examination performance.
    """

    # Overall performance score
    overall_score = (
        attendance_percentage * 0.30
        + internal_percentage * 0.30
        + external_percentage * 0.40
    )

    # Determine academic risk
    if (
        internal_percentage < 62.5
        or external_percentage < 50
    ):
        risk_level = "High"

    elif overall_score < 60:
        risk_level = "Medium"

    else:
        risk_level = "Low"

    # Prediction
    if risk_level == "High":
        prediction = "At Risk"
        recommendation = (
            "Student requires immediate academic support. "
            "Focus on improving internal and external examination "
            "performance and maintain regular attendance."
        )

    elif risk_level == "Medium":
        prediction = "Average"
        recommendation = (
            "Student is showing moderate performance. "
            "Improving attendance and examination preparation "
            "can significantly improve the final result."
        )

    else:
        prediction = "Good"
        recommendation = (
            "Student is performing well. "
            "Maintain good attendance and continue consistent "
            "academic preparation."
        )

    return {
        "overall_score": round(overall_score, 2),
        "semester_mark": round(semester_mark, 2),
        "prediction": prediction,
        "risk_level": risk_level,
        "recommendation": recommendation,
    }