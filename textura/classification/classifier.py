import json
import logging
from pathlib import Path
from typing import Tuple

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# Configure basic logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class NearestAnchorClassifier:
    """
    Classifies embeddings by finding the nearest anchor vector from a predefined set.
    """

    def __init__(self, anchors_file_path: Path | str | None = None):
        """
        Initializes the NearestAnchorClassifier.

        Args:
            anchors_file_path: Path to a JSON file containing anchor vectors.
                               If None, anchors must be loaded via load_anchors_from_dict or load_anchors_from_file.
        """
        self.anchors: dict[str, np.ndarray] = {}
        self.anchor_labels: list[str] = []
        self.anchor_matrix: np.ndarray | None = None

        if anchors_file_path:
            self.load_anchors_from_file(Path(anchors_file_path))

    def load_anchors_from_dict(self, anchors_dict: dict[str, list[float]], scheme: str):
        """
        Loads anchor vectors from a dictionary.

        Args:
            anchors_dict: A dictionary where keys are anchor labels (shelf_ids)
                          and values are the corresponding vector embeddings (as lists of floats).
            scheme: The classification scheme these anchors belong to (for logging/metadata purposes).
        """
        if not anchors_dict:
            logging.error(f"Anchor dictionary for scheme '{scheme}' is empty.")
            self.anchors = {}
            self.anchor_labels = []
            self.anchor_matrix = None
            return

        self.anchors = {
            label: np.array(vector) for label, vector in anchors_dict.items()
        }
        self.anchor_labels = list(self.anchors.keys())
        self.anchor_matrix = np.array(list(self.anchors.values()))
        logging.info(
            f"Loaded {len(self.anchor_labels)} anchor vectors for scheme '{scheme}'. Matrix shape: {self.anchor_matrix.shape}"
        )

    def load_anchors_from_file(self, file_path: Path):
        """
        Loads anchor vectors from a JSON file.
        The JSON file itself should be a dictionary where keys are anchor labels (shelf_ids)
        and values are the corresponding vector embeddings (as lists of floats).

        Args:
            file_path: Path to the JSON file.

        Raises:
            FileNotFoundError: If the file_path does not exist.
            ValueError: If the JSON file is malformed or does not contain expected structure.
        """
        logging.info(f"Attempting to load anchor vectors from: {file_path}")
        if not file_path.exists():
            logging.error(f"Anchor file not found: {file_path}")
            raise FileNotFoundError(f"Anchor file not found: {file_path}")

        try:
            with open(file_path, "r") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            logging.error(f"Error decoding JSON from anchor file {file_path}: {e}")
            raise ValueError(f"Malformed JSON in anchor file {file_path}: {e}") from e

        if not isinstance(data, dict) or not data:
            # Allow empty dictionary to mean no anchors for this scheme, log warning
            logging.warning(
                f"Anchor file {file_path} is empty or not a dictionary. No anchors will be loaded."
            )
            self.anchors = {}
            self.anchor_labels = []
            self.anchor_matrix = None
            return

        self.anchors = {label: np.array(vector) for label, vector in data.items()}
        if not self.anchors:
            logging.warning(
                f"No anchors loaded from {file_path}. The file might be empty or incorrectly formatted."
            )
            self.anchor_labels = []
            self.anchor_matrix = None
            return

        self.anchor_labels = list(self.anchors.keys())
        self.anchor_matrix = np.array(list(self.anchors.values()))
        logging.info(
            f"Loaded {len(self.anchor_labels)} anchor vectors from {file_path}. Matrix shape: {self.anchor_matrix.shape if self.anchor_matrix is not None else 'N/A'}"
        )

    def classify(self, embedding: np.ndarray) -> Tuple[str | None, float | None]:
        """
        Classifies a single embedding by finding the nearest anchor vector using cosine similarity.

        Args:
            embedding: A numpy array representing the text embedding.

        Returns:
            A tuple containing the label (shelf_id) of the nearest anchor and the
            cosine similarity score. Returns (None, None) if no anchors are loaded
            or if the input embedding is invalid.
        """
        if (
            self.anchor_matrix is None
            or not self.anchor_labels
            or self.anchor_matrix.size == 0
        ):
            logging.warning(
                "No anchor vectors loaded or anchor matrix is empty. Cannot classify."
            )
            return None, None

        if not isinstance(embedding, np.ndarray):  # Check type first
            logging.error(
                f"Invalid input embedding type: {type(embedding)}. Must be a numpy array."
            )
            raise TypeError(
                f"Input embedding must be a numpy array, got {type(embedding)}"
            )

        if embedding.ndim == 0:  # Check if array is empty (e.g. np.array([]))
            logging.warning("Input embedding is an empty numpy array.")
            return None, None

        # Ensure embedding is 2D for cosine_similarity
        embedding_2d = embedding.reshape(1, -1)

        if self.anchor_matrix.shape[1] != embedding_2d.shape[1]:
            logging.warning(
                f"Dimensionality mismatch: Anchor vectors have dimension {self.anchor_matrix.shape[1]}, "
                f"input embedding has dimension {embedding_2d.shape[1]}."
            )
            return None, None

        sim = cosine_similarity(
            embedding_2d, self.anchor_matrix
        )  # Shape: (1, num_anchors)

        nearest_anchor_idx = np.argmax(sim[0])
        max_similarity_score = sim[0][nearest_anchor_idx]

        nearest_anchor_label = self.anchor_labels[nearest_anchor_idx]

        return nearest_anchor_label, float(max_similarity_score)


