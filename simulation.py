def digital_twin_state(prediction):

    if prediction == "Excellent Performance":
        return {
            "status": "Active",
            "emotion": " Happy",
            "confidence": 98,
            "risk": "Low"
        }

    elif prediction == "Good Performance":
        return {
            "status": "Active",
            "emotion": " Neutral",
            "confidence": 90,
            "risk": "Medium"
        }

    elif prediction == "Needs Improvement":
        return {
            "status": "Monitoring",
            "emotion": " Thinking",
            "confidence": 82,
            "risk": "High"
        }

    else:
        return {
            "status": "Critical",
            "emotion": " Worried",
            "confidence": 70,
            "risk": "Very High"
        }