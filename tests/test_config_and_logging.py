import json
import logging

import pytest

from app.core.config import Settings
from app.core.logging import JsonFormatter


def make_settings(**env: str) -> Settings:
    return Settings(_env_file=None, **env)  # type: ignore[call-arg]


def test_allowed_user_ids_parsed_from_comma_separated_string() -> None:
    assert make_settings(bot_token="x", allowed_user_ids="1, 2,3").allowed_user_ids == [1, 2, 3]


def test_allowed_user_ids_empty_string_means_everyone() -> None:
    assert make_settings(bot_token="x", allowed_user_ids="").allowed_user_ids == []


def test_unknown_timezone_rejected() -> None:
    with pytest.raises(ValueError):
        make_settings(bot_token="x", default_timezone="Mars/Olympus")


def test_currency_is_uppercased() -> None:
    assert make_settings(bot_token="x", default_currency="kzt").default_currency == "KZT"


def test_json_formatter_includes_extra_fields() -> None:
    record = logging.LogRecord("t", logging.INFO, "f", 1, "saved %s", ("expense",), None)
    record.user_id = 42
    data = json.loads(JsonFormatter().format(record))
    assert data["msg"] == "saved expense"
    assert data["user_id"] == 42
