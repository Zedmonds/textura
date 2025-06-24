import pytest

from textura.ingestion.prefixer import Prefixer


@pytest.fixture
def prefixer():
    return Prefixer()


def test_prime_text_dewey(prefixer):
    text = "This is a test document."
    scheme = "dewey"
    expected_instruction = (
        "Classify the following text according to the Dewey Decimal system: "
    )
    expected_output = f"{expected_instruction}{text}"
    assert prefixer.prime_text(text, scheme) == expected_output


def test_prime_text_lcc(prefixer):
    text = "Another test document."
    scheme = "lcc"
    expected_instruction = (
        "Classify the following text according to the Library of Congress "
        "Classification system: "
    )
    expected_output = f"{expected_instruction}{text}"
    assert prefixer.prime_text(text, scheme) == expected_output


def test_prime_text_unknown_scheme(prefixer):
    text = "Text for an unknown scheme."
    scheme = "unknown_scheme"
    # Expect original text back as scheme is not defined
    assert prefixer.prime_text(text, scheme) == text


def test_prime_text_empty_text(prefixer):
    text = ""
    scheme = "dewey"
    # Expect original empty text back
    assert prefixer.prime_text(text, scheme) == text


def test_prime_text_case_insensitivity_scheme(prefixer):
    text = "Case sensitivity test."
    scheme_dewey_upper = "DEWEY"
    scheme_dewey_lower = "dewey"
    expected_instruction = (
        "Classify the following text according to the Dewey Decimal system: "
    )
    expected_output = f"{expected_instruction}{text}"
    assert prefixer.prime_text(text, scheme_dewey_upper) == expected_output
    assert prefixer.prime_text(text, scheme_dewey_lower) == expected_output


def test_scheme_instructions_exist(prefixer):
    # Check that the default schemes are present
    assert "dewey" in prefixer.SCHEME_INSTRUCTIONS
    assert "lcc" in prefixer.SCHEME_INSTRUCTIONS


# To run these tests, navigate to the project root and run:
# pytest tests/ingestion/test_prefixer.py
