import hashlib
import hmac
import time

import numpy as np

from app import checks, llm
from app.channels.signatures import slack_ok, whatsapp_ok
from app.chunking import split, title_of
from app.retrieval import Hit, fuse

PAGE = """---
title: Personal access tokens
---

Intro text that explains what a personal access token is used for in scripts.

## Create a personal access token

{{< tabs >}}
1. On the left sidebar, select your avatar. Select [Edit profile](../x.md).
2. Select **Access tokens** and **Add new token**.

<!-- hidden comment -->
## Revoke a token

Select Revoke next to the token you no longer need, and it stops working at once.
"""


def test_chunks_follow_headings_and_strip_markup():
    assert title_of(PAGE, "x") == "Personal access tokens"
    parts = split(PAGE, "Personal access tokens")
    assert [p.heading for p in parts] == ["Personal access tokens", "Personal access tokens > Create a personal access token",
                                          "Personal access tokens > Revoke a token"]
    joined = " ".join(p.body for p in parts)
    assert "{{<" not in joined and "hidden comment" not in joined and "Edit profile" in joined and "../x.md" not in joined


def test_long_sections_split_with_overlap():
    body = "\n\n".join(f"Paragraph {i} " + "word " * 60 for i in range(20))
    parts = split(f"# T\n\n## Big\n\n{body}", "T", max_chars=1000, overlap=150)
    assert len(parts) > 3 and all(len(p.body) <= 1000 for p in parts)


def test_rrf_rewards_agreement():
    a = [Hit(i, "d", "t", "u", "h", "b") for i in (1, 2, 3)]
    b = [Hit(i, "d", "t", "u", "h", "b") for i in (3, 4, 1)]
    order = [h.chunk_id for h in fuse(("keyword", a), ("vector", b))]
    assert order[:2] == [1, 3] and set(order) == {1, 2, 3, 4}


def test_slack_signature_and_replay_window():
    body, ts = b'{"type":"event_callback"}', str(int(time.time()))
    sig = "v0=" + hmac.new(b"s3cret", f"v0:{ts}:".encode() + body, hashlib.sha256).hexdigest()
    assert slack_ok("s3cret", ts, body, sig)
    assert not slack_ok("s3cret", ts, body + b" ", sig)
    assert not slack_ok("s3cret", str(int(time.time()) - 600), body, sig)


def test_whatsapp_signature():
    body = b'{"entry":[]}'
    sig = "sha256=" + hmac.new(b"app", body, hashlib.sha256).hexdigest()
    assert whatsapp_ok("app", body, sig) and not whatsapp_ok("other", body, sig)


def test_score_needs_valid_citations(monkeypatch):
    monkeypatch.setattr(checks, "embed", lambda xs: np.eye(len(xs), 8)[: len(xs)] * 0 + 1 / np.sqrt(8))  # identical vectors: cosine 1
    src = ["Tokens > Create\nSelect Access tokens and then Add new token to create one."]
    good = checks.score("Select Access tokens, then Add new token [1].", src, relevance=0.9)
    bad = checks.score("Select Access tokens, then Add new token [4].", src, relevance=0.9)
    none = checks.score("Select Access tokens, then Add new token.", src, relevance=0.9)
    assert good.citations_ok and good.total > 0.9
    assert not bad.citations_ok and not none.citations_ok and bad.total < good.total


def test_extractive_writer_cites_sources():
    d = llm.write("how do I revoke a token", ["Tokens > Revoke\nSelect Revoke next to the token. It stops working."], "en", "extractive")
    assert "[1]" in d.text and d.provider == "extractive"


def test_citations_to_the_same_section_are_merged_and_renumbered():
    cites = [
        {"n": 1, "title": "SSH", "heading": "Add an SSH key", "url": "u/ssh/#add", "doc": "ssh.md"},
        {"n": 2, "title": "SSH", "heading": "Add an SSH key", "url": "u/ssh/#add", "doc": "ssh.md"},
        {"n": 4, "title": "Tokens", "heading": "Create a token", "url": "u/tokens/#create", "doc": "tokens.md"},
    ]
    text, merged = checks.merge_citations("Copy the key [1]. Open SSH keys [2]. Or use a token [4].", cites)
    assert text == "Copy the key [1]. Open SSH keys [1]. Or use a token [2]."
    assert [(c["n"], c["heading"]) for c in merged] == [(1, "Add an SSH key"), (2, "Create a token")]


def test_merge_keeps_distinct_sections():
    cites = [{"n": 1, "title": "A", "heading": "One", "url": "u/a/", "doc": "a"}, {"n": 2, "title": "A", "heading": "Two", "url": "u/a/", "doc": "a"}]
    text, merged = checks.merge_citations("x [2] y [1]", cites)
    assert text == "x [2] y [1]" and [c["n"] for c in merged] == [1, 2]
