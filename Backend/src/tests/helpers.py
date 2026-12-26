ADMIN_EMAIL = "admin@example.com"
USER_EMAIL = "user@example.com"


def assert_error(response, status_code: int, error_code: str) -> None:
    assert (response.status_code, response.json()["error_code"]) == (status_code, error_code)
