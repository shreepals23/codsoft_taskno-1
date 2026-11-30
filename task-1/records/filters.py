import django_filters

from .models import Course, Enrollment, Student


class StudentFilter(django_filters.FilterSet):
    first_name = django_filters.CharFilter(lookup_expr="icontains")
    last_name = django_filters.CharFilter(lookup_expr="icontains")
    born_after = django_filters.DateFilter(field_name="date_of_birth", lookup_expr="gte")
    born_before = django_filters.DateFilter(field_name="date_of_birth", lookup_expr="lte")

    class Meta:
        model = Student
        fields = ["first_name", "last_name", "is_active", "born_after", "born_before"]


class CourseFilter(django_filters.FilterSet):
    code = django_filters.CharFilter(lookup_expr="icontains")
    title = django_filters.CharFilter(lookup_expr="icontains")
    credits_min = django_filters.NumberFilter(field_name="credits", lookup_expr="gte")
    credits_max = django_filters.NumberFilter(field_name="credits", lookup_expr="lte")

    class Meta:
        model = Course
        fields = ["code", "title", "credits", "credits_min", "credits_max"]


class EnrollmentFilter(django_filters.FilterSet):
    grade_min = django_filters.NumberFilter(field_name="grade", lookup_expr="gte")
    grade_max = django_filters.NumberFilter(field_name="grade", lookup_expr="lte")

    class Meta:
        model = Enrollment
        fields = ["student", "course", "status", "grade_min", "grade_max"]
