import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

import api
import database


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(self.tempdir.name) / "test.db"
        database.init_db()

    def tearDown(self):
        self.tempdir.cleanup()

    def _approved_job(self) -> int:
        business_id = database.save_business(
            {
                "owner_id": 200,
                "owner_username": "employer",
                "name": "ServiGo Test",
                "phone": "88000000",
                "location": "Улаанбаатар",
            }
        )
        database.set_business_status(business_id, "approved", True)
        job_id = database.add_job(
            {
                "employer_id": 200,
                "business_id": business_id,
                "title": "Flutter хөгжүүлэгч",
                "category": "💻 IT",
                "salary": "3,500,000₮",
                "location": "Улаанбаатар",
                "schedule": "Бүтэн цаг",
                "job_type": "full_time",
                "requirements": "Flutter туршлагатай",
            }
        )
        database.set_job_status(job_id, "approved")
        return job_id

    def test_health(self):
        self.assertEqual(api.health()["status"], "ok")

    def test_list_jobs_returns_only_approved_jobs(self):
        job_id = self._approved_job()

        response = api.list_jobs(
            job_type=None, category=None, search=None, limit=20, offset=0
        )

        self.assertEqual(response["count"], 1)
        self.assertEqual(response["items"][0]["id"], job_id)
        self.assertEqual(response["total"], 1)
        self.assertFalse(response["has_more"])

    def test_search_jobs_and_list_categories(self):
        job_id = self._approved_job()

        response = api.list_jobs(
            job_type=None, category=None, search="Flutter", limit=20, offset=0
        )
        no_match = api.list_jobs(
            job_type=None, category=None, search="Нягтлан", limit=20, offset=0
        )

        self.assertEqual(response["items"][0]["id"], job_id)
        self.assertEqual(no_match["total"], 0)
        self.assertEqual(api.list_job_categories()["items"], ["💻 IT"])

    def test_missing_job_is_404(self):
        with self.assertRaises(HTTPException) as raised:
            api.get_job(999)
        self.assertEqual(raised.exception.status_code, 404)

    def test_public_job_does_not_expose_contact_or_internal_owner_ids(self):
        job_id = self._approved_job()

        response = api.get_job(job_id)

        self.assertNotIn("business_phone", response)
        self.assertNotIn("employer_id", response)
        self.assertNotIn("business_id", response)
        self.assertNotIn("channel_message_id", response)

    def test_authenticated_profile_job_and_match_flow(self):
        seeker = api.save_my_seeker(
            api.SeekerInput(
                full_name="Test Applicant",
                profession="Flutter developer",
                location="Улаанбаатар",
                desired_salary="3,000,000",
                phone="99112233",
                experience="2 years",
            ),
            user_id=100,
        )
        self.assertEqual(seeker["status"], "pending")
        database.set_seeker_status(100, "approved")

        business = api.save_my_business(
            api.BusinessInput(
                name="Test LLC",
                category="IT",
                phone="77112233",
                location="Улаанбаатар",
                description="Mobile software company",
            ),
            user_id=200,
        )
        database.set_business_status(int(business["id"]), "approved", True)
        job = api.create_my_job(
            api.JobInput(
                title="Flutter developer",
                category="IT",
                salary="3,500,000",
                location="Улаанбаатар",
                schedule="Full time",
                job_type="full_time",
                requirements="Flutter experience",
            ),
            user_id=200,
        )
        database.set_job_status(int(job["id"]), "approved")

        match = api.create_job_match(int(job["id"]), user_id=100)
        connected = api.decide_match(
            int(match["id"]), api.MatchDecision(accepted=True), user_id=200
        )

        self.assertEqual(connected["status"], "connected")
        self.assertEqual(connected["applicant_phone"], "99112233")
        self.assertEqual(connected["employer_phone"], "77112233")


if __name__ == "__main__":
    unittest.main()
