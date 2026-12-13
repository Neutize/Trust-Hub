"""Wildcard matching: correct, the same on every system, and quick on hostile input."""

from __future__ import annotations

import random
import re
import time
from fnmatch import fnmatchcase

import pytest

from trusthub.policy.matching import MAX_PATTERN, MAX_VALUE, allowed, blocked, matches


def test_agrees_with_the_standard_library():
    rng = random.Random(7)
    for _ in range(20_000):
        value = "".join(rng.choice("ab/[!") for _ in range(rng.randrange(8)))
        pattern = "".join(rng.choice("ab/*?[]!-") for _ in range(rng.randrange(8)))
        try:
            expected = fnmatchcase(value, pattern)
        except re.error:
            continue
        assert matches(value, pattern) == expected, (value, pattern)


@pytest.mark.parametrize("end", ["b", "?b", "[b]"])
def test_hostile_patterns_are_quick(end):
    pattern = "*" + "a" * (MAX_PATTERN - 8) + end
    start = time.perf_counter()
    for _ in range(50):
        assert not matches("a" * MAX_VALUE, pattern)
    assert time.perf_counter() - start < 1


def test_long_input_is_refused():
    with pytest.raises(ValueError):
        matches("a" * (MAX_VALUE + 1), "*b")
    with pytest.raises(ValueError):
        matches("a", "*" * (MAX_PATTERN + 1))


@pytest.mark.parametrize("resource", [
    "/payroll/1", "//payroll/1", "/crm/../payroll/1", "/crm/%2e%2e/payroll/1", "/Payroll/1",
    "/%70ayroll/1", "/%2570ayroll/1", "\\payroll\\1", "/./payroll/1", "payroll/1", "./payroll/1",
    "/crm/..;/payroll/1", "file:///payroll/1", "/payroll;v=1/1", "/%25252570ayroll/1", "/\uff50ayroll/1", "file:/payroll/1",
])
def test_a_block_covers_other_spellings(resource):
    assert blocked(resource, "/payroll*")


def test_permission_needs_every_spelling():
    assert allowed("/crm/1", ["/crm/*"])
    assert not allowed("/crm/../payroll/1", ["/crm/*"])
    assert allowed("https://api.example.com/crm/1", ["https://api.example.com/*"])
    assert allowed("tool:search", ["tool:*"])


@pytest.mark.parametrize("resource", [
    "https://bank.example/../payroll/1", "https://bank.example:443/payroll/1",
    "https://BANK.example./payroll/1", "https://me@bank.example/payroll/1",
    "https:/bank.example/payroll/1", "https:\\\\bank.example\\payroll\\1",
])
def test_a_block_covers_other_ways_to_write_an_address(resource):
    assert blocked(resource, "https://bank.example/payroll*")


def test_an_exact_block_covers_a_closing_slash_and_a_question():
    for resource in ("/payroll/", "/payroll?year=2026", "/payroll#top"):
        assert blocked(resource, "/payroll")
    assert not blocked("/payrolls", "/payroll")
    assert not blocked("admin_list", "/admin*")


def test_an_address_cannot_borrow_an_allowed_name():
    assert not allowed("https://bank.example@evil.example/", ["https://bank.example*"])
    assert not allowed("https://bank.example/crm/..;/payroll", ["https://bank.example/crm/*"])


def test_everyday_permissions_work():
    for resource, pattern in (
        ("C:\\Reports\\q3.xlsx", "C:\\Reports\\*"), ("/my%20files/a", "/my%20files/*"),
        ("https://proxy/http://a/b", "https://proxy/http://a/*"), ("/crm/1?x=..", "/crm/*"),
        ("https://api.example:8443/v1/x?next=//a", "https://api.example:8443/v1/*"),
        ("s3://bucket/a b/c", "s3://bucket/*"), ("db:customers", "db:*"),
    ):
        assert allowed(resource, [pattern]), resource


def test_a_question_mark_in_a_file_name_does_not_hide_the_way_out():
    assert not allowed("/srv/public/a?/../../secret", ["/srv/public/*"])
    assert not allowed("/srv/public/a#/../../secret", ["/srv/public/*"])
    assert blocked("/srv/public/a?/../../secret", "/srv/secret*")


def test_a_star_in_a_host_name_stays_in_the_host_name():
    pattern = "https://*.ok.example/*"
    assert allowed("https://api.ok.example/v1", [pattern])
    for address in ("https://evil.example/x.ok.example/", "https://evil.example?.ok.example/",
                    "https://evil.example#.ok.example/", "https://evil.example\\x.ok.example/"):
        assert not allowed(address, [pattern]), address


@pytest.mark.parametrize("address", [
    "https://hr。corp/payroll", "https://hr.corp/pay​roll", "https://h­r.corp/payroll",
    "https://hr.corp/a/．．/payroll", " https://hr.corp/payroll",
    "https://hr.corp:0443/payroll",
])
def test_a_block_covers_addresses_that_only_look_different(address):
    assert blocked(address, "https://hr.corp/payroll*")
