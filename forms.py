from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from academics.models import (
    AcademicYear,
    BatchSemester,
    Department,
    Semester,
    Subject,
)
from .models import DayOrder, DayOrderDate, DayOrderPeriod, ExamSchedule
class ExamScheduleForm(forms.ModelForm):
    class Meta:
        model = ExamSchedule
        fields = [
            "batch_semester",
            "subject",
            "exam_type",
            "exam_date",
            "start_time",
            "end_time",
        ]
        widgets = {
            "batch_semester": forms.Select(
                attrs={"class": "form-select"}
            ),
            "subject": forms.Select(
                attrs={"class": "form-select"}
            ),
            "exam_type": forms.Select(
                attrs={"class": "form-select"}
            ),
            "exam_date": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
            ),
            "start_time": forms.TimeInput(
                attrs={
                    "class": "form-control",
                    "type": "time",
                }
            ),
            "end_time": forms.TimeInput(
                attrs={
                    "class": "form-control",
                    "type": "time",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["batch_semester"].queryset = (
            BatchSemester.objects
            .select_related(
                "batch",
                "academic_year",
                "semester",
            )
            .order_by(
                "-academic_year__start_date",
                "semester__semester_number",
                "batch__batch_name",
            )
        )

        self.fields["subject"].queryset = (
            Subject.objects
            .select_related(
                "department",
                "semester",
                "faculty",
            )
            .order_by("subject_code")
        )
class DayOrderForm(forms.ModelForm):
    class Meta:
        model = DayOrder
        fields = ["academic_year", "semester", "department", "order_number", "period_count"]
        widgets = {
            "academic_year": forms.Select(attrs={"class": "form-select"}),
            "semester": forms.Select(attrs={"class": "form-select"}),
            "department": forms.Select(attrs={"class": "form-select"}),
            "order_number": forms.Select(attrs={"class": "form-select"}),
            "period_count": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["academic_year"].queryset = AcademicYear.objects.order_by("-start_date")
        self.fields["semester"].queryset = Semester.objects.select_related("academic_year").order_by(
            "-academic_year__start_date", "semester_number"
        )
        self.fields["department"].queryset = Department.objects.order_by("department_name")


class DayOrderDateForm(forms.ModelForm):
    class Meta:
        model = DayOrderDate
        fields = ["date", "day_order"]
        widgets = {
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "day_order": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["day_order"].queryset = DayOrder.objects.select_related(
            "academic_year", "semester", "department"
        ).order_by(
            "-academic_year__start_date", "semester__semester_number", "department__department_name", "order_number"
        )


class DayOrderPeriodForm(forms.ModelForm):
    class Meta:
        model = DayOrderPeriod
        fields = ["period_number", "subject"]
        widgets = {
            "period_number": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "subject": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, day_order=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.day_order = day_order
        subjects = Subject.objects.select_related("department", "semester", "faculty").order_by(
            "subject_name"
        )
        if day_order:
            subjects = subjects.filter(
                department=day_order.department,
                semester=day_order.semester,
            )
        self.fields["subject"].queryset = subjects


class BaseDayOrderPeriodFormSet(BaseInlineFormSet):
    def __init__(self, *args, day_order=None, **kwargs):
        self.day_order = day_order
        super().__init__(*args, **kwargs)

    def get_form_kwargs(self, index):
        kwargs = super().get_form_kwargs(index)
        kwargs["day_order"] = self.day_order
        return kwargs

    def clean(self):
        super().clean()
        period_numbers = []
        for form in self.forms:
            if form.cleaned_data and not form.cleaned_data.get("DELETE"):
                period_numbers.append(form.cleaned_data.get("period_number"))
        duplicates = {number for number in period_numbers if period_numbers.count(number) > 1}
        if duplicates:
            raise forms.ValidationError(
                "Each period number can appear only once within a Day Order."
            )


DayOrderPeriodFormSet = inlineformset_factory(
    DayOrder,
    DayOrderPeriod,
    form=DayOrderPeriodForm,
    formset=BaseDayOrderPeriodFormSet,
    extra=6,
    can_delete=True,
)
