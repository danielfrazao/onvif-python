# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of credentials/{normalise,chain,redaction,store,malformed}_test.go."""

import os
import stat
import subprocess
import threading

import pytest

from onvif import credentials, gojson
from onvif.credentials import Chain, Static, canonical_id, load, load_base_if_present, load_fs
from onvif.credentials.store import MAX_FILE_BYTES, SUB_DIR, MapFS, NotExistError, PermissionDeniedError
from onvif.goerrors import errors_is
from onvif.networking import ClientAuth

BARE_A = "a3f1c2d4-5b6e-4f70-8a9b-c1d2e3f4a5b6"
CAM_A = "urn:uuid:" + BARE_A
CAM_B = "urn:uuid:04151400-0600-0000-0508-ec71db1a6512"
CAM_C = "urn:uuid:08010013-1111-0206-0800-ec71dbe17a55"
SECRET = "hunter2-SUPER-SECRET"
NUMERIC_SECRET = "8675309"


def json_for(id, user, password):
    return '{"' + id + '": {"user": "' + user + '", "password": "' + password + '"}}'


def file(content, mode=0o600):
    return (content.encode(), mode)


@pytest.mark.parametrize("id", ["urn:uuid:" + BARE_A, "URN:UUID:" + BARE_A, "uuid:" + BARE_A,
                                "UUID:" + BARE_A, BARE_A,
                                "urn:uuid:A3F1C2D4-5B6E-4F70-8A9B-C1D2E3F4A5B6",
                                "  urn:uuid:" + BARE_A + "  "])
def test_canonical_id_accepts_every_form_of_the_endpoint_reference(id):
    assert canonical_id(id) == BARE_A


@pytest.mark.parametrize("file_key,query", [
    ("urn:uuid:" + BARE_A, BARE_A), (BARE_A, "urn:uuid:" + BARE_A),
    ("urn:uuid:" + BARE_A, "URN:UUID:" + BARE_A), ("uuid:" + BARE_A, "urn:uuid:" + BARE_A)])
def test_lookup_is_normalised_on_both_sides(file_key, query):
    assert load_fs(MapFS({"a.json": file(json_for(file_key, "admin", "secret"))})).resolve(query)[2]


def test_canonical_id_does_not_reject_a_non_uuid_identifier():
    odd = "urn:uuid:CAMERA-IN-THE-LOBBY"
    assert load_fs(MapFS({"a.json": file(json_for(odd, "admin", "secret"))})).resolve(odd)[2]


def test_canonical_id_folds_case_only_where_the_specifications_allow():
    assert canonical_id("URN:UUID:" + BARE_A) == canonical_id("urn:uuid:" + BARE_A)
    assert canonical_id("urn:uuid:CAM-A") != canonical_id("urn:uuid:cam-a")


BLANKET = ClientAuth("fleet", "fleet-password")


def store_of(files):
    return load_fs(MapFS(files))


def test_chain_prefers_the_file_entry_over_the_blanket():
    chain = Chain([store_of({"a.json": file(json_for(CAM_A, "per-camera", "pw"))}), Static("environment", BLANKET)])
    auth, source, ok = chain.resolve(CAM_A)
    assert ok and auth.Username == "per-camera" and source.endswith("a.json")


def test_chain_falls_through_to_the_blanket():
    chain = Chain([store_of({"a.json": file(json_for(CAM_A, "per-camera", "pw"))}), Static("environment", BLANKET)])
    auth, source, ok = chain.resolve(CAM_B)
    assert ok and auth.Username == "fleet" and source == "environment"


def test_chain_searches_its_stores_in_order():
    home = store_of({"a.json": file(json_for(CAM_A, "user-home", "h"))})
    system = store_of({"a.json": file(json_for(CAM_A, "system", "s")), "b.json": file(json_for(CAM_B, "system", "s"))})
    chain = Chain([home, system, Static("environment", BLANKET)])
    assert chain.resolve(CAM_A)[0].Username == "user-home"
    assert chain.resolve(CAM_B)[0].Username == "system"


def test_chain_with_no_match_reports_a_miss():
    assert not Chain([store_of({"a.json": file(json_for(CAM_A, "admin", "secret"))})]).resolve(CAM_B)[2]


def test_static_always_matches():
    _, source, ok = Static("built-in default", ClientAuth()).resolve(CAM_A)
    assert ok and source == "built-in default"


def test_chain_skips_none_members_and_the_zero_chain_is_usable():
    assert Chain([None, Static("environment", BLANKET)]).resolve(CAM_A)[2]
    assert not Chain().resolve(CAM_A)[2]


