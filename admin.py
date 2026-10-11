from django.contrib import admin

from .models import DayOrder, DayOrderDate, DayOrderPeriod


class DayOrderPeriodInline(admin.TabularInline):
    model = DayOrderPeriod
    extra = 0


@admin.register(DayOrder)
class DayOrderAdmin(admin.ModelAdmin):
    list_display = ("display_name", "department", "semester", "academic_year", "period_count")
    list_filter = ("academic_year", "semester", "department", "order_number")
    inlines = [DayOrderPeriodInline]


@admin.register(DayOrderPeriod)
class DayOrderPeriodAdmin(admin.ModelAdmin):
    list_display = ("day_order", "period_number", "subject", "assigned_faculty")
    list_filter = ("day_order__department", "day_order__semester")

    @admin.display(description="Assigned faculty")
    def assigned_faculty(self, obj):
        return obj.subject.faculty or "Unassigned"


@admin.register(DayOrderDate)
class DayOrderDateAdmin(admin.ModelAdmin):
    list_display = ("date", "day_order", "department", "semester", "academic_year")
    list_filter = ("day_order__academic_year", "day_order__semester", "day_order__department")
    date_hierarchy = "date"

    @admin.display(description="Department")
    def department(self, obj):
        return obj.day_order.department

    @admin.display(description="Semester")
    def semester(self, obj):
        return obj.day_order.semester

    @admin.display(description="Academic year")
    def academic_year(self, obj):
        return obj.day_order.academic_year
