import random
from locust import HttpUser, task, between


class MarketplaceUser(HttpUser):
    """
    Simulates concurrent marketplace traffic across all REST analytics,
    forecasting, benchmarking, and recommendation endpoints.
    """
    wait_time = between(0.01, 0.05)

    @task(5)
    def view_revenue_analytics(self):
        self.client.get("/analytics/revenue", name="/analytics/revenue")

    @task(4)
    def view_vendor_performance(self):
        self.client.get("/analytics/vendor-performance", name="/analytics/vendor-performance")

    @task(4)
    def view_marketplace_benchmarks(self):
        self.client.get("/analytics/benchmark", name="/analytics/benchmark")

    @task(3)
    def view_customer_analytics(self):
        self.client.get("/analytics/customers", name="/analytics/customers")

    @task(3)
    def view_demand_forecast(self):
        month = random.randint(1, 12)
        self.client.get(f"/forecast/{month}", name="/forecast/{month}")

    @task(3)
    def view_recommendations(self):
        customer_id = random.randint(1, 150)
        self.client.get(f"/recommend/{customer_id}", name="/recommend/{customer_id}")

    @task(1)
    def health_check(self):
        self.client.get("/health", name="/health")