@pytest.mark.parametrize("files", [
    {"a.json": file('{"' + CAM_A + '": {"user": "admin", "password": "' + SECRET + '}}')},
    {"a.json": file('{"' + CAM_A + '": {"user": "admin", "password": ["' + SECRET + '"]}}')},
    {"a.json": file('"' + SECRET + '"')},
    {"a.json": file('{"' + CAM_A + '": {"user": "admin", "password": ' + NUMERIC_SECRET + '}}')},
    {"a.json": file('{"' + CAM_A + '": {"passwd": "' + SECRET + '"}}')},
    {"a.json": file(json_for(CAM_A, "admin", SECRET)), "b.json": file(json_for(CAM_A, "admin", SECRET))},
])
def test_no_error_mentions_a_password(files):
    with pytest.raises(Exception) as e:
        load_fs(MapFS(files))
    assert SECRET not in str(e.value) and NUMERIC_SECRET not in str(e.value)


def test_resolver_formatting_hides_the_password():
    store = store_of({"a.json": file(json_for(CAM_A, "admin", SECRET))})
    static = Static("environment", ClientAuth("admin", SECRET))
    for value in (store, static, Chain([store, static]), ClientAuth("admin", SECRET)):
        for fmt in ("{}", "{!r}", "{!s}"):
            assert SECRET not in fmt.format(value)


def test_store_does_not_marshal_to_json():
    assert gojson.marshal(store_of({"a.json": file(json_for(CAM_A, "admin", SECRET))})) == "{}"


def test_load_reads_every_json_file_in_the_directory():
    store = store_of({
        "a.json": file(json_for(CAM_A, "admin", "pass-a")),
        "b.json": file(json_for(CAM_B, "operator", "pass-b")),
        "c.json": file(json_for(CAM_C, "viewer", "pass-c")),
        "README": file("these are the bench cameras"),
        "a.json~": file(json_for(CAM_A, "stale", "stale")),
        "old/keep.json": file(json_for(CAM_A, "older", "older")),
    })
    assert len(store) == 3
    for id, user, pw in ((CAM_A, "admin", "pass-a"), (CAM_B, "operator", "pass-b"), (CAM_C, "viewer", "pass-c")):
        auth, source, ok = store.resolve(id)
        assert ok and auth.Username == user and auth.Password == pw and source


def test_load_accepts_several_entries_in_one_file():
    store = store_of({"fleet.json": file('{"' + CAM_A + '": {"user": "admin", "password": "one"},'
                                         ' "' + CAM_B + '": {"user": "admin", "password": "two"}}')})
    assert len(store) == 2 and store.resolve(CAM_B)[0].Password == "two"


def test_load_ignores_the_file_name():
    assert store_of({"anything-at-all.json": file(json_for(CAM_A, "admin", "secret"))}).resolve(CAM_A)[2]


def test_resolve_misses_unknown_camera():
    assert not store_of({"a.json": file(json_for(CAM_A, "admin", "secret"))}).resolve(CAM_B)[2]


def test_load_accepts_an_empty_directory():
    assert len(store_of({"README": file("nothing yet")})) == 0


def test_lax_permissions_reports_without_refusing():
    store = store_of({"open.json": file(json_for(CAM_A, "admin", "a"), 0o664),
                      "closed.json": file(json_for(CAM_B, "admin", "b"), 0o600)})
    assert store.lax_permissions() == ["open.json"] and len(store) == 2


@pytest.mark.parametrize("mode,want", [(0o600, False), (0o400, False), (0o700, False), (0o640, True),
                                       (0o644, True), (0o666, True), (0o604, True)])
def test_insecure_mode(mode, want):
    assert credentials.insecure_mode(mode) == want


def test_load_on_the_real_filesystem(tmp_path):
    (tmp_path / "a.json").write_text(json_for(CAM_A, "admin", "secret"))
    os.chmod(tmp_path / "a.json", 0o600)
    auth, source, ok = load(str(tmp_path)).resolve(CAM_A)
    assert ok and auth.Username == "admin" and source == str(tmp_path / "a.json")


def test_load_on_a_missing_directory_is_err_not_exist(tmp_path):
    with pytest.raises(Exception) as e:
        load(str(tmp_path / "absent"))
    assert errors_is(e.value, NotExistError)


def test_load_base_if_present_tolerates_absence(tmp_path):
    assert load_base_if_present(str(tmp_path / "no-such-base")) is None


