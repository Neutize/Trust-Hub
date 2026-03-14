"""Merkle tree for efficient ledger verification.

Pure Python implementation using SHA3-256. Supports building trees
from leaf hashes, generating inclusion proofs, and verifying proofs.
"""

from __future__ import annotations

import hashlib

from trusthub.ledger.models import MerkleProof


def _sha3_256_pair(left: str, right: str) -> str:
    """Hash two hex strings together."""
    return hashlib.sha3_256(
        bytes.fromhex(left) + bytes.fromhex(right)
    ).hexdigest()


class MerkleTree:
    """Merkle tree built from a list of leaf hashes."""

    def __init__(self, leaf_hashes: list[str] | None = None) -> None:
        self._leaves: list[str] = []
        self._layers: list[list[str]] = []
        if leaf_hashes:
            self.build(leaf_hashes)

    def build(self, leaf_hashes: list[str]) -> str:
        """Build the Merkle tree from leaf hashes.

        Args:
            leaf_hashes: List of hex-encoded hash strings.

        Returns:
            The root hash.
        """
        if not leaf_hashes:
            self._leaves = []
            self._layers = []
            return ""

        self._leaves = list(leaf_hashes)
        self._layers = [self._leaves[:]]

        current = self._leaves[:]
        while len(current) > 1:
            next_layer = []
            for i in range(0, len(current), 2):
                left = current[i]
                right = current[i + 1] if i + 1 < len(current) else left
                next_layer.append(_sha3_256_pair(left, right))
            self._layers.append(next_layer)
            current = next_layer

        return current[0]

    @property
    def root_hash(self) -> str:
        """The root hash of the tree."""
        if not self._layers:
            return ""
        return self._layers[-1][0]

    @property
    def leaf_count(self) -> int:
        """Number of leaves in the tree."""
        return len(self._leaves)

    def get_proof(self, leaf_index: int) -> MerkleProof:
        """Generate a Merkle inclusion proof for a leaf.

        Args:
            leaf_index: Zero-based index of the leaf.

        Returns:
            A MerkleProof that can be verified independently.

        Raises:
            IndexError: If leaf_index is out of range.
        """
        if leaf_index < 0 or leaf_index >= len(self._leaves):
            raise IndexError(f"Leaf index {leaf_index} out of range [0, {len(self._leaves)})")

        proof_hashes = []
        directions = []
        idx = leaf_index

        for layer in self._layers[:-1]:
            if idx % 2 == 0:
                sibling_idx = idx + 1
                direction = "right"
            else:
                sibling_idx = idx - 1
                direction = "left"

            if sibling_idx < len(layer):
                proof_hashes.append(layer[sibling_idx])
            else:
                proof_hashes.append(layer[idx])
            directions.append(direction)

            idx //= 2

        return MerkleProof(
            leaf_hash=self._leaves[leaf_index],
            proof_hashes=proof_hashes,
            directions=directions,
            root_hash=self.root_hash,
            leaf_index=leaf_index,
            tree_size=len(self._leaves),
        )

    @staticmethod
    def verify_proof(proof: MerkleProof) -> bool:
        """Verify a Merkle inclusion proof.

        Args:
            proof: The MerkleProof to verify.

        Returns:
            True if the proof is valid.
        """
        current = proof.leaf_hash

        for i, sibling in enumerate(proof.proof_hashes):
            if proof.directions[i] == "right":
                current = _sha3_256_pair(current, sibling)
            else:
                current = _sha3_256_pair(sibling, current)

        return current == proof.root_hash
