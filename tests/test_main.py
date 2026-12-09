import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_200() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


@pytest.mark.parametrize(
    ("firstname", "lastname"),
    [
        pytest.param("John", "Doe", id="simple"),
        pytest.param("Jérôme", "Bernard", id="accents"),
        pytest.param("John!", "Doe@", id="special-chars"),
        pytest.param("J" * 100, "D" * 100, id="max-length"),
    ],
)
def test_hello_valid(firstname: str, lastname: str) -> None:
    response = client.get(
        "/hello", params={"firstname": firstname, "lastname": lastname}
    )
    assert response.status_code == 200
    assert response.json() == {"message": f"hello world {firstname} {lastname}"}


@pytest.mark.parametrize(
    ("params", "field", "error_type"),
    [
        pytest.param(
            {"lastname": "Doe"}, "firstname", "missing", id="firstname-missing"
        ),
        pytest.param(
            {"firstname": "John"}, "lastname", "missing", id="lastname-missing"
        ),
        pytest.param(
            {"firstname": "", "lastname": "Doe"},
            "firstname",
            "string_too_short",
            id="firstname-empty",
        ),
        pytest.param(
            {"firstname": "John", "lastname": ""},
            "lastname",
            "string_too_short",
            id="lastname-empty",
        ),
        pytest.param(
            {"firstname": "  ", "lastname": "Doe"},
            "firstname",
            "string_pattern_mismatch",
            id="firstname-spaces",
        ),
        pytest.param(
            {"firstname": "John", "lastname": "  "},
            "lastname",
            "string_pattern_mismatch",
            id="lastname-spaces",
        ),
        pytest.param(
            {"firstname": "J" * 101, "lastname": "Doe"},
            "firstname",
            "string_too_long",
            id="firstname-too-long",
        ),
        pytest.param(
            {"firstname": "John", "lastname": "D" * 101},
            "lastname",
            "string_too_long",
            id="lastname-too-long",
        ),
    ],
)
def test_hello_invalid(params: dict[str, str], field: str, error_type: str) -> None:
    response = client.get("/hello", params=params)
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert len(errors) == 1
    assert errors[0]["loc"] == ["query", field]
    assert errors[0]["type"] == error_type


def test_hello_rejects_post() -> None:
    response = client.post("/hello", params={"firstname": "John", "lastname": "Doe"})
    assert response.status_code == 405
