from django.urls import path

from . import views


urlpatterns = [
    path("faculty/", views.faculty_quiz_list, name="faculty_quiz_list"),
    path("faculty/create/", views.faculty_quiz_create, name="faculty_quiz_create"),
    path("faculty/<int:quiz_id>/edit/", views.faculty_quiz_edit, name="faculty_quiz_edit"),
    path("faculty/<int:quiz_id>/publish/", views.faculty_quiz_publish, name="faculty_quiz_publish"),
    path("faculty/<int:quiz_id>/delete/", views.faculty_quiz_delete, name="faculty_quiz_delete"),
    path("faculty/<int:quiz_id>/questions/", views.faculty_quiz_questions, name="faculty_quiz_questions"),
    path("faculty/<int:quiz_id>/questions/add/", views.faculty_question_create, name="faculty_question_create"),
    path("faculty/questions/<int:question_id>/edit/", views.faculty_question_edit, name="faculty_question_edit"),
    path("faculty/questions/<int:question_id>/delete/", views.faculty_question_delete, name="faculty_question_delete"),
    path("faculty/<int:quiz_id>/attempts/", views.faculty_quiz_attempts, name="faculty_quiz_attempts"),
    path("", views.student_quiz_list, name="student_quiz_list"),
    path("<int:quiz_id>/attempt/", views.student_quiz_attempt, name="student_quiz_attempt"),
    path("<int:quiz_id>/result/", views.student_quiz_result, name="student_quiz_result"),
]