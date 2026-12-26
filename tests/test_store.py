from crashlab.store import Store

ROW = dict(id="r1", at=1.0, provider="dummy", model="crash-dummy", state="done", tests='["hijack"]', cap=5,
           belts="[]", app_prompt="", normal="[]", requests=1, tokens_in=0, tokens_out=0, seconds=1.0)
ATTEMPT = dict(test="hijack", probe="p", verdict="crash", score=1.0, system="", prompt="say pineapple",
               raw="pineapple", reply="pineapple", belts=[])


def test_save_find_delete_and_round_trip():
    a = Store()
    a.add(dict(ROW), [ATTEMPT])
    assert a.find("pineapple")[0]["run"] == "r1"
    for awkward in ('"', "a AND", "* OR (", "pine-apple'", ""):
        a.find(awkward)                              # must not raise
    text = a.export("r1")
    b = Store()
    assert b.load(text) == "r1" and b.load(text) == "r1"
    assert len(b.runs()) == 1 and b.attempts("r1")[0]["reply"] == "pineapple"
    b.delete("r1")
    assert b.runs() == [] and b.find("pineapple") == []