# Example usage (mainly for testing purposes if run directly)
if __name__ == "__main__":
    logging.info("NearestAnchorClassifier example usage:")

    # Create a dummy anchors file
    dummy_anchors_data_example = {
        "100.general": [0.1, 0.2, 0.3, 0.4],
        "200.philosophy": [0.5, 0.6, 0.7, 0.8],
        "300.social_sciences": [-0.1, -0.2, -0.3, -0.4],
    }
    dummy_anchors_file_example = Path("_test_dummy_anchors_classifier_main.json")
    with open(dummy_anchors_file_example, "w") as f:
        json.dump(dummy_anchors_data_example, f)

    classifier_example = NearestAnchorClassifier()
    try:
        classifier_example.load_anchors_from_file(dummy_anchors_file_example)

        if classifier_example.anchor_matrix is not None:
            sample_embedding_1 = np.array(
                [0.15, 0.25, 0.35, 0.45]
            )  # Closer to 100.general
            label1, score1 = classifier_example.classify(sample_embedding_1)
            logging.info(
                f"Embedding 1 classified as: {label1} with score: {score1:.4f}"
            )

            sample_embedding_2 = np.array(
                [-0.05, -0.15, -0.25, -0.35]
            )  # Closer to 300.social_sciences
            label2, score2 = classifier_example.classify(sample_embedding_2)
            logging.info(
                f"Embedding 2 classified as: {label2} with score: {score2:.4f}"
            )

            sample_embedding_3 = np.array(
                [0.0, 0.0, 0.0, 0.0]
            )  # Equidistant? Or first max.
            label3, score3 = classifier_example.classify(sample_embedding_3)
            logging.info(
                f"Embedding 3 classified as: {label3} with score: {score3:.4f}"
            )

            # Test with different dimension
            sample_embedding_wrong_dim = np.array([0.1, 0.2, 0.3])
            label_wrong, score_wrong = classifier_example.classify(
                sample_embedding_wrong_dim
            )
            logging.info(
                f"Embedding Wrong Dim classified as: {label_wrong} with score: {score_wrong}"
            )
        else:
            logging.error("Failed to load anchors for example in main.")

    except Exception as e:
        logging.error(f"Error in example usage: {e}", exc_info=True)
    finally:
        if dummy_anchors_file_example.exists():
            dummy_anchors_file_example.unlink()  # Clean up
