"""Performance benchmarks for Trust Hub cryptographic operations."""

import time
from pathlib import Path
from tempfile import mkdtemp

from trusthub.constants import LedgerEntryType, MLDSALevel
from trusthub.crypto.signing import PQCSigner
from trusthub.ledger.integrity import build_merkle_root, verify_ledger_chain
from trusthub.ledger.store import LedgerStore


def bench(name: str, func, iterations: int = 100):
    """Run a benchmark and report results."""
    start = time.perf_counter()
    for _ in range(iterations):
        func()
    elapsed = time.perf_counter() - start
    per_op = elapsed / iterations * 1000
    print(f"  {name:40s} {per_op:8.2f} ms/op  ({iterations} iterations, {elapsed:.2f}s total)")


def main():
    print("Trust Hub Performance Benchmarks")
    print("=" * 60)

    # ML-DSA Keygen
    print("\n--- ML-DSA Key Generation ---")
    for level in [MLDSALevel.LEVEL_2, MLDSALevel.LEVEL_3, MLDSALevel.LEVEL_5]:
        signer = PQCSigner(level)
        bench(f"keygen ({level.value})", signer.generate_keypair, 10)

    # ML-DSA Sign/Verify
    print("\n--- ML-DSA Sign & Verify ---")
    message = b"Trust Hub benchmark message for signing performance test"
    for level in [MLDSALevel.LEVEL_2, MLDSALevel.LEVEL_3, MLDSALevel.LEVEL_5]:
        signer = PQCSigner(level)
        keypair = signer.generate_keypair()
        bench(f"sign ({level.value})", lambda: signer.sign(message, keypair.secret_key), 50)
        sig = signer.sign(message, keypair.secret_key)
        bench(f"verify ({level.value})", lambda: signer.verify(message, sig, keypair.public_key), 50)

    # Ledger Operations
    print("\n--- Ledger Append ---")
    tmp = Path(mkdtemp())
    store = LedgerStore(tmp / "bench_ledger.db")

    def append_entry():
        store.append(
            LedgerEntryType.TRUST_PROOF,
            "did:trusthub:acme:issuer123456789012345678901234",
            "did:trusthub:acme:subject12345678901234567890123",
            {"proof_type": "benchmark", "n": 1},
        )

    bench("ledger append", append_entry, 100)

    # Ledger Chain Verification
    print("\n--- Ledger Verification ---")
    bench("chain verify (100 entries)", lambda: verify_ledger_chain(tmp / "bench_ledger.db"), 10)

    # Merkle Root
    print("\n--- Merkle Tree ---")
    bench("merkle root (100 entries)", lambda: build_merkle_root(tmp / "bench_ledger.db"), 10)

    # Bulk Ledger (measure throughput)
    print("\n--- Bulk Ledger Throughput ---")
    bulk_store = LedgerStore(tmp / "bulk_ledger.db")
    start = time.perf_counter()
    for i in range(1000):
        bulk_store.append(
            LedgerEntryType.TRUST_PROOF,
            "did:trusthub:acme:issuer123456789012345678901234",
            "did:trusthub:acme:subject12345678901234567890123",
            {"n": i},
        )
    elapsed = time.perf_counter() - start
    print(f"  {'1000 ledger appends':40s} {elapsed:.2f}s total ({elapsed*1000/1000:.2f} ms/op)")

    print("\n" + "=" * 60)
    print("Benchmarks complete.")


if __name__ == "__main__":
    main()
