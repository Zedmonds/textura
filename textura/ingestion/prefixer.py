import logging

# Configure basic logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class Prefixer:
    """
    Prepends task-specific instructions to text chunks.
    """

    SCHEME_INSTRUCTIONS = {
        "dewey": "Classify the following text according to the Dewey Decimal system: ",
        "lcc": "Classify the following text according to the Library of Congress Classification system: ",
        # Add more schemes and their instructions here as needed
    }

    def __init__(self):
        pass

    def prime_text(self, text: str, scheme: str) -> str:
        """
        Prepends a task-specific instruction to the given text based on the scheme.

        Args:
            text: The input text chunk.
            scheme: The classification scheme (e.g., "dewey", "lcc").

        Returns:
            The text chunk with the prepended instruction.
            Returns the original text if the scheme is not recognized or text is empty.
        """
        if not text:
            logging.warning("Prefixer received empty text. Returning original text.")
            return text

        instruction = self.SCHEME_INSTRUCTIONS.get(scheme.lower())

        if not instruction:
            logging.warning(
                f"Prefixer received unrecognized scheme: '{scheme}'. Returning original text."
            )
            return text

        return f"{instruction}{text}"


if __name__ == "__main__":
    # Example Usage
    prefixer = Prefixer()

    sample_text_dewey = "This is a document about library science."
    scheme_dewey = "dewey"
    primed_text_dewey = prefixer.prime_text(sample_text_dewey, scheme_dewey)
    logging.info(f"Original (Dewey): '{sample_text_dewey}'")
    logging.info(f"Primed (Dewey): '{primed_text_dewey}'")

    sample_text_lcc = "An interesting article on the history of computing."
    scheme_lcc = "lcc"
    primed_text_lcc = prefixer.prime_text(sample_text_lcc, scheme_lcc)
    logging.info(f"Original (LCC): '{sample_text_lcc}'")
    logging.info(f"Primed (LCC): '{primed_text_lcc}'")

    sample_text_unknown = "Some text with an unknown scheme."
    scheme_unknown = "custom_unknown"
    primed_text_unknown = prefixer.prime_text(sample_text_unknown, scheme_unknown)
    logging.info(f"Original (Unknown): '{sample_text_unknown}'")
    logging.info(f"Primed (Unknown): '{primed_text_unknown}'")

    empty_text = ""
    primed_empty_text = prefixer.prime_text(empty_text, "dewey")
    logging.info(f"Original (Empty): '{empty_text}'")
    logging.info(f"Primed (Empty): '{primed_empty_text}'")
