from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from .test_support import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, connections
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import Assignment, Branch, Employee, Evidence, EvidenceSubmission, EvidenceType, ManagerBranch, ScheduleGate
from .private_files import MAX_ATTACHMENT_BYTES, validate_attachment
from .profile_services import contact_token, decide_evidence, review_token, save_contact, submission_token, submit_evidence
from .services import AssignmentRejected, assign_employee, publish_shift, save_evidence
from .state_tokens import evidence_edit_token
from .test_assignments import make_hr, seed_ca01
from .test_profile_conflicts import form_data


PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n"


def self_values(reference="NV02-RENEW-SELF", code="GIAY_BEP", **changes):
    return {"evidence_type": EvidenceType.objects.get(code=code), "reference": reference,
            "issued_on": date(2026, 11, 20), "valid_from": date(2026, 11, 20), "valid_until": date(2027, 12, 31),
            "issuer_name": "Đơn vị mẫu tự khai", **changes}


def self_post_data(**changes):
    data = self_values(**changes)
    return {key: value.pk if hasattr(value, "pk") else value.isoformat() if hasattr(value, "isoformat") else value or ""
            for key, value in data.items()}


class SelfServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager, cls.shift = seed_ca01()
        cls.hr = make_hr(cls.shift.branch)
        cls.hr2 = make_hr(cls.shift.branch, username="self_hr_second")
        cls.other = get_user_model().objects.create_user("self_other_manager")
        cls.cn02 = Branch.objects.get(code="CN02")
        ManagerBranch.objects.create(user=cls.other, branch=cls.cn02)
        cls.other_hr = make_hr(cls.cn02, username="self_other_hr")
        cls.user = get_user_model().objects.create_user("self_nv02", email="auth@example.test")
        cls.employee = Employee.objects.get(code="NV02")
        cls.employee.user = cls.user
        cls.employee.save(update_fields=["user"])

    def setUp(self):
        self.tmp = TemporaryDirectory(prefix="dt05-evidence-")
        from .models import EvidenceSubmission
        self.storage = EvidenceSubmission._meta.get_field("attachment").storage
        self.location = patch.object(self.storage, "_location", self.tmp.name)
        self.location.start()
        self.storage.__dict__.pop("base_location", None)
        self.storage.__dict__.pop("location", None)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.location.stop)
        self.addCleanup(lambda: [self.storage.__dict__.pop(key, None) for key in ("base_location", "location")])
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.user)
        self.profile_url = reverse("lichca:my_profile")
        self.submit_url = reverse("lichca:evidence_submit")
        self.client.get(self.profile_url)

    def post(self, url, data):
        return self.client.post(url, {**data, "csrfmiddlewaretoken": self.client.cookies["csrftoken"].value})

    def submit(self, **changes):
        return submit_evidence(self.user, expected_state=submission_token(self.employee), **self_values(**changes))

    def review_url(self, item):
        return reverse("lichca:evidence_review", args=[item.pk])

    def test_contact_survives_reload_and_ignores_hr_and_authentication_fields(self):
        response = self.post(self.profile_url, {"phone": "+49 123 456", "contact_email": "contact@example.test",
                             "employee_id": Employee.objects.get(code="NV01").pk, "active": "", "display_name": "Không được đổi",
                             "user": self.other.pk, "email": "wrong@example.test", "home_branch": self.cn02.pk,
                             "expected_state": contact_token(self.employee)})
        self.assertRedirects(response, self.profile_url)
        self.employee.refresh_from_db()
        self.user.refresh_from_db()
        self.assertEqual((self.employee.phone, self.employee.contact_email), ("+49 123 456", "contact@example.test"))
        self.assertEqual(self.user.email, "auth@example.test")
        self.assertEqual(self.employee.user_id, self.user.pk)
        self.assertTrue(self.employee.active)
        self.assertEqual(self.employee.home_branch_id, self.shift.branch_id)
        self.assertEqual(Employee.objects.get(code="NV01").phone, "")
        self.assertContains(self.client.get(self.profile_url), "contact@example.test")
        self.assertEqual(self.client.post(reverse("lichca:employee_edit", args=[self.employee.pk]), {}).status_code, 403)

    def test_stale_contact_and_invalid_email_keep_saved_values(self):
        token = contact_token(self.employee)
        save_contact(self.user, phone="12345", contact_email="one@example.test", expected_state=token)
        response = self.post(self.profile_url, {"phone": "67890", "contact_email": "two@example.test", "expected_state": token})
        self.assertContains(response, "Thông tin liên hệ đã thay đổi")
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.phone, "12345")
        response = self.post(self.profile_url, {"phone": "kept on error", "contact_email": "bad-email", "expected_state": contact_token(self.employee)})
        self.assertIn("contact_email", response.context["form"].errors)
        self.assertContains(response, 'value="kept on error"')

    def test_csrf_and_account_identity_protect_contact_and_submission(self):
        self.assertEqual(self.client.post(self.profile_url, {}).status_code, 403)
        self.assertEqual(self.client.post(self.submit_url, self_post_data()).status_code, 403)
        other_employee = Employee.objects.get(code="NV01")
        with self.assertRaises(ValidationError):
            submit_evidence(self.user, expected_state=submission_token(other_employee), **self_values())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.profile_url).status_code, 403)
        self.assertEqual(self.client.get(self.submit_url).status_code, 403)

    def test_keyboard_only_renewal_is_pending_and_expired_original_still_blocks(self):
        old = self.employee.evidence_set.get(reference="NV02-GIAY_BEP")
        url = self.submit_url + f"?renewal={old.pk}"
        response = self.client.get(url)
        data = self_post_data() | {"expected_state": response.context["form"]["expected_state"].value(), "employee": Employee.objects.get(code="NV01").pk, "status": "APPROVED", "verified_by": self.user.pk}
        self.assertRedirects(self.post(url, data), self.profile_url)
        item = EvidenceSubmission.objects.get(reference=data["reference"])
        self.assertEqual(item.status, EvidenceSubmission.Status.PENDING)
        self.assertEqual(item.employee_id, self.employee.pk)
        self.assertEqual(item.renewal_of_id, old.pk)
        self.assertFalse(item.attachment)
        self.assertFalse(Evidence.objects.filter(reference=item.reference).exists())
        old.refresh_from_db()
        self.assertEqual(old.valid_until, date(2026, 11, 22))
        with self.assertRaises(AssignmentRejected) as error:
            assign_employee(self.manager, self.shift.code, self.employee.code)
        self.assertEqual(error.exception.evaluation.issues[0].code, "DOCUMENT_EXPIRED")
        self.assertContains(self.client.get(self.profile_url), "Chờ xác nhận")
        self.client.force_login(self.hr)
        response = self.client.get(self.review_url(item))
        for value in (item.reference, item.issuer_name, "20/11/2026", "31/12/2027", "Không đính kèm"):
            self.assertContains(response, value)

    def test_training_with_and_without_pdf_preserves_values(self):
        for attached in (False, True):
            with self.subTest(attached=attached):
                response = self.client.get(self.submit_url + "?category=TRAINING")
                data = self_post_data(reference=f"TRAINING-{attached}", code="IFSG_NHAC") | {"expected_state": response.context["form"]["expected_state"].value()}
                if attached:
                    data["attachment"] = SimpleUploadedFile("training.pdf", PDF_BYTES, "application/pdf")
                self.assertEqual(self.post(self.submit_url, data).status_code, 302)
                item = EvidenceSubmission.objects.get(reference=data["reference"])
                self.assertEqual(item.evidence_type.code, "IFSG_NHAC")
                self.assertEqual(item.issued_on, date(2026, 11, 20))
                self.assertEqual(bool(item.attachment), attached)
                self.assertContains(self.client.get(self.profile_url), data["reference"])

    def test_png_training_without_expiry_can_be_submitted_approved_and_downloaded(self):
        png = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aElcAAAAASUVORK5CYII=")
        opened = self.client.get(self.submit_url + "?category=TRAINING")
        data = self_post_data(reference="TRAINING-PNG-NO-EXPIRY", code="LMHV_SCHULUNG", valid_until=None)
        data.update(expected_state=opened.context["form"]["expected_state"].value(),
                    attachment=SimpleUploadedFile("training.png", png, "image/png"))
        self.assertEqual(self.post(self.submit_url + "?category=TRAINING", data).status_code, 302)
        item = EvidenceSubmission.objects.get(reference=data["reference"])
        decide_evidence(self.hr, item.pk, action="approve", expected_state=review_token(item))
        item.refresh_from_db()
        self.assertIsNone(item.approved_evidence.valid_until)
        downloaded = self.client.get(reverse("lichca:evidence_attachment", args=[item.pk]))
        self.assertEqual(downloaded["Content-Type"], "image/png")
        self.assertEqual(b"".join(downloaded.streaming_content), png)

    def test_submission_date_expiry_category_and_renewal_validation_preserve_input(self):
        for changes, field in (({"valid_until": ""}, "valid_until"), ({"valid_until": "2026-11-19"}, "valid_until"),
                               ({"issued_on": "2099-01-01"}, "issued_on"), ({"reference": "NV02-GIAY_BEP"}, "reference")):
            response = self.client.get(self.submit_url)
            data = self_post_data() | changes | {"expected_state": response.context["form"]["expected_state"].value()}
            response = self.post(self.submit_url, data)
            self.assertIn(field, response.context["form"].errors)
            self.assertContains(response, "Đơn vị mẫu tự khai")
        self.assertFalse(EvidenceSubmission.objects.exists())
        old = self.employee.evidence_set.get(reference="NV02-GIAY_BEP")
        with self.assertRaises(ValidationError):
            submit_evidence(self.user, expected_state=submission_token(self.employee, renewal_of=old.pk), **self_values(code="IFSG_NHAC"))
        other = Evidence.objects.get(reference="NV01-GIAY_BEP")
        self.assertEqual(self.client.get(self.submit_url + f"?renewal={other.pk}").status_code, 404)

    def test_two_hr_reviewers_can_each_approve_alone_once_and_preserve_manager_permissions(self):
        for i, actor in enumerate((self.hr2, self.hr)):
            item = self.submit(reference=f"APPROVE-{i}")
            decided = decide_evidence(actor, item.pk, action="approve", expected_state=review_token(item))
            self.assertEqual(decided.approved_evidence.verified_by_id, actor.pk)
            self.assertEqual(decided.decided_by_id, actor.pk)
            self.assertIsNotNone(decided.decided_at)
            with self.assertRaises(ValidationError):
                decide_evidence(actor, item.pk, action="approve", expected_state=review_token(item))
            self.assertEqual(Evidence.objects.filter(reference=item.reference).count(), 1)
        assigned, _ = assign_employee(self.manager, self.shift.code, self.employee.code)
        self.assertEqual(assigned.employee_id, self.employee.pk)
        # Trong mô hình 3 tác nhân, Quản lý chi nhánh gốc được sửa hồ sơ; Quản lý chi nhánh khác bị chặn.
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse("lichca:employee_edit", args=[self.employee.pk])).status_code, 200)
        self.client.force_login(self.other_hr)
        self.assertEqual(self.client.get(reverse("lichca:employee_edit", args=[self.employee.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("lichca:evidence_add", args=[self.employee.pk])).status_code, 404)

    def test_scoped_review_queue_and_attachment_reject_other_users_and_operations(self):
        item = self.submit(attachment=SimpleUploadedFile("proof.pdf", PDF_BYTES, "application/pdf"))
        file_url = reverse("lichca:evidence_attachment", args=[item.pk])
        own = self.client.get(file_url)
        self.assertEqual(own.status_code, 200)
        self.assertIn("attachment;", own["Content-Disposition"])
        self.assertIn("no-store", own["Cache-Control"])
        self.assertEqual(b"".join(own.streaming_content), PDF_BYTES)
        stranger = get_user_model().objects.create_user("stranger_employee")
        for actor in (self.other, stranger):
            self.client.force_login(actor)
            self.assertEqual(self.client.get(file_url).status_code, 404)
            self.assertEqual(self.client.get(self.review_url(item)).status_code, 404)
            self.client.get(reverse("lichca:home"))
            self.assertEqual(self.post(self.review_url(item), {"action": "approve", "expected_state": review_token(item)}).status_code, 404)
            self.assertNotContains(self.client.get(reverse("lichca:home")), item.reference)
            if actor == stranger:
                self.assertEqual(self.client.get(reverse("lichca:evidence_queue")).status_code, 403)
            else:
                self.assertNotContains(self.client.get(reverse("lichca:evidence_queue")), item.reference)
            with self.assertRaises(PermissionDenied):
                decide_evidence(actor, item.pk, action="approve", expected_state=review_token(item))
        other_branch_mgr = self.other_hr
        self.client.force_login(other_branch_mgr)
        self.assertEqual(self.client.get(file_url).status_code, 404)
        self.assertEqual(self.client.get(self.review_url(item)).status_code, 404)
        with self.assertRaises(ValueError):
            _ = item.attachment.url

    def test_wrong_extension_signature_or_size_is_rejected(self):
        for name, content in (("x.exe", PDF_BYTES), ("x.pdf", b"<script>bad</script>"), ("x.png", PDF_BYTES),
                              ("large.pdf", b"%PDF-1.4\n" + b"x" * MAX_ATTACHMENT_BYTES)):
            with self.subTest(name=name), self.assertRaises(ValidationError):
                validate_attachment(SimpleUploadedFile(name, content))
        self.assertEqual(list(Path(self.tmp.name).rglob("*")), [])

    def test_saved_file_is_removed_if_database_write_fails(self):
        with patch.object(EvidenceSubmission, "save", side_effect=IntegrityError("injected")), self.assertRaises(IntegrityError):
            self.submit(attachment=SimpleUploadedFile("proof.pdf", PDF_BYTES, "application/pdf"))
        self.assertFalse(EvidenceSubmission.objects.exists())
        self.assertFalse(any(path.is_file() for path in Path(self.tmp.name).rglob("*")))

    def test_return_requires_reason_and_resubmission_keeps_original_history(self):
        item = self.submit()
        with self.assertRaises(ValidationError):
            decide_evidence(self.hr, item.pk, action="return", expected_state=review_token(item))
        decide_evidence(self.hr, item.pk, action="return", expected_state=review_token(item), reason="Cần sửa ngày hiệu lực")
        item.refresh_from_db()
        self.assertFalse(Evidence.objects.filter(reference=item.reference).exists())
        response = self.client.get(self.submit_url + f"?previous={item.pk}")
        self.assertContains(response, item.reason)
        data = form_data(response.context["form"], reference="RESUBMITTED-NEW")
        data.pop("attachment", None)
        self.assertEqual(self.post(self.submit_url + f"?previous={item.pk}", data).status_code, 302)
        new = EvidenceSubmission.objects.get(previous_submission=item)
        self.assertEqual(new.status, EvidenceSubmission.Status.PENDING)
        self.assertEqual(new.reference, "RESUBMITTED-NEW")
        self.assertContains(self.client.get(self.profile_url), "Cần sửa ngày hiệu lực")
        with self.assertRaises(ValidationError):
            submit_evidence(self.user, expected_state=data["expected_state"], **self_values())

    def test_resubmission_keeps_previous_file_when_no_new_attachment(self):
        item = self.submit(attachment=SimpleUploadedFile("proof.pdf", PDF_BYTES, "application/pdf"))
        decide_evidence(self.hr, item.pk, action="return", expected_state=review_token(item), reason="Sửa dữ liệu")
        renewed = submit_evidence(self.user, expected_state=submission_token(self.employee, previous_submission=item.pk),
                                   **self_values(reference="KEPT-FILE"))
        self.assertEqual(renewed.attachment.name, item.attachment.name)
        self.assertEqual(renewed.attachment.read(), PDF_BYTES)
        renewed.attachment.close()

    def test_seed_repeat_preserves_self_entered_contacts(self):
        save_contact(self.user, phone="0123 456 789", contact_email="self@example.test", expected_state=contact_token(self.employee))
        output = StringIO()
        call_command("seed_demo", manager=self.manager.username, stdout=output)
        self.employee.refresh_from_db()
        self.assertIn("Created 0 records", output.getvalue())
        self.assertEqual((self.employee.phone, self.employee.contact_email), ("0123 456 789", "self@example.test"))

    def test_invalid_optional_ids_return_404_and_never_write(self):
        for value in ("abc", "-1", str(2**70)):
            for name in ("renewal", "previous"):
                with self.subTest(name=name, value=value):
                    self.assertEqual(self.client.get(self.submit_url + f"?{name}={value}").status_code, 404)
        self.assertFalse(EvidenceSubmission.objects.exists())

    def test_review_csrf_and_ifsg_professional_checks(self):
        item = self.submit(code="IFSG_NHAC")
        self.client.force_login(self.hr)
        response = self.client.get(self.review_url(item))
        data = {"action": "approve", "expected_state": response.context["form"]["expected_state"].value()}
        self.assertEqual(self.client.post(self.review_url(item), data).status_code, 403)
        response = self.post(self.review_url(item), data)
        self.assertIn("issuer_kind", response.context["form"].errors)
        response = self.post(self.review_url(item), data | {"issuer_kind": Evidence.IssuerKind.EMPLOYER})
        self.assertIn("participation_documented", response.context["form"].errors)
        self.assertEqual(self.post(self.review_url(item), data | {"issuer_kind": Evidence.IssuerKind.EMPLOYER, "participation_documented": "on"}).status_code, 302)
        item.refresh_from_db()
        self.assertTrue(item.approved_evidence.participation_documented)

    def test_changed_request_employee_catalog_and_evidence_conflict_with_open_review(self):
        item = self.submit()
        for model, pk, change in ((EvidenceSubmission, item.pk, {"issuer_name": "Đã sửa"}),
                                  (Employee, self.employee.pk, {"display_name": "Tên mới"}),
                                  (EvidenceType, item.evidence_type_id, {"expiry_required": False}),
                                  (Evidence, self.employee.evidence_set.first().pk, {"issuer_name": "Đã sửa bởi HR"})):
            item.refresh_from_db()
            token = review_token(item)
            model.objects.filter(pk=pk).update(**change)
            with self.subTest(model=model.__name__), self.assertRaises(ValidationError) as error:
                decide_evidence(self.hr, item.pk, action="approve", expected_state=token)
            self.assertEqual(error.exception.code, "REVIEW_CONFLICT")
        self.assertFalse(Evidence.objects.filter(reference=item.reference).exists())

    def test_home_branch_transfer_revokes_old_reviewer_and_grants_new_one(self):
        item = self.submit()
        token = review_token(item)
        Employee.objects.filter(pk=self.employee.pk).update(home_branch=self.cn02)
        with self.assertRaises(PermissionDenied):
            decide_evidence(self.hr, item.pk, action="approve", expected_state=token)
        item.refresh_from_db()
        decide_evidence(self.other_hr, item.pk, action="approve", expected_state=review_token(item))
        self.assertEqual(Evidence.objects.get(reference=item.reference).verified_by_id, self.other_hr.pk)

    def test_duplicate_reference_approval_and_failure_after_evidence_write_roll_back(self):
        first = self.submit()
        second = self.submit()
        decide_evidence(self.hr, first.pk, action="approve", expected_state=review_token(first))
        with self.assertRaises(ValidationError):
            decide_evidence(self.hr, second.pk, action="approve", expected_state=review_token(second))
        second.refresh_from_db()
        self.assertEqual(second.status, EvidenceSubmission.Status.PENDING)
        third = self.submit(reference="ROLLBACK-APPROVAL")
        before = list(Assignment.objects.values("pk", "state"))
        with patch.object(EvidenceSubmission, "save", side_effect=IntegrityError("injected after evidence")), self.assertRaises(IntegrityError):
            decide_evidence(self.hr, third.pk, action="approve", expected_state=review_token(third))
        self.assertFalse(Evidence.objects.filter(reference=third.reference).exists())
        third.refresh_from_db()
        self.assertEqual(third.status, EvidenceSubmission.Status.PENDING)
        self.assertEqual(before, list(Assignment.objects.values("pk", "state")))

    def test_home_counts_and_links_match_each_roles_visible_queue(self):
        item = self.submit()
        for actor in (self.hr2, self.hr):
            self.client.force_login(actor)
            home = self.client.get(reverse("lichca:home"))
            queue = self.client.get(reverse("lichca:evidence_queue"))
            self.assertEqual(home.context["review_dashboard"]["pending_count"], queue.context["pending_count"])
            self.assertContains(home, self.review_url(item))
        self.client.force_login(self.user)
        home = self.client.get(reverse("lichca:home"))
        self.assertContains(home, "Chưa có ca sắp tới")
        self.assertEqual(home.context["employee_dashboard"]["pending_profiles"], 1)
        self.assertNotIn("review_dashboard", home.context)

    def test_combined_role_keeps_personal_and_branch_navigation(self):
        ManagerBranch.objects.create(user=self.user, branch=self.shift.branch, role=ManagerBranch.Role.MANAGER)
        response = self.client.get(reverse("lichca:home"))
        for key in ("manager_dashboard", "review_dashboard", "employee_dashboard"):
            self.assertIn(key, response.context)
        for route in ("my_profile", "personal_schedule", "shift_list"):
            self.assertContains(response, reverse(f"lichca:{route}"))

    def test_empty_branch_still_exposes_its_empty_review_queue(self):
        self.client.force_login(self.other_hr)
        response = self.client.get(reverse("lichca:home"))
        self.assertEqual(response.context["review_dashboard"]["pending_count"], 0)
        self.assertContains(response, reverse("lichca:evidence_queue"))

    def test_approval_rechecks_published_roster_and_rollback_restores_blocked_state(self):
        with patch("lichca.services.timezone.now", return_value=datetime(2026, 11, 20, 8, tzinfo=UTC)):
            record = save_evidence(self.hr, self.employee.pk, **self_values(reference="PREVIOUS-VALID"))
            assignment, _ = assign_employee(self.manager, self.shift.code, self.employee.code)
            assign_employee(self.manager, self.shift.code, "NV05")
            shift = publish_shift(self.manager, self.shift.code)
            save_evidence(self.hr, self.employee.pk, evidence_id=record.pk, expected_state=evidence_edit_token(record),
                          **self_values(reference=record.reference, valid_until=date(2026, 11, 22)))
            assignment.refresh_from_db()
            self.assertEqual(assignment.state, Assignment.State.ACTION_REQUIRED)
            item = self.submit(reference="RESTORE-PUBLISHED")
            events_before = shift.events.count()
            with patch.object(EvidenceSubmission, "save", side_effect=IntegrityError("decision failure")), self.assertRaises(IntegrityError):
                decide_evidence(self.hr, item.pk, action="approve", expected_state=review_token(item))
            assignment.refresh_from_db()
            self.assertEqual(assignment.state, Assignment.State.ACTION_REQUIRED)
            self.assertEqual(shift.events.count(), events_before)
            self.assertFalse(Evidence.objects.filter(reference=item.reference).exists())
            item.refresh_from_db()
            decide_evidence(self.hr, item.pk, action="approve", expected_state=review_token(item))
            assignment.refresh_from_db()
            self.assertEqual(assignment.state, Assignment.State.ACTIVE)
            self.assertEqual(shift.events.count(), events_before + 1)


class EvidenceReviewConcurrencyTests(TransactionTestCase):
    def test_two_independent_reviewers_create_one_evidence(self):
        ScheduleGate.objects.get_or_create(pk=1)
        manager, shift = seed_ca01()
        hr = make_hr(shift.branch)
        user = get_user_model().objects.create_user("review_concurrent_nv02")
        employee = Employee.objects.get(code="NV02")
        employee.user = user
        employee.save(update_fields=["user"])
        item = submit_evidence(user, expected_state=submission_token(employee), **self_values())
        token = review_token(item)
        barrier = Barrier(2, timeout=20)

        def approve(actor_id):
            try:
                actor = get_user_model().objects.get(pk=actor_id)
                barrier.wait()
                decide_evidence(actor, item.pk, action="approve", expected_state=token)
                return "approved"
            except ValidationError as error:
                return error.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            second_hr = make_hr(shift.branch, username="concurrent_second_hr")
            results = list(pool.map(approve, [second_hr.pk, hr.pk]))
        self.assertCountEqual(results, ["approved", "SUBMISSION_ALREADY_DECIDED"])
        self.assertEqual(Evidence.objects.filter(reference=item.reference).count(), 1)
        item.refresh_from_db()
        self.assertEqual(item.status, EvidenceSubmission.Status.APPROVED)


class SelfServiceMigrationTests(TransactionTestCase):
    def test_upgrade_from_0006_keeps_existing_profiles_evidence_and_rosters(self):
        old = [("lichca", "0006_merge_assignment_codes")]
        target = [("lichca", "0007_employee_contact_email_employee_phone_and_more")]
        executor = MigrationExecutor(connection)
        try:
            executor.migrate(old)
            apps = executor.loader.project_state(old).apps
            user = apps.get_model("auth", "User").objects.create(username="old_profile_owner")
            branch = apps.get_model("lichca", "Branch").objects.create(code="MIG-SELF-CN", name="Mẫu cũ")
            employee = apps.get_model("lichca", "Employee").objects.create(code="MIG-SELF-NV", display_name="Hồ sơ trước nâng cấp", user=user,
                         home_branch=branch, started_on=date(2026, 1, 1), active=True)
            evidence_type = apps.get_model("lichca", "EvidenceType").objects.create(code="MIG-SELF-TYPE", name="Giấy mẫu", category="DOCUMENT", expiry_required=True)
            evidence = apps.get_model("lichca", "Evidence").objects.create(employee=employee, evidence_type=evidence_type,
                       issued_on=date(2026, 1, 1), valid_from=date(2026, 1, 1), valid_until=date(2026, 12, 31), reference="MIG-SELF-EV", verified_by=user)
            MigrationExecutor(connection).migrate(target)
            upgraded_apps = MigrationExecutor(connection).loader.project_state(target).apps
            upgraded = upgraded_apps.get_model("lichca", "Employee").objects.get(pk=employee.pk)
            self.assertEqual((upgraded.user_id, upgraded.display_name, upgraded.home_branch_id), (user.pk, employee.display_name, branch.pk))
            self.assertEqual((upgraded.phone, upgraded.contact_email), ("", ""))
            self.assertEqual(Evidence.objects.get(pk=evidence.pk).reference, "MIG-SELF-EV")
            self.assertFalse(EvidenceSubmission.objects.exists())
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
