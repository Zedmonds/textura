import json
from pathlib import Path

import numpy as np
import pytest

from textura.classification.classifier import NearestAnchorClassifier

# Define a directory for test artifacts
TEST_ARTIFACTS_DIR = Path(__file__).parent / "_test_classifier_artifacts"


@pytest.fixture(scope="session", autouse=True)
def manage_test_artifacts_dir():
    # Setup: Create the directory before tests run
    TEST_ARTIFACTS_DIR.mkdir(exist_ok=True)
    yield
    # Teardown: Remove the directory after tests run
    # shutil.rmtree(TEST_ARTIFACTS_DIR) # Keep artifacts for inspection for now


@pytest.fixture
def dummy_anchors_data():
    return {
        "anchor1": [1.0, 0.0, 0.0],
        "anchor2": [0.0, 1.0, 0.0],
        "anchor3": [0.0, 0.0, 1.0],
        "anchor4": [-1.0, 0.0, 0.0],  # Opposite of anchor1
    }


@pytest.fixture
def dummy_anchors_file(dummy_anchors_data):
    file_path = TEST_ARTIFACTS_DIR / "test_anchors.json"
    with open(file_path, "w") as f:
        json.dump(dummy_anchors_data, f)
    return file_path


@pytest.fixture
def empty_anchors_file():
    file_path = TEST_ARTIFACTS_DIR / "empty_anchors.json"
    with open(file_path, "w") as f:
        json.dump({}, f)
    return file_path


@pytest.fixture
def classifier_with_dict_anchors(dummy_anchors_data):
    classifier = NearestAnchorClassifier()
    classifier.load_anchors_from_dict(dummy_anchors_data, scheme="test_scheme")
    return classifier


@pytest.fixture
def classifier_with_file_anchors(dummy_anchors_file):
    # Test loading via constructor
    return NearestAnchorClassifier(anchors_file_path=dummy_anchors_file)


# --- Tests for load_anchors_from_dict ---
def test_load_anchors_from_dict_success(dummy_anchors_data):
    classifier = NearestAnchorClassifier()
    classifier.load_anchors_from_dict(dummy_anchors_data, scheme="test_dict_scheme")
    assert len(classifier.anchors) == len(dummy_anchors_data)
    assert len(classifier.anchor_labels) == len(dummy_anchors_data)
    assert classifier.anchor_matrix is not None
    anchor1_vector = dummy_anchors_data["anchor1"]
    assert classifier.anchor_matrix.shape == (
        len(dummy_anchors_data),
        len(anchor1_vector),
    )
    assert "anchor1" in classifier.anchor_labels
    assert np.array_equal(classifier.anchors["anchor1"], np.array(anchor1_vector))


def test_load_anchors_from_dict_empty():
    classifier = NearestAnchorClassifier()  # Fresh classifier
    classifier.load_anchors_from_dict({}, scheme="empty_scheme")
    assert not classifier.anchors
    assert not classifier.anchor_labels
    assert classifier.anchor_matrix is None


# --- Tests for load_anchors_from_file ---
def test_load_anchors_from_file_success(dummy_anchors_file, dummy_anchors_data):
    classifier = NearestAnchorClassifier()
    classifier.load_anchors_from_file(dummy_anchors_file)  # Test loading via method
    assert len(classifier.anchors) == len(dummy_anchors_data)
    assert "anchor1" in classifier.anchor_labels
    assert np.array_equal(
        classifier.anchors["anchor1"], np.array(dummy_anchors_data["anchor1"])
    )


def test_load_anchors_from_file_via_constructor(dummy_anchors_file, dummy_anchors_data):
    # Test loading via constructor
    classifier = NearestAnchorClassifier(anchors_file_path=dummy_anchors_file)
    assert len(classifier.anchors) == len(dummy_anchors_data)
    assert "anchor2" in classifier.anchor_labels
    assert np.array_equal(
        classifier.anchors["anchor2"], np.array(dummy_anchors_data["anchor2"])
    )


