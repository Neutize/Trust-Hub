"""Compliance engine — multi-jurisdictional compliance evaluation for RWA transfers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from trusthub.policy.engine import PolicyEngine
from trusthub.rwa.models import (
    ComplianceRule,
    GovernanceStatus,
    PropertyCredential,
    RegulatoryAttestation,
    TransferDecision,
    TransferRequest,
)
from trusthub.rwa.registry import JurisdictionRegistry
from trusthub.saved import saved_dict


class ComplianceEngine:
    """Multi-jurisdictional compliance evaluation engine.

    Evaluates property credentials and cross-border transfer requests against
    jurisdiction-specific compliance rules, regulatory attestations, and
    federation trust relationships.
    """

    def __init__(
        self,
        registry: JurisdictionRegistry,
        policy_engine: PolicyEngine | None = None,
        path: Path | None = None,
    ) -> None:
        self._registry = registry
        self._policy_engine = policy_engine
        # jurisdiction -> rules
        self._rules: dict[str, list[ComplianceRule]] = saved_dict(
            path, "rules", list[ComplianceRule]
        )

    def add_rule(self, jurisdiction: str, rule: ComplianceRule) -> None:
        """Add a compliance rule for a jurisdiction.

        Args:
            jurisdiction: The jurisdiction code the rule applies to.
            rule: The compliance rule to add.
        """
        self._rules[jurisdiction] = [*self._rules.get(jurisdiction, []), rule]

    def evaluate_credential(
        self, credential: PropertyCredential
    ) -> list[dict[str, Any]]:
        """Check whether a credential meets its jurisdiction's requirements.

        Args:
            credential: The property credential to evaluate.

        Returns:
            A list of check result dicts, each with "rule_id", "rule_type",
            "passed", and "reason" keys.
        """
        results: list[dict[str, Any]] = []
        jurisdiction = self._registry.get(credential.jurisdiction)

        if jurisdiction is None:
            results.append({
                "rule_id": "",
                "rule_type": "jurisdiction_registered",
                "passed": False,
                "reason": f"Jurisdiction '{credential.jurisdiction}' is not registered",
            })
            return results

        if not jurisdiction.active:
            results.append({
                "rule_id": "",
                "rule_type": "jurisdiction_active",
                "passed": False,
                "reason": f"Jurisdiction '{credential.jurisdiction}' is not active",
            })
            return results

        # Check asset type is recognized
        if (
            jurisdiction.recognized_asset_types
            and credential.asset_type not in jurisdiction.recognized_asset_types
        ):
            results.append({
                "rule_id": "",
                "rule_type": "asset_type_recognized",
                "passed": False,
                "reason": (
                    f"Asset type '{credential.asset_type.value}' is not recognized "
                    f"in jurisdiction '{credential.jurisdiction}'"
                ),
            })
        else:
            results.append({
                "rule_id": "",
                "rule_type": "asset_type_recognized",
                "passed": True,
                "reason": "Asset type is recognized",
            })

        # Evaluate jurisdiction-specific rules
        for rule in self._rules.get(credential.jurisdiction, []):
            if not rule.active:
                continue
            result = self._evaluate_credential_rule(rule, credential)
            results.append(result)

        return results

    def evaluate_transfer(
        self,
        request: TransferRequest,
        credential: PropertyCredential,
        attestations: list[RegulatoryAttestation],
    ) -> TransferDecision:
        """Evaluate a cross-border transfer request against both jurisdictions.

        This is the core governance method. It checks:
        1. Source jurisdiction compliance
        2. Target jurisdiction compliance
        3. Regulatory attestation validity
        4. Federation trust between jurisdictions

        Args:
            request: The transfer request.
            credential: The property credential for the asset being transferred.
            attestations: Regulatory attestations supporting the transfer.

        Returns:
            A TransferDecision with the governance result.
        """
        source_checks = self._check_source_jurisdiction(request, credential, attestations)
        target_checks = self._check_target_jurisdiction(request, credential, attestations)
        attestation_checks = self._verify_attestations(request, credential, attestations)
        federation_verified = self._verify_federation(
            request.source_jurisdiction, request.target_jurisdiction
        )

        all_checks = source_checks + target_checks + attestation_checks
        all_passed = all(c.get("passed", False) for c in all_checks)
        reasons: list[str] = []

        if not federation_verified:
            all_passed = False
            reasons.append(
                f"No trust relationship between '{request.source_jurisdiction}' "
                f"and '{request.target_jurisdiction}'"
            )

        if not all_passed:
            failed = [c for c in all_checks if not c.get("passed", False)]
            reasons.extend(c.get("reason", "Unknown failure") for c in failed)

        status = GovernanceStatus.CLEARED if all_passed else GovernanceStatus.REJECTED

        return TransferDecision(
            transfer_id=request.id,
            status=status,
            source_checks=source_checks,
            target_checks=target_checks,
            federation_verified=federation_verified,
            reasons=reasons,
        )

    def _check_source_jurisdiction(
        self,
        request: TransferRequest,
        credential: PropertyCredential,
        attestations: list[RegulatoryAttestation],
    ) -> list[dict[str, Any]]:
        """Evaluate compliance rules for the source jurisdiction."""
        results: list[dict[str, Any]] = []
        jurisdiction = self._registry.get(request.source_jurisdiction)

        if jurisdiction is None:
            results.append({
                "rule_id": "",
                "rule_type": "source_jurisdiction_registered",
                "passed": False,
                "reason": f"Source jurisdiction '{request.source_jurisdiction}' is not registered",
            })
            return results

        if not jurisdiction.active:
            results.append({
                "rule_id": "",
                "rule_type": "source_jurisdiction_active",
                "passed": False,
                "reason": f"Source jurisdiction '{request.source_jurisdiction}' is not active",
            })
            return results

        # Verify credential belongs to source jurisdiction
        if credential.jurisdiction != request.source_jurisdiction:
            results.append({
                "rule_id": "",
                "rule_type": "credential_jurisdiction_match",
                "passed": False,
                "reason": (
                    f"Credential jurisdiction '{credential.jurisdiction}' does not match "
                    f"source jurisdiction '{request.source_jurisdiction}'"
                ),
            })
        else:
            results.append({
                "rule_id": "",
                "rule_type": "credential_jurisdiction_match",
                "passed": True,
                "reason": "Credential jurisdiction matches source",
            })

        # Verify credential status
        if credential.status != GovernanceStatus.CLEARED:
            results.append({
                "rule_id": "",
                "rule_type": "credential_status",
                "passed": False,
                "reason": f"Credential status is '{credential.status.value}', expected 'cleared'",
            })
        else:
            results.append({
                "rule_id": "",
                "rule_type": "credential_status",
                "passed": True,
                "reason": "Credential status is cleared",
            })

        # Evaluate source jurisdiction rules
        for rule in self._rules.get(request.source_jurisdiction, []):
            if not rule.active:
                continue
            result = self._evaluate_credential_rule(rule, credential)
            results.append(result)

        return results

    def _check_target_jurisdiction(
        self,
        request: TransferRequest,
        credential: PropertyCredential,
        attestations: list[RegulatoryAttestation],
    ) -> list[dict[str, Any]]:
        """Evaluate compliance rules for the target jurisdiction."""
        results: list[dict[str, Any]] = []
        jurisdiction = self._registry.get(request.target_jurisdiction)

        if jurisdiction is None:
            results.append({
                "rule_id": "",
                "rule_type": "target_jurisdiction_registered",
                "passed": False,
                "reason": f"Target jurisdiction '{request.target_jurisdiction}' is not registered",
            })
            return results

        if not jurisdiction.active:
            results.append({
                "rule_id": "",
                "rule_type": "target_jurisdiction_active",
                "passed": False,
                "reason": f"Target jurisdiction '{request.target_jurisdiction}' is not active",
            })
            return results

        # Check asset type is recognized in target jurisdiction
        if (
            jurisdiction.recognized_asset_types
            and credential.asset_type not in jurisdiction.recognized_asset_types
        ):
            results.append({
                "rule_id": "",
                "rule_type": "target_asset_type_recognized",
                "passed": False,
                "reason": (
                    f"Asset type '{credential.asset_type.value}' is not recognized "
                    f"in target jurisdiction '{request.target_jurisdiction}'"
                ),
            })
        else:
            results.append({
                "rule_id": "",
                "rule_type": "target_asset_type_recognized",
                "passed": True,
                "reason": "Asset type is recognized in target jurisdiction",
            })

        # Evaluate target jurisdiction rules
        for rule in self._rules.get(request.target_jurisdiction, []):
            if not rule.active:
                continue
            result = self._evaluate_credential_rule(rule, credential)
            results.append(result)

        return results

    def _verify_attestations(
        self,
        request: TransferRequest,
        credential: PropertyCredential,
        attestations: list[RegulatoryAttestation],
    ) -> list[dict[str, Any]]:
        """Verify regulatory attestations are valid for the transfer."""
        results: list[dict[str, Any]] = []

        if not attestations:
            results.append({
                "rule_id": "",
                "rule_type": "attestations_present",
                "passed": False,
                "reason": "No regulatory attestations provided",
            })
            return results

        for attestation in attestations:
            # Check attestation links to the correct credential
            if attestation.asset_credential_id != credential.id:
                results.append({
                    "rule_id": "",
                    "rule_type": "attestation_credential_link",
                    "passed": False,
                    "reason": (
                        f"Attestation '{attestation.id}' does not link to "
                        f"credential '{credential.id}'"
                    ),
                })
                continue

            # Check attestation status
            if attestation.status != GovernanceStatus.CLEARED:
                results.append({
                    "rule_id": "",
                    "rule_type": "attestation_status",
                    "passed": False,
                    "reason": (
                        f"Attestation '{attestation.id}' status is "
                        f"'{attestation.status.value}', expected 'cleared'"
                    ),
                })
            else:
                results.append({
                    "rule_id": "",
                    "rule_type": "attestation_status",
                    "passed": True,
                    "reason": f"Attestation '{attestation.id}' is cleared",
                })

        return results

    def _verify_federation(self, source: str, target: str) -> bool:
        """Verify a trust relationship exists between source and target jurisdictions.

        Args:
            source: Source jurisdiction code.
            target: Target jurisdiction code.

        Returns:
            True if a trust relationship exists.
        """
        return self._registry.check_trust(source, target)

    def _evaluate_credential_rule(
        self,
        rule: ComplianceRule,
        credential: PropertyCredential,
    ) -> dict[str, Any]:
        """Evaluate a single compliance rule against a credential.

        Args:
            rule: The compliance rule.
            credential: The property credential to check.

        Returns:
            A dict with "rule_id", "rule_type", "passed", and "reason" keys.
        """
        if rule.rule_type == "valuation_cap":
            max_value = rule.parameters.get("max_value")
            if max_value is not None and credential.valuation is not None:
                passed = credential.valuation <= max_value
                reason = (
                    f"Valuation {credential.valuation} within cap {max_value}"
                    if passed
                    else f"Valuation {credential.valuation} exceeds cap {max_value}"
                )
                return {
                    "rule_id": rule.id,
                    "rule_type": rule.rule_type,
                    "passed": passed,
                    "reason": reason,
                }
            return {
                "rule_id": rule.id,
                "rule_type": rule.rule_type,
                "passed": True,
                "reason": "No valuation to check against cap",
            }

        if rule.rule_type == "asset_type_restriction":
            blocked_types = rule.parameters.get("blocked_types", [])
            passed = credential.asset_type.value not in blocked_types
            reason = (
                "Asset type is allowed"
                if passed
                else f"Asset type '{credential.asset_type.value}' is restricted"
            )
            return {
                "rule_id": rule.id,
                "rule_type": rule.rule_type,
                "passed": passed,
                "reason": reason,
            }

        # For rule types like "kyc_required", "aml_required", "credential_required"
        # these are attestation-based and always pass at credential level
        return {
            "rule_id": rule.id,
            "rule_type": rule.rule_type,
            "passed": True,
            "reason": f"Rule '{rule.rule_type}' deferred to attestation verification",
        }
