"""Thin ViewSets: validation lives in serializers, filtering in filters."""
from django.db.models import Count, Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import CourseFilter, EnrollmentFilter, StudentFilter
from .models import Course, Enrollment, Student
from .serializers import CourseSerializer, EnrollmentSerializer, StudentSerializer


class _EnrollmentListMixin:
    """Shared helper for /students/{id}/enrollments/ and /courses/{id}/enrollments/."""

    def _paginated_enrollments(self, queryset):
        queryset = queryset.select_related("student", "course")
        page = self.paginate_queryset(queryset)
        serializer = EnrollmentSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class StudentViewSet(_EnrollmentListMixin, viewsets.ModelViewSet):
    """CRUD for students. Supports search, filtering, sorting, pagination."""

    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    filterset_class = StudentFilter
    search_fields = ["first_name", "last_name", "email"]
    ordering_fields = ["first_name", "last_name", "email", "date_of_birth", "created_at"]
    ordering = ["last_name", "first_name"]

    @action(detail=True, methods=["get"])
    def enrollments(self, request, pk=None):
        student = self.get_object()
        return self._paginated_enrollments(student.enrollments.all())


class CourseViewSet(_EnrollmentListMixin, viewsets.ModelViewSet):
    """CRUD for courses. Deleting a course with enrollments returns 409."""

    serializer_class = CourseSerializer
    filterset_class = CourseFilter
    search_fields = ["code", "title", "description"]
    ordering_fields = ["code", "title", "credits", "enrolled_count", "created_at"]
    ordering = ["code"]

    def get_queryset(self):
        return Course.objects.annotate(
            enrolled_count=Count(
                "enrollments", filter=Q(enrollments__status=Enrollment.Status.ENROLLED)
            )
        )

    @action(detail=True, methods=["get"])
    def enrollments(self, request, pk=None):
        course = self.get_object()
        return self._paginated_enrollments(course.enrollments.all())


class EnrollmentViewSet(viewsets.ModelViewSet):
    """CRUD for enrollments (student <-> course)."""

    queryset = Enrollment.objects.select_related("student", "course")
    serializer_class = EnrollmentSerializer
    filterset_class = EnrollmentFilter
    search_fields = ["student__first_name", "student__last_name", "course__code"]
    ordering_fields = ["created_at", "grade", "status"]
    ordering = ["-created_at"]
