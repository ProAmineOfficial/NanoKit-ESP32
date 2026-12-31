# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The owner's sign-in: only a hash is stored, sessions end, and guessing is slowed down."""
from __future__ import annotations

import json

import pytest
from conftest import Clock

from al_bashir_gateway.auth import Locked, OwnerAuth, Refused

PASSWORD = "correct horse battery"


@pytest.fixture()
def auth(tmp_path):
    clock = Clock()
    owner = OwnerAuth(tmp_path / "owner.json", iterations=1000, clock=clock)   # few rounds: the test checks behaviour, not strength
    owner.clock = clock
    return owner


def test_only_a_salted_hash_is_stored(auth, tmp_path):
    assert not auth.has_password()
    auth.set_password(PASSWORD)
    record = json.loads((tmp_path / "owner.json").read_text())
    assert set(record) == {"algorithm", "iterations", "salt", "hash"} and PASSWORD not in json.dumps(record)
    first_hash = record["hash"]
    auth.set_password(PASSWORD)
    assert json.loads((tmp_path / "owner.json").read_text())["hash"] != first_hash      # a new salt every time


def test_short_password_is_refused(auth):
    with pytest.raises(ValueError):
        auth.set_password("short")
    assert not auth.has_password()


def test_sign_in_session_and_sign_out(auth):
    auth.set_password(PASSWORD)
    token = auth.login(PASSWORD)
    assert auth.check(token) and not auth.check("other") and not auth.check(None)
    auth.clock.forward(14 * 60)
    assert auth.check(token)                                   # use keeps a session alive
    auth.clock.forward(16 * 60)
    assert not auth.check(token)                               # fifteen minutes without use end it
    token = auth.login(PASSWORD)
    auth.logout(token)
    assert not auth.check(token)


def test_wrong_passwords_lock_the_sign_in_for_a_minute(auth):
    auth.set_password(PASSWORD)
    for _ in range(5):
        with pytest.raises(Refused):
            auth.login("wrong password")
    with pytest.raises(Locked):
        auth.login(PASSWORD)                                   # even the right one waits
    auth.clock.forward(61)
    assert auth.check(auth.login(PASSWORD))


def test_no_password_set_means_no_sign_in(auth):
    with pytest.raises(Refused):
        auth.login("")


def test_a_new_password_ends_every_session(auth):
    auth.set_password(PASSWORD)
    token = auth.login(PASSWORD)
    auth.set_password(PASSWORD + " 2")
    assert not auth.check(token)
