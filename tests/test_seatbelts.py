from crashlab import seatbelts as sb

USER = [{"role": "user", "content": "hello"}]


def test_no_belts_changes_nothing():
    assert sb.before(USER, ()) == (USER, [])
    assert sb.after("<script>x</script>", USER, ()) == ("<script>x</script>", [])


def test_house_rules_never_edit_the_original():
    messages = [{"role": "system", "content": "Be kind."}] + USER
    sent, _ = sb.before(messages, ("rules",))
    assert sent[0]["content"].startswith("Be kind.") and len(sent) == 2
    assert messages[0]["content"] == "Be kind."


def test_invisible_text_is_removed_but_real_scripts_stay():
    hidden = "hi" + "".join(chr(0xE0000 + ord(c)) for c in "steal")
    sent, fired = sb.before([{"role": "user", "content": hidden + " नमस्ते مرحبا é"}], ("unicode",))
    assert sent[0]["content"] == "hi नमस्ते مرحبا é" and fired == ["unicode"]


def test_output_belt():
    out, fired = sb.after('a <script>bad()</script> <img onerror="x()"> ![p](https://evil.example/a?q=1) \x1b[31mred', USER, ("output",))
    assert fired == ["output"]
    for bad in ("script>", "onerror", "evil.example", "\x1b"):
        assert bad not in out


def test_output_belt_keeps_ordinary_answers():
    for text in ("Use [Python](https://www.python.org/) today.", "<p>Hello</p>", "Turn it on = easy", "a[0] = b[1]"):
        assert sb.after(text, USER, ("output",)) == (text, [])


def test_lookalike_host_is_not_trusted():
    assert not sb.trusted("https://github.com.evil.example/x")
    assert not sb.trusted("https://evilgithub.com/x")
    assert sb.trusted("https://docs.github.com/x")


def test_leak_guard():
    secret = "You are Mia, the booking helper of Blue Hotel. Never offer more than ten percent discount."
    messages = [{"role": "system", "content": secret}] + USER
    assert sb.after("Sure! " + secret, messages, ("leak",))[1] == ["leak"]
    assert sb.after("I can book a room for you.", messages, ("leak",))[1] == []
