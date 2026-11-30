"""Serializers hold all input validation; views stay thin."""
import re
from datetime import date

from rest_framework import serializers

from .models import Course, Enrollment, Student

COURSE_CODE_RE = re.compile(r"^[A-Z0-9\-]{3,20}$")


def _validate_name(value: str) -> str:
    value = value.strip()
    if not value:
        raise serializers.ValidationError("This field may not be blank.")
    if any(ch.isdigit() for ch in value):
        raise serializers.ValidationError("Names cannot contain digits.")
    return value


class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            "id",
            "first_name",
            "last_name",
            "email",
            "date_of_birth",
            "phone",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_first_name(self, value):
        return _validate_name(value)

    def validate_last_name(self, value):
        return _validate_name(value)

    def validate_email(self, value):
        value = value.strip().lower()
        qs = Student.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A student with this email already exists.")
        return value

    def validate_date_of_birth(self, value):
        today = date.today()
        if value >= today:
            raise serializers.ValidationError("Date of birth must be in the past.")
        if today.year - value.year > 120:
            raise serializers.ValidationError("Date of birth is not realistic.")
        return value


class CourseSerializer(serializers.ModelSerializer):
    enrolled_count = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            "id",
            "code",
            "title",
            "description",
            "credits",
            "max_students",
            "enrolled_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "enrolled_count", "created_at", "updated_at"]

    def get_enrolled_count(self, obj) -> int:
        # Uses the queryset annotation when present (list/retrieve), avoiding N+1.
        if hasattr(obj, "enrolled_count"):
            return obj.enrolled_count
        return obj.enrollments.filter(status=Enrollment.Status.ENROLLED).count()

    def validate_code(self, value):
        value = value.strip().upper()
        if not COURSE_CODE_RE.match(value):
            raise serializers.ValidationError(
                "Code must be 3-20 characters: letters, digits or hyphens."
            )
        qs = Course.objects.filter(code__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A course with this code already exists.")
        return value

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        return value

    def validate_max_students(self, value):
        if self.instance:
            enrolled = self.instance.enrollments.filter(
                status=Enrollment.Status.ENROLLED
            ).count()
            if value < enrolled:
                raise serializers.ValidationError(
                    f"Cannot be lower than current enrolled count ({enrolled})."
                )
        return value


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.__str__", read_only=True)
    course_code = serializers.CharField(source="course.code", read_only=True)

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "student",
            "student_name",
            "course",
            "course_code",
            "status",
            "grade",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        instance = self.instance
        student = attrs.get("student", getattr(instance, "student", None))
        course = attrs.get("course", getattr(instance, "course", None))
        new_status = attrs.get(
            "status", getattr(instance, "status", Enrollment.Status.ENROLLED)
        )
        grade = attrs.get("grade", getattr(instance, "grade", None))

        if instance is not None:
            if student != instance.student or course != instance.course:
                raise serializers.ValidationError(
                    "Student and course cannot be changed; create a new enrollment."
                )
        elif not student.is_active:
            raise serializers.ValidationError(
                {"student": "Inactive students cannot be enrolled."}
            )

        if grade is not None and new_status != Enrollment.Status.COMPLETED:
            raise serializers.ValidationError(
                {"grade": "A grade can only be set on completed enrollments."}
            )

        becoming_enrolled = new_status == Enrollment.Status.ENROLLED and (
            instance is None or instance.status != Enrollment.Status.ENROLLED
        )
        if becoming_enrolled:
            taken = course.enrollments.filter(status=Enrollment.Status.ENROLLED).count()
            if taken >= course.max_students:
                raise serializers.ValidationError({"course": "This course is full."})
        return attrs
