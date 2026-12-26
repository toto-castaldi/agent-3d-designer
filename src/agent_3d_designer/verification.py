"""Verification of a 3D project: the minimal file that says what was examined and how it went."""

import hashlib
import tomllib
from dataclasses import dataclass

from agent_3d_designer import specs
from agent_3d_designer.errors import Agent3dError

VERIFICATION_FILE = "verification.toml"


@dataclass(frozen=True)
class Verification:
    """The outcome, with the fingerprints of the specs and of the source it refers to."""

    passed: bool
    specs_fingerprint: str
    source_fingerprint: str

    def is_current(self, project_specs: specs.Specs, source: bytes) -> bool:
        """Say whether specs and source are still the examined ones."""
        return self.specs_fingerprint == specs.fingerprint(
            project_specs
        ) and self.source_fingerprint == source_fingerprint(source)


def source_fingerprint(source: bytes) -> str:
    """Identify the exact content of the CAD source."""
    return f"sha256:{hashlib.sha256(source).hexdigest()}"


def parse(content: bytes) -> Verification:
    """Read the outcome and the fingerprints; other keys are allowed and ignored."""
    try:
        data = tomllib.loads(content.decode("utf-8"))
    except ValueError as error:
        raise Agent3dError(f"{VERIFICATION_FILE} non è un file TOML valido: {error}.") from error
    passed = data.get("passed")
    fingerprints = data.get("fingerprints")
    if not isinstance(passed, bool) or not isinstance(fingerprints, dict):
        raise Agent3dError(f"{VERIFICATION_FILE}: servono passed e la sezione [fingerprints].")
    examined_specs, examined_source = fingerprints.get("specs"), fingerprints.get("source")
    if not isinstance(examined_specs, str) or not isinstance(examined_source, str):
        raise Agent3dError(f"{VERIFICATION_FILE}: [fingerprints] deve contenere specs e source.")
    return Verification(passed, examined_specs, examined_source)