def test_load_base_reads_the_credentials_sub_directory(tmp_path):
    (tmp_path / SUB_DIR).mkdir(mode=0o700)
    (tmp_path / SUB_DIR / "a.json").write_text(json_for(CAM_A, "admin", "secret"))
    store = load_base_if_present(str(tmp_path))
    assert store is not None and store.resolve(CAM_A)[2]


def test_a_fifo_does_not_hang_the_loader(tmp_path):
    os.mkfifo(tmp_path / "a.json")
    result = []
    t = threading.Thread(target=lambda: result.append(load(str(tmp_path))), daemon=True)
    t.start()
    t.join(5)
    assert result, "Load blocked on a fifo named *.json"


def test_a_symlinked_directory_is_skipped_rather_than_fatal(tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    d = tmp_path / "d"
    d.mkdir()
    os.symlink(other, d / "cam.json")
    (d / "real.json").write_text(json_for(CAM_A, "admin", "secret"))
    assert load(str(d)).resolve(CAM_A)[2]


def test_lax_permissions_follows_a_symlink_to_its_target(tmp_path):
    secrets, d = tmp_path / "secrets", tmp_path / "d"
    secrets.mkdir()
    d.mkdir()
    (secrets / "cam.json").write_text(json_for(CAM_A, "admin", "secret"))
    os.chmod(secrets / "cam.json", 0o600)
    os.symlink(secrets / "cam.json", d / "cam.json")
    store = load(str(d))
    assert store.lax_permissions() == [] and store.resolve(CAM_A)[2]


def test_load_refuses_an_oversized_file(tmp_path):
    (tmp_path / "huge.json").write_text("x" * (MAX_FILE_BYTES + 1))
    with pytest.raises(Exception) as e:
        load(str(tmp_path))
    assert errors_is(e.value, credentials.ErrMalformedFile) and "huge.json" in str(e.value)


def test_load_rejects_malformed_json():
    with pytest.raises(Exception) as e:
        load_fs(MapFS({"a.json": file('{"' + CAM_A + '": {"user": "admin",')}))
    assert errors_is(e.value, credentials.ErrMalformedFile) and "a.json" in str(e.value)


@pytest.mark.parametrize("content", ["", "\n  \n"])
def test_load_rejects_an_empty_file(content):
    with pytest.raises(Exception) as e:
        load_fs(MapFS({"a.json": file(content)}))
    assert errors_is(e.value, credentials.ErrMalformedFile)


def test_load_accepts_an_empty_object():
    assert len(load_fs(MapFS({"a.json": file("{}")}))) == 0


def test_load_rejects_duplicate_identifiers_across_two_files():
    with pytest.raises(Exception) as e:
        load_fs(MapFS({"a.json": file(json_for(CAM_A, "admin", "one")), "b.json": file(json_for(CAM_A, "admin", "two"))}))
    assert errors_is(e.value, credentials.ErrDuplicateEntry)
    assert "a.json" in str(e.value) and "b.json" in str(e.value)


def test_load_rejects_two_spellings_in_one_file():
    with pytest.raises(Exception) as e:
        load_fs(MapFS({"a.json": file('{"urn:uuid:' + BARE_A + '": {"user": "admin", "password": "one"},'
                                      ' "uuid:' + BARE_A + '": {"user": "admin", "password": "two"}}')}))
    assert errors_is(e.value, credentials.ErrDuplicateEntry)


@pytest.mark.parametrize("key", ["", "   ", "urn:uuid:"])
def test_load_rejects_an_empty_identifier(key):
    with pytest.raises(Exception) as e:
        load_fs(MapFS({"a.json": file(json_for(key, "admin", "secret"))}))
    assert errors_is(e.value, credentials.ErrMalformedFile)


def test_load_rejects_an_entry_without_a_user():
    with pytest.raises(Exception) as e:
        load_fs(MapFS({"a.json": file('{"' + CAM_A + '": {"usr": "admin", "passwd": "secret"}}')}))
    assert errors_is(e.value, credentials.ErrMalformedFile) and CAM_A in str(e.value)


def test_load_accepts_an_empty_password():
    auth, _, ok = load_fs(MapFS({"a.json": file(json_for(CAM_A, "admin", ""))})).resolve(CAM_A)
    assert ok and auth.Username == "admin" and auth.Password == ""


class _Unreadable(MapFS):
    def read_file(self, name):
        raise PermissionError(13, "permission denied", name)


def test_load_reports_an_unreadable_file():
    with pytest.raises(Exception) as e:
        load_fs(_Unreadable({"a.json": file(json_for(CAM_A, "admin", "secret"))}))
    assert errors_is(e.value, PermissionDeniedError)
