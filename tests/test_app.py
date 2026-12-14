
import os
import pytest

# Use the isolated test database.
# Jenkins can override this connection through its environment.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://freshmart_test:test_password_123@localhost:5433/freshmart_test"
)

from app.app import app, Branch


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.app_context():
        branch = Branch.query.order_by(Branch.id).first()
        assert branch is not None, "No test branch found"

        branch_id = branch.id

    with app.test_client() as test_client:
        with test_client.session_transaction() as session:
            session["branch_id"] = branch_id

        yield test_client


def test_branch_selection_page(client):
    response = client.get("/select-branch")
    assert response.status_code == 200


def test_homepage(client):
    response = client.get("/")
    assert response.status_code == 200


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_products_page(client):
    response = client.get("/products")
    assert response.status_code == 200


def test_customers_page(client):
    response = client.get("/customers")
    assert response.status_code == 200


def test_suppliers_page(client):
    response = client.get("/suppliers")
    assert response.status_code == 200


def test_reports_page(client):
    response = client.get("/reports")
    assert response.status_code == 200