def test_load_anchors_from_file_not_found():
    classifier = NearestAnchorClassifier()
    non_existent_file = TEST_ARTIFACTS_DIR / "non_existent_anchors.json"
    with pytest.raises(FileNotFoundError):
        classifier.load_anchors_from_file(non_existent_file)


def test_load_anchors_from_file_malformed_json():
    classifier = NearestAnchorClassifier()
    malformed_file = TEST_ARTIFACTS_DIR / "malformed.json"
    malformed_file.write_text("this is not json")
    with pytest.raises(ValueError, match="Malformed JSON"):
        classifier.load_anchors_from_file(malformed_file)


def test_load_anchors_from_empty_file(empty_anchors_file):
    classifier = NearestAnchorClassifier()
    # Should log warning and result in empty anchors
    classifier.load_anchors_from_file(empty_anchors_file)
    assert not classifier.anchors
    assert not classifier.anchor_labels
    assert classifier.anchor_matrix is None


# --- Tests for classify method ---
@pytest.mark.parametrize(
    "classifier_fixture_name",
    ["classifier_with_dict_anchors", "classifier_with_file_anchors"],
)
def test_classify_closest_anchor(request, classifier_fixture_name, dummy_anchors_data):
    classifier = request.getfixturevalue(classifier_fixture_name)

    embedding_anchor1 = np.array(dummy_anchors_data["anchor1"])
    label, score = classifier.classify(embedding_anchor1)
    assert label == "anchor1"
    assert score == pytest.approx(1.0)

    embedding_close_to_anchor2 = np.array([0.01, 0.99, 0.0])
    label, score = classifier.classify(embedding_close_to_anchor2)
    assert label == "anchor2"
    assert score > 0.95

    embedding_opposite_anchor1 = np.array([-1.0, 0.0, 0.0])  # This is anchor4
    label, score = classifier.classify(embedding_opposite_anchor1)
    assert label == "anchor4"
    assert score == pytest.approx(1.0)

    # Normalized vector between anchor1 and anchor2
    embedding_equidistant = np.array([0.70710678, 0.70710678, 0.0])
    label, score = classifier.classify(embedding_equidistant)
    assert label in ["anchor1", "anchor2"]  # Tie-breaking means either is fine
    assert score == pytest.approx(0.70710678)  # cos(45 degrees)


@pytest.mark.parametrize(
    "classifier_fixture_name",
    ["classifier_with_dict_anchors", "classifier_with_file_anchors"],
)
def test_classify_dimensionality_mismatch(request, classifier_fixture_name):
    classifier = request.getfixturevalue(classifier_fixture_name)
    embedding_wrong_dim = np.array([1.0, 0.0])  # Anchors are 3D
    label, score = classifier.classify(embedding_wrong_dim)
    assert label is None
    assert score is None


@pytest.mark.parametrize(
    "classifier_fixture_name",
    ["classifier_with_dict_anchors", "classifier_with_file_anchors"],
)
def test_classify_invalid_embedding(request, classifier_fixture_name):
    classifier = request.getfixturevalue(classifier_fixture_name)

    label, score = classifier.classify(np.array([]))  # Empty array
    assert label is None
    assert score is None

    with pytest.raises(TypeError):  # Invalid type
        classifier.classify(None)  # type: ignore


def test_classify_no_anchors_loaded():
    classifier = NearestAnchorClassifier()  # No anchors loaded
    embedding = np.array([1.0, 0.0, 0.0])
    label, score = classifier.classify(embedding)
    assert label is None
    assert score is None


def test_classify_with_empty_anchors_file_loaded(empty_anchors_file):
    classifier = NearestAnchorClassifier(anchors_file_path=empty_anchors_file)
    embedding = np.array([1.0, 0.0, 0.0])
    label, score = classifier.classify(embedding)
    assert label is None
    assert score is None


# To run these tests:
# pytest tests/classification/test_classifier.py
