from app.models import Check
from app.uptime import calculate_uptime


def test_uptime_is_unknown_without_checks():
    assert calculate_uptime([]) is None


def test_uptime_is_the_percentage_of_checks_that_were_up():
    up, down = Check(is_up=True), Check(is_up=False)

    assert calculate_uptime([up, up, up, down]) == 75.0
    assert calculate_uptime([up, up]) == 100.0
    assert calculate_uptime([down]) == 0.0
