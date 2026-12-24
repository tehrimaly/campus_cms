"""Automated test cases. Run:  python -m unittest tests/test_app.py -v"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as cms


class CMSTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        cms.app.config.update(DATABASE=self.tmp.name, TESTING=True)
        cms.init_db()
        self.c = cms.app.test_client()

    def tearDown(self):
        os.unlink(self.tmp.name)

    def register_login(self, email="ali@campus.edu"):
        self.c.post("/register", data=dict(full_name="Ali", email=email, password="secret1"))
        return self.c.post("/login", data=dict(email=email, password="secret1"),
                           follow_redirects=True)

    def good_complaint(self):
        return self.c.post("/complaints/new", data=dict(
            category_id=1, title="Projector broken", location="Room 12",
            priority="High", description="Projector will not turn on"),
            follow_redirects=True)

    # TC-01 positive: student registers and logs in
    def test_01_register_and_login(self):
        r = self.register_login()
        self.assertIn(b"My Complaints", r.data)

    # TC-02 positive: student submits a valid complaint
    def test_02_submit_valid_complaint(self):
        self.register_login()
        r = self.good_complaint()
        self.assertIn(b"submitted", r.data)
        self.assertIn(b"Projector broken", r.data)

    # TC-03 NEGATIVE: empty title and description are rejected
    def test_03_submit_invalid_complaint(self):
        self.register_login()
        r = self.c.post("/complaints/new", data=dict(
            category_id=1, title="", location="Room 1", priority="Low", description=""),
            follow_redirects=True)
        self.assertIn(b"Title is required", r.data)
        self.assertIn(b"Description is required", r.data)

    # TC-04 positive: admin updates status and history is recorded
    def test_04_admin_updates_status(self):
        self.register_login()
        self.good_complaint()
        self.c.get("/logout")
        self.c.post("/login", data=dict(email="admin@campus.edu", password="admin123"))
        r = self.c.post("/admin/complaints/1/status",
                        data=dict(status="In Progress", remark="Technician sent"),
                        follow_redirects=True)
        self.assertIn(b"moved to In Progress", r.data)
        self.assertIn(b"Technician sent", r.data)

    # TC-05 NEGATIVE: student cannot open the admin page
    def test_05_student_blocked_from_admin(self):
        self.register_login()
        self.assertEqual(self.c.get("/admin").status_code, 403)

    # TC-06 NEGATIVE: wrong password rejected
    def test_06_wrong_password(self):
        self.register_login()
        self.c.get("/logout")
        r = self.c.post("/login", data=dict(email="ali@campus.edu", password="nope"))
        self.assertIn(b"Wrong email or password", r.data)

    # TC-07 positive: summary counts are correct
    def test_07_summary_counts(self):
        self.register_login()
        self.good_complaint()
        self.good_complaint()
        self.c.get("/logout")
        self.c.post("/login", data=dict(email="admin@campus.edu", password="admin123"))
        self.c.post("/admin/complaints/1/status", data=dict(status="Resolved"))
        r = self.c.get("/admin/summary")
        self.assertIn(b"Resolved (50.0%)", r.data)
        self.assertIn(b"complaint_summary.csv", self.c.get("/admin/summary.csv").headers["Content-Disposition"].encode())

    # TC-08 NEGATIVE: student cannot view another student's complaint
    def test_08_privacy_between_students(self):
        self.register_login("a@campus.edu")
        self.good_complaint()
        self.c.get("/logout")
        self.register_login("b@campus.edu")
        self.assertEqual(self.c.get("/complaints/1").status_code, 403)


if __name__ == "__main__":
    unittest.main()
