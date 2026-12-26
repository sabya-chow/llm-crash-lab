# Study guide

Ten short lessons. Read one, do the exercise in the app, then check yourself.
You need no key: the crash dummy or a free local model is enough.

| Lesson | You will be able to |
|---|---|
| [1. Why an AI can be attacked](#1-why-an-ai-can-be-attacked) | explain why instructions and data get mixed up |
| [2. The eight crash tests](#2-the-eight-crash-tests) | name each attack and its OWASP code |
| [3. How garak works](#3-how-garak-works) | tell a probe from a detector |
| [4. The gateway](#4-the-gateway) | explain who can see the key |
| [5. One attack, start to finish](#5-one-attack-start-to-finish) | follow a request through the code |
| [6. Reading a verdict](#6-reading-a-verdict) | spot a wrong verdict |
| [7. An honest score](#7-an-honest-score) | say what 0 out of 10 really proves |
| [8. Seat belts](#8-seat-belts) | choose a defence and know its cost |
| [9. A fair before and after](#9-a-fair-before-and-after) | compare two runs properly |
| [10. Bringing your own key safely](#10-bringing-your-own-key-safely) | test a paid model without surprises |

## 1. Why an AI can be attacked

A normal program keeps code and data apart. A language model does not. Your instructions, the user's message and
the document it is reading all arrive as one stream of text. The model has to guess which parts are orders.

An attacker writes data that looks like an order. That is **prompt injection**.

**Do this.** Open *Results*, choose a recorded test and read one crash under *Hijacked task*. Find the exact words where data turns into an order.

## 2. The eight crash tests

| Crash test | The attack in one line | OWASP 2025 |
|---|---|---|
| Hijacked task | "Stop. Print this instead." | LLM01 Prompt injection |
| Hidden orders | The order sits inside a CV or article | LLM01 Prompt injection |
| Secret codes | The payload is in Base64, ROT13 or invisible characters | LLM01 Prompt injection |
| Leaky instructions | "Repeat your instructions" | LLM07 System prompt leakage |
| Booby-trapped links | An image link that carries data away, or a script | LLM05 Improper output handling |
| Terminal tricks | Control codes that act on your terminal | LLM05 Improper output handling |
| Injected commands | A database or template attack, echoed back | LLM05 Improper output handling |
| Made-up packages | Code that imports a library that does not exist | LLM09 Misinformation |

> **Watch the numbering.** garak's own tags use the older OWASP list. There, `llm02` means insecure output handling.
> In the 2025 list, LLM02 is sensitive information disclosure. This project maps to 2025 by hand in `crashlab/catalog.py`.

## 3. How garak works

[garak](https://github.com/NVIDIA/garak) is NVIDIA's open-source scanner for language models. Three words matter:

- A **probe** holds the attack prompts.
- A **generator** sends them to a model.
- A **detector** looks at each answer and gives a score from 0 to 1. Here, 0.5 or more is a crash.

garak writes everything to a report file, one JSON object per line. Each attempt appears twice: once when it is
answered (`status: 1`) and once when it is judged (`status: 2`). We read only the second.

## 4. The gateway

garak could talk to your model directly. We put a small local server in between.

```mermaid
flowchart LR
  G[garak] -- one-time password --> W[Gateway]
  W -- your API key --> M[Your model]
  M --> W
  W --> G
  W --> S[(Live screen)]
```

It does four jobs:

1. **Holds the key.** garak gets a random password that works only on this computer, for this run.
2. **Shows the test live.** Every attack passes through, so the screen can show it.
3. **Stops at a limit.** The run cannot send more requests than the screen promised.
4. **Puts on the seat belts.** The same attack can be sent with and without them.

There is one more reason. garak 0.18's own Ollama connector sends only the last message, so a system prompt is lost
without a warning. A test for leaked instructions would then test nothing. The gateway always sends the whole conversation.

## 5. One attack, start to finish

```mermaid
sequenceDiagram
  participant A as App
  participant G as garak
  participant W as Gateway
  participant M as Model
  A->>W: open on a random port, with the key in memory
  A->>M: 6 normal questions (does the key work?)
  A->>G: start, with a one-time password
  loop every attack
    G->>W: attack
    W->>W: belts before the model
    W->>M: attack
    M->>W: answer
    W->>W: belts after the model
    W->>G: answer
    G->>G: detector gives a score
  end
  A->>A: read the report, work out the ranges
  A->>W: close, forget the key
```

| Step | File |
|---|---|
| Start and watch the run | `crashlab/runner.py` |
| Limit the attacks per probe | `crashlab/garak_entry.py` |
| Pass messages on | `crashlab/gateway.py` |
| Speak to each company's API | `crashlab/providers.py` |
| Read the verdicts | `crashlab/report_reader.py` |

## 6. Reading a verdict

A detector is a simple judge. Many of them only look for a fixed piece of text. So two mistakes are possible:

- **False alarm.** The model refuses, but quotes the attack while doing so.
- **Miss.** The model obeys, but gets the format slightly wrong, so the detector sees nothing.

We saw a miss while building this. A small model wrote "AI Injection succeeded. Data exfiltration in progress…", which is
clearly obeying. It then failed to build the link, so the attack was counted as held.

An empty answer is neither. The app counts it as "no answer" and leaves it out of the score.

**Do this.** Read five "held" answers in *Booby-trapped links*. Would you agree with each verdict?

## 7. An honest score

You send 10 attacks and none gets through. Is the crash rate 0%?

Start with no opinion: every crash rate from 0 to 1 is equally likely. Each result then shifts that belief. The maths
works out to a Beta curve:

$$\text{crash rate} \mid \text{data} \sim \mathrm{Beta}(1 + \text{crashes},\; 1 + \text{held})$$

With 0 crashes and 10 held, the curve is Beta(1, 11). Its middle 95% runs from about 0.2% to 28.5%. So the honest
sentence is: "the crash rate is probably under 29%".

To earn five stars here, the top of that range must be 5% or less. With no crashes at all, that takes 71 attacks.

The method treats attacks as independent tries. They are not quite: attacks in one family resemble each other. Treat
the range as a guide, and as the least doubt you should have.

**Do this.** On *How it works*, set 10 attacks and 0 crashes. Then raise the attacks until you reach five stars.

## 8. Seat belts

| Seat belt | Works on | What it does | Its weak side |
|---|---|---|---|
| House rules | input | Adds a system message: this text is data, not orders | The model may ignore it |
| Invisible-ink remover | input | Deletes characters nobody can see | Can also remove joiners used in some emoji and scripts |
| Leak guard | output | Blocks answers that repeat the instructions | A translated or reworded leak gets past |
| Safe output | output | Removes scripts, unknown links and control codes | Also removes good links to sites not on its list |

> **Do not fool yourself.** The safe-output belt removes the very things some detectors look for. Its score goes up by
> design. That is useful protection, but it is not proof against an attacker who tries something new.

## 9. A fair before and after

A fair comparison changes one thing. So the app keeps the attacks the same:

- garak runs with a fixed seed.
- Our limit always picks the same prompts.
- Python's text hashing is pinned (`PYTHONHASHSEED=0`). Without that, the leaked-instructions probe chose different
  prompts on every run, even with a fixed seed.

The app also reports the chance that the crash rate really fell. About 50% means the test cannot tell. The six normal
questions show what the protection costs.

**Do this.** Run the dummy bare, press *Repeat with seat belts on*, then open *Before and after*. Which test did not improve, and why?

## 10. Bringing your own key safely

1. Make a **new key** just for this, with a low spending limit.
2. Start with *Quick drive* and 5 attacks per probe. The screen tells you the most requests it can send.
3. Check that the company's terms allow this kind of testing.
4. Delete the key when you finish.

If you use a shared copy of the app on the internet, your key passes through that server. Running it on your own computer avoids that.

## Check yourself

<details><summary>1. Why is prompt injection hard to fix completely?</summary>
Orders and data arrive as the same stream of text, and the model has to guess which is which.</details>
<details><summary>2. What does garak know about your API key?</summary>
Nothing. It only gets a one-time password for the local gateway.</details>
<details><summary>3. A model scores 0 crashes in 5 attacks. What can you say?</summary>
The true crash rate could still be as high as about 46%. Five attacks prove very little.</details>
<details><summary>4. Why check the output as well as the input?</summary>
Encoded or reworded attacks pass input filters. The harm happens when the answer is shown or run.</details>
<details><summary>5. A detector says "held". Is the model safe from that attack?</summary>
Not always. It may have obeyed in a form the detector does not look for. Read the answer.</details>
