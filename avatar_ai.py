def predict_avatar_state(attendance,sem_mark,passed):
    if passed and sem_mark >= 80 and attendance >=80:
        return {
            "state":"victory",
            "message":"Congratulations Excellent Performance!"
        }
    elif passed and sem_mark >=60 and attendance >=75:
        return {
            "state":"Happy",
            "message":"Good Performance. Keep  Improving!"
        }
    elif sem_mark>=40 and attendance >=60:
        return {
            "state":"Sad",
            "message":"Your Performance needs Improvement."
        }
    else:
        return {
            "state":"Dying",
            "message":"You need Immediate Academic Improvement."
        }