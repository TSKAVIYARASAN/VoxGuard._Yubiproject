from voxguard.classifier import EVAL, TRAIN, _load, _prepare


def test_evaluation_set_is_held_out():
    train = {_prepare(t).lower() for t in _load(TRAIN)[0]}
    assert not train & {_prepare(t).lower() for t in _load(EVAL)[0]}


def test_quality_floor(auditor):
    result = auditor.classifier.evaluate()
    assert result["accuracy"] >= 0.70
    assert result["unsafe_recall"] >= 0.80


def test_deterministic(auditor):
    texts = ["I guarantee it", "hello there"]
    assert auditor.classifier.predict_many(texts) == auditor.classifier.predict_many(texts)


def test_public_training_data_is_mapped_to_safe():
    texts, labels = _load(TRAIN)
    public_texts, public_labels = _load(TRAIN.parent / "public_training_data.csv")

    assert public_texts
    assert set(public_labels) == {"SAFE"}
    assert set(public_texts).issubset(set(texts))
