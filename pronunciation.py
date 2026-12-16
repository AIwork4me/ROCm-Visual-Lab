"""Import the approved minimal_correction dictionary without legacy overrides."""

import hashlib
import json

from voice import rewrite


def _label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a non-empty term or pronunciation")
    return value


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if _label(key) in result:
            raise ValueError(f"Duplicate key: {key}")
        result[key] = value
    return result


def _labels(values):
    if not isinstance(values, list) or len(set(map(_label, values))) != len(values):
        raise ValueError("Expected a list of distinct terms")
    return values


def _mapping(data):
    if not isinstance(data, dict):
        raise TypeError("Expected a pronunciation mapping")
    return data


def _rules(data):
    return {key: _label(value) for key, value in _mapping(data).items()}


def _confirmed(data):
    if not isinstance(data, dict) or not data:
        raise ValueError("Expected a non-empty pronunciation dictionary")
    alternatives = {
        "verified_alternatives",
        "rejected_alternatives",
        "untested_alternatives",
    }
    required = {
        "version",
        "strategy",
        "validated_voice",
        "preserve_subtitle_original",
        "replacements",
        "verified_passthrough",
        "verified_prosody_rules",
    }
    if not data.keys() & (required | alternatives):
        return _rules(data), None
    if not required <= data.keys() <= required | alternatives:
        raise ValueError("Unexpected dictionary fields")
    if (
        data["version"] != "1.8.0"
        or data["strategy"] != "minimal_correction"
        or data["preserve_subtitle_original"] is not True
    ):
        raise ValueError("Unsupported dictionary version or strategy")
    _label(data["validated_voice"])
    replacements = _rules(data["replacements"])
    prosody = _rules(data["verified_prosody_rules"])
    keep = set(_labels(data["verified_passthrough"]))
    active = replacements | prosody
    if replacements.keys() & prosody.keys() or keep.intersection(active):
        raise ValueError("Conflicting pronunciation rules")
    for field in alternatives & data.keys():
        for values in _mapping(data[field]).values():
            _labels(values)
    # A longer passthrough phrase must also shield shorter rules inside it.
    return active | {term: term for term in keep}, data["version"]


class Pronunciation:
    def __init__(self, raw: bytes):
        self.raw = raw
        self.sha256 = hashlib.sha256(raw).hexdigest()
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)
        try:
            self._terms, self.version = _confirmed(data)
        except TypeError as exc:
            raise ValueError(str(exc)) from exc

    def normalize(self, display_text: str):
        spoken, hits = rewrite(display_text, self._terms)
        return {
            "display_text": display_text,
            "spoken_text": spoken,
            "replacements": [hit for hit in hits if hit[1] != hit[2]],
            "dictionary_sha256": self.sha256,
            "dictionary_version": self.version,
        }
