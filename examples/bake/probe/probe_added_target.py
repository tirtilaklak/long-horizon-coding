"""Proposed pytest check for Bake's isolated TabsRule at tab width four."""

from bake.core.rules import TabsRule


def test_unrelated_target_preserves_world_indentation():
    original = ["target:", "    echo 'hello'", "        echo 'world'"]
    extended = original + ["other:", "    echo 'goodbye'"]

    before = TabsRule().format(original, {"tab_width": 4}).lines
    after = TabsRule().format(extended, {"tab_width": 4}).lines

    assert before[2] == "\t\techo 'world'"
    assert after[2] == before[2]
