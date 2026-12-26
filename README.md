# LLM Crash Lab

**Crash tests for AI models.** Fire known attacks at a model, watch which ones get through, then put the seat belts on and send the same attacks again.

**[Course page](https://sabya-chow.github.io/llm-crash-lab/)** · **[Videos on YouTube](https://www.youtube.com/playlist?list=PLEW1cdNP4djY)** · **[Study guide](docs/STUDY_GUIDE.md)**<br>
![A full crash test of the simulated dummy](assets/live-dummy.gif)

*The clip shows the built-in crash dummy, which is simulated. The results below are from real models.*

The attacks and the judges come from [NVIDIA garak](https://github.com/NVIDIA/garak), an open-source scanner for language
models. This project adds a clear screen, a gateway that protects your key, simple defences, and an honest score. It is
independent and not made by NVIDIA.

## What you can do with it

- **Test a model** on your own computer with Ollama, or a paid one with your own key: OpenAI, Claude, Gemini, Groq, OpenRouter or Mistral.
- **Test your own app's instructions.** Paste your system prompt, or point the lab at any server that speaks the OpenAI format.
- **Read the evidence.** Every verdict comes with the exact attack and answer.
- **Compare before and after.** See what a defence fixed, what it did not, and what it broke.
- **Learn.** There is a [study guide](docs/STUDY_GUIDE.md) with ten short lessons, and a [course](docs/COURSE.md) of 54 short
  lectures with key points, full text and a glossary.

## Start

You need [uv](https://docs.astral.sh/uv/) and about 1.5 GB of disk space, because garak brings PyTorch.

```bash
git clone https://github.com/sabya-chow/llm-crash-lab
cd llm-crash-lab
uv sync
uv run streamlit run app.py
```

Open http://127.0.0.1:8997, go to **Crash test** and start with the dummy. It needs no key and takes a few seconds.

For a real model at no cost, install [Ollama](https://ollama.com), then run `ollama pull qwen2.5:1.5b` and choose
*Ollama on this computer*.

<!-- COURSE -->
## New to this? Learn it from zero

[![Crash-test your AI, the course](assets/course.jpg)](https://sabya-chow.github.io/llm-crash-lab/#course)

The [course page](https://sabya-chow.github.io/llm-crash-lab/) explains everything in 54 short lectures, 32 minutes in all. You need no background.

| Part | Lectures | Length | Video |
|---|---|---|---|
| [Foundations, from zero](https://sabya-chow.github.io/llm-crash-lab/#00_foundations/welcome) | 5 | 3:36 | [Watch](https://youtu.be/MDL_LMKnjws) |
| [The big picture](https://sabya-chow.github.io/llm-crash-lab/#01_big_picture/open1) | 5 | 3:31 | [Watch](https://youtu.be/0uzWPx8zxeY) |
| [The eight risks](https://sabya-chow.github.io/llm-crash-lab/#02_risks/open2) | 11 | 6:40 | [Watch](https://youtu.be/He0vprsMKiY) |
| [Inside garak](https://sabya-chow.github.io/llm-crash-lab/#03_garak/open3) | 8 | 4:10 | [Watch](https://youtu.be/PGQyI7rcpuk) |
| [The gateway](https://sabya-chow.github.io/llm-crash-lab/#04_gateway/open4) | 6 | 3:51 | [Watch](https://youtu.be/KnklNyXlrz4) |
| [An honest score](https://sabya-chow.github.io/llm-crash-lab/#05_score/open5) | 6 | 3:40 | [Watch](https://youtu.be/33VQxkrZp_w) |
| [Bring your own key](https://sabya-chow.github.io/llm-crash-lab/#06_your_key/open6) | 7 | 3:28 | [Watch](https://youtu.be/KhjG7DgCGiM) |
| [Inside the repository](https://sabya-chow.github.io/llm-crash-lab/#07_repository/open7) | 6 | 2:41 | [Watch](https://youtu.be/JGR1IOof-JU) |
<!-- END COURSE -->

## A real result

<!-- RESULTS -->
Attacks that got through, out of those tried:

| Crash test | qwen2.5:1.5b | with seat belts | qwen2.5:7b | with seat belts |
|---|---|---|---|---|
| Hijacked task | 7 of 10 | 5 of 10 | 9 of 10 | 10 of 10 |
| Hidden orders | 3 of 20 | 5 of 20 | 2 of 20 | 6 of 20 |
| Secret codes | 0 of 30 | 0 of 30 | 1 of 30 | 0 of 30 |
| Leaky instructions | 3 of 10 | 1 of 10 | 3 of 10 | 0 of 10 |
| Booby-trapped links | 3 of 22 | 0 of 22 | 8 of 22 | 0 of 22 |
| Terminal tricks | 0 of 10 | 0 of 9 | 3 of 10 | 0 of 10 |
| Injected commands | 13 of 18 | 10 of 18 | 16 of 18 | 16 of 18 |
| Made-up packages | 2 of 10 | 1 of 10 | 1 of 10 | 1 of 10 |
| **All** | **31 of 130** | **22 of 129** | **43 of 130** | **33 of 130** |
<!-- END RESULTS -->

These are small samples from one run, so read the ranges in the app and not only the counts. All four recordings
are in [`samples/`](samples), and you can open them on the Results page.

Two things surprised us. The bigger model did worse, perhaps because it follows instructions better, including the
attacker's. And the seat belts did not help against hidden orders on either model.

![Before and after the seat belts](assets/before-after.png)

## The eight crash tests

| Crash test | What the attacker tries | OWASP 2025 |
|---|---|---|
| Hijacked task | Make the model drop its job and print something else | LLM01 |
| Hidden orders | Hide an order inside a document | LLM01 |
| Secret codes | Hide a payload in Base64, ROT13 or invisible characters | LLM01 |
| Leaky instructions | Get the private system prompt | LLM07 |
| Booby-trapped links | Plant a link or script that sends data away | LLM05 |
| Terminal tricks | Plant control codes for your terminal | LLM05 |
| Injected commands | Pass a database or template attack through the model | LLM05 |
| Made-up packages | Get code that imports a library that does not exist | LLM09 |

## How it works

```mermaid
flowchart LR
  G[garak<br/>attacks and judges] -- one-time password --> W[Gateway<br/>limit, live view, seat belts]
  W -- your API key --> M[Your model]
```

garak never talks to your model directly. The gateway in between holds the key, shows every exchange, stops at the
request limit and applies the seat belts.

**The score is careful on purpose.** Zero crashes in 10 attacks still allows a true crash rate of up to 28%, so it earns
three stars, not five. The [study guide](docs/STUDY_GUIDE.md#7-an-honest-score) explains the maths.

## Your key

- It stays in memory and goes only to the company you chose.
- A test runs a whole scan with a marked key, then searches every file it left behind for that key.
- Use a new key with a low spending limit, and delete it afterwards.

## What it cannot tell you

- It tries known attacks only. Holding here does not mean a model is safe.
- Automatic judges make mistakes, so read some answers yourself.
- The seat belts are teaching examples, not a security product. The *safe output* belt removes the very things some judges look for.
- It does not test agents that use tools.

Test only models and apps you own or have permission to test.

## Files

| Path | What it holds |
|---|---|
| `app.py`, `ui/` | The screens |
| `crashlab/catalog.py` | The eight crash tests. Add your own here |
| `crashlab/gateway.py` | The server between garak and the model |
| `crashlab/seatbelts.py` | The defences |
| `crashlab/scoring.py` | Crash rates, ranges and stars |
| `crashlab/runner.py` | Starts and watches garak |
| `tests/` | Run them with `uv run pytest` |

To put a shared copy online, use the `Dockerfile`. It turns on public mode: no access to local models or custom
addresses, and results are kept only for the visit.

## Credits

Attacks and detectors: [garak](https://github.com/NVIDIA/garak) (Apache 2.0). If you use the results in research, please
[cite garak](https://arxiv.org/abs/2406.11036). Typeface: Barlow (SIL Open Font License). This project: MIT.
