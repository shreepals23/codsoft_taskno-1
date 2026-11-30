from rest_framework import status
from rest_framework.test import APITestCase

from records.models import Course, Enrollment, Student


def make_student(**kw):
    data = dict(
        first_name="Asha",
        last_name="Kumar",
        email="asha@example.com",
        date_of_birth="2003-05-01",
    )
    data.update(kw)
    return Student.objects.create(**data)


def make_course(**kw):
    data = dict(code="CS101", title="Intro to CS", credits=3, max_students=2)
    data.update(kw)
    return Course.objects.create(**data)


class StudentAPITests(APITestCase):
    def test_create_student(self):
        res = self.client.post(
            "/api/v1/students/",
            {
                "first_name": "Ravi",
                "last_name": "S",
                "email": "Ravi@Example.com",
                "date_of_birth": "2002-01-01",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["email"], "ravi@example.com")

    def test_validation_errors_use_envelope(self):
        res = self.client.post(
            "/api/v1/students/",
            {"first_name": "R2", "last_name": "S", "email": "bad", "date_of_birth": "2999-01-01"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["error"]["status"], 400)
        self.assertIn("email", res.data["error"]["details"])
        self.assertIn("date_of_birth", res.data["error"]["details"])

    def test_duplicate_email_case_insensitive(self):
        make_student()
        res = self.client.post(
            "/api/v1/students/",
            {"first_name": "B", "last_name": "C", "email": "ASHA@example.com", "date_of_birth": "2000-01-01"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_not_found(self):
        res = self.client.get("/api/v1/students/999/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res.data["error"]["status"], 404)

    def test_search_filter_sort_paginate(self):
        make_student(first_name="Asha", email="a@example.com")
        make_student(first_name="Bala", email="b@example.com")
        make_student(first_name="Chitra", email="c@example.com")
        res = self.client.get("/api/v1/students/?search=bala")
        self.assertEqual(res.data["count"], 1)
        res = self.client.get("/api/v1/students/?ordering=-first_name&page_size=2")
        self.assertEqual(len(res.data["results"]), 2)
        self.assertEqual(res.data["results"][0]["first_name"], "Chitra")
        self.assertIsNotNone(res.data["next"])

    def test_update_and_delete(self):
        s = make_student()
        res = self.client.patch(f"/api/v1/students/{s.id}/", {"phone": "+91 98765 43210"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        res = self.client.delete(f"/api/v1/students/{s.id}/")
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)


class CourseAPITests(APITestCase):
    def test_code_normalised_to_upper(self):
        res = self.client.post(
            "/api/v1/courses/",
            {"code": "ma201", "title": "Maths", "credits": 4},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["code"], "MA201")

    def test_invalid_credits(self):
        res = self.client.post(
            "/api/v1/courses/", {"code": "XX100", "title": "T", "credits": 99}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_course_with_enrollments_conflicts(self):
        s, c = make_student(), make_course()
        Enrollment.objects.create(student=s, course=c)
        res = self.client.delete(f"/api/v1/courses/{c.id}/")
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)


class EnrollmentAPITests(APITestCase):
    def setUp(self):
        self.student = make_student()
        self.course = make_course()

    def test_enroll_and_duplicate(self):
        payload = {"student": self.student.id, "course": self.course.id}
        res = self.client.post("/api/v1/enrollments/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        res = self.client.post("/api/v1/enrollments/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_course_capacity(self):
        for i in range(2):
            s = make_student(email=f"s{i}@example.com")
            Enrollment.objects.create(student=s, course=self.course)
        res = self.client.post(
            "/api/v1/enrollments/",
            {"student": self.student.id, "course": self.course.id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("course", res.data["error"]["details"])

    def test_grade_requires_completed(self):
        e = Enrollment.objects.create(student=self.student, course=self.course)
        res = self.client.patch(f"/api/v1/enrollments/{e.id}/", {"grade": "88.5"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        res = self.client.patch(
            f"/api/v1/enrollments/{e.id}/", {"status": "completed", "grade": "88.5"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_student_enrollments_endpoint(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        res = self.client.get(f"/api/v1/students/{self.student.id}/enrollments/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)
