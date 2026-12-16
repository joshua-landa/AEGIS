
import pytest

from location_search import get_state_pattern


@pytest.mark.parametrize(
    "location",
    [
        "California",
        "Florida",
        "Texas",
        "New York"
    ]
)
def test_valid_state(location):

    result = get_state_pattern(location)

    assert isinstance(result, str)
    assert result.strip()


def test_unknown_location():

    result = get_state_pattern(
        "NonexistentLocationXYZ"
    )

    assert not result


def test_empty_location():

    result = get_state_pattern("")

    assert not result
