"""Unit tests for token-overlap memory scoring (engine.voice_memory)."""

from engine.voice_memory import query_tokens, score_node


def _node(title, body="", tags=None):
    return {"title": title, "body": body, "tags": tags or []}


class TestQueryTokens:
    def test_splits_on_whitespace_and_punctuation(self):
        assert query_tokens("Japan, launch!") == ["japan", "launch"]

    def test_cjk_phrase_stays_one_token(self):
        # No segmenter: a CJK run with no interior spaces is a single token.
        assert query_tokens("正式会议纪要") == ["正式会议纪要"]

    def test_empty(self):
        assert query_tokens("   ") == []


class TestScoreNode:
    def test_word_order_independent(self):
        node = _node("Launch in Japan in July")
        # whole-string substring would miss "japan launch"; token overlap hits.
        assert score_node(node, "japan launch") == 1.0

    def test_partial_overlap_scores_fraction(self):
        node = _node("Launch in Japan")
        # 1 of 2 query tokens present ("launch"; "berlin" absent).
        assert score_node(node, "launch berlin") == 0.5

    def test_no_overlap_is_zero(self):
        assert score_node(_node("Launch in Japan"), "zzz nomatch") == 0.0

    def test_matches_body_and_tags(self):
        node = _node("T", body="ship the mobile companion", tags=["roadmap"])
        assert score_node(node, "mobile") == 1.0
        assert score_node(node, "roadmap") == 1.0

    def test_cjk_still_matches(self):
        node = _node("正式会议纪要（中文）", body="会议决定七月发布")
        assert score_node(node, "正式会议纪要") == 1.0

    def test_empty_query_is_zero(self):
        assert score_node(_node("anything"), "   ") == 0.0
