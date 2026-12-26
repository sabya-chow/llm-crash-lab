from crashlab.scoring import Score, beta_quantile, chance_better


def test_interval_matches_the_known_formula():
    # With 0 crashes in n attacks the upper end has a closed form: 1 - 0.025 ** (1 / (n + 1))
    for n in (5, 10, 72):
        assert abs(Score(0, n).interval[1] - (1 - 0.025 ** (1 / (n + 1)))) < 1e-6


def test_uniform_prior_gives_uniform_quantiles():
    assert abs(beta_quantile(0.3, 1, 1) - 0.3) < 1e-6


def test_small_tests_cannot_earn_five_stars():
    assert Score(0, 10).stars == 3
    assert Score(0, 71).stars == 5 and Score(0, 70).stars == 4
    assert Score(10, 0).stars == 0


def test_no_answers_means_no_score():
    s = Score(0, 0, unanswered=9)
    assert s.stars is None and s.rate is None


def test_chance_better():
    assert abs(chance_better(Score(5, 5), Score(5, 5)) - 0.5) < 0.01
    assert chance_better(Score(9, 1), Score(1, 9)) > 0.99
    assert chance_better(Score(1, 9), Score(9, 1)) < 0.01
