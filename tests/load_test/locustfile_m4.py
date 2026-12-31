"""
Milestone 4 Locust load test profile targeting /executive and /system-status endpoints.
Run manually with:
  locust -f tests/load_test/locustfile_m4.py --headless -u 500 -r 25 -t 60s --host http://127.0.0.1:8000 --csv reports/locust
"""

from locust import HttpUser, task, between


class ExecutiveLoadUser(HttpUser):
    """Simulates high-concurrency load against /executive and /system-status."""
    wait_time = between(0.05, 0.2)

    @task(4)
    def get_executive(self):
        self.client.get("/executive", name="/executive")

    @task(1)
    def get_system_status(self):
        self.client.get("/system-status", name="/system-status")

