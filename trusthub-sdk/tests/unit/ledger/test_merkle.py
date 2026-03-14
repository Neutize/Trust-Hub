"""Tests for Merkle tree."""

import hashlib

import pytest

from trusthub.ledger.merkle import MerkleTree


def _hash(data: str) -> str:
    return hashlib.sha3_256(data.encode()).hexdigest()


class TestMerkleTreeBuild:
    def test_empty_tree(self):
        tree = MerkleTree()
        assert tree.root_hash == ""
        assert tree.leaf_count == 0

    def test_single_leaf(self):
        h = _hash("leaf0")
        tree = MerkleTree([h])
        assert tree.root_hash == h
        assert tree.leaf_count == 1

    def test_two_leaves(self):
        leaves = [_hash("a"), _hash("b")]
        tree = MerkleTree(leaves)
        assert tree.leaf_count == 2
        assert tree.root_hash != ""
        assert tree.root_hash != leaves[0]
        assert tree.root_hash != leaves[1]

    def test_power_of_two_leaves(self):
        leaves = [_hash(str(i)) for i in range(4)]
        tree = MerkleTree(leaves)
        assert tree.leaf_count == 4
        assert len(tree.root_hash) == 64  # SHA3-256 hex

    def test_non_power_of_two_leaves(self):
        leaves = [_hash(str(i)) for i in range(5)]
        tree = MerkleTree(leaves)
        assert tree.leaf_count == 5
        assert tree.root_hash != ""

    def test_deterministic(self):
        leaves = [_hash(str(i)) for i in range(8)]
        tree1 = MerkleTree(leaves)
        tree2 = MerkleTree(leaves)
        assert tree1.root_hash == tree2.root_hash

    def test_different_leaves_different_root(self):
        tree1 = MerkleTree([_hash("a"), _hash("b")])
        tree2 = MerkleTree([_hash("c"), _hash("d")])
        assert tree1.root_hash != tree2.root_hash


class TestMerkleProof:
    def test_proof_for_first_leaf(self):
        leaves = [_hash(str(i)) for i in range(4)]
        tree = MerkleTree(leaves)
        proof = tree.get_proof(0)
        assert proof.leaf_index == 0
        assert proof.leaf_hash == leaves[0]
        assert MerkleTree.verify_proof(proof)

    def test_proof_for_last_leaf(self):
        leaves = [_hash(str(i)) for i in range(4)]
        tree = MerkleTree(leaves)
        proof = tree.get_proof(3)
        assert proof.leaf_index == 3
        assert MerkleTree.verify_proof(proof)

    def test_proof_for_each_leaf(self):
        leaves = [_hash(str(i)) for i in range(7)]
        tree = MerkleTree(leaves)
        for i in range(len(leaves)):
            proof = tree.get_proof(i)
            assert MerkleTree.verify_proof(proof)

    def test_proof_out_of_range(self):
        tree = MerkleTree([_hash("a")])
        with pytest.raises(IndexError):
            tree.get_proof(1)

    def test_tampered_proof_fails(self):
        leaves = [_hash(str(i)) for i in range(4)]
        tree = MerkleTree(leaves)
        proof = tree.get_proof(0)
        tampered = proof.model_copy(update={"leaf_hash": _hash("tampered")})
        assert not MerkleTree.verify_proof(tampered)
