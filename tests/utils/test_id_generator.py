import re

from textura.utils.id_generator import IDGenerator


def test_generate_id_unique() -> None:
    gen = IDGenerator()
    first = gen.generate_id()
    second = gen.generate_id()
    assert first != second
    uuid_regex = re.compile(r"^[0-9a-fA-F-]{36}$")
    assert uuid_regex.match(first)
    assert uuid_regex.match(second)

