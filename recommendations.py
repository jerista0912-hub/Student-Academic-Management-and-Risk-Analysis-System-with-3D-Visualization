def generate_recommendation(prediction):

    if prediction == "Excellent Performance":
        return "Keep maintaining your excellent performance."

    elif prediction == "Good Performance":
        return "Practice previous question papers and attend all classes."

    elif prediction == "Needs Improvement":
        return "Increase your study time to at least 2 hours daily."

    elif prediction == "At Risk":
        return "Meet your faculty advisor immediately and focus on weak subjects."

    return "No recommendation available."