# Uçuş Hakkım

Was your flight late, cancelled or overbooked? Tell the app what happened in your own words, in Turkish. It tells you how many euros the airline owes you, why, and writes the petition.

<img src="report/figures/app.jpg" width="49%" alt="A passenger's story and the amount the airline owes"> <img src="report/figures/petition.jpg" width="49%" alt="The petition for the same story and the box for questions">

Term project for Prompt Engineering. Report in Turkish: [report/rapor.pdf](report/rapor.pdf)

## How it works

```
story ──▶ 1 Understand ──▶ 2 Calculate ──▶ 3 Explain ──▶ amount, reason, petition
          language model    plain Python    language model
```

1. **Understand.** The model fills in nine facts as JSON: what happened, from where to where, how late, why. It does not convert anything, it copies the passenger's own words, such as "3 saat 50dk". [app/reading.py](app/reading.py) turns them into numbers and drops every city and duration that is not in the story. What the passenger did not write stays `null`.
2. **Calculate.** `hak_hesapla` in [app/rules.py](app/rules.py) applies the Turkish air passenger regulation ([SHY-YOLCU](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=15549&MevzuatTur=7&MevzuatTertip=5)). No model here, because a language model cannot be trusted with distances, hours and legal limits. If a fact is missing, the app asks one question instead of guessing.
3. **Explain.** The model puts the result into plain words and rewrites the story for the petition. Code adds the amount and the articles, and rejects a text with a number that the model was not given.

A second box answers free questions such as "who pays for the hotel?" with RAG: one prompt picks three of the 20 articles, another answers only from them and names its source. If the regulation says nothing about the topic, the app should say that it found no answer. It did so for 10 of 14 such questions.

## Prompt engineering

| Technique | Where |
|---|---|
| Role prompting, few-shot | all five prompts |
| Structured output | understanding the story, both steps of the question box |
| Prompt chaining, tool calling | understand → `hak_hesapla` → explain |
| RAG | the question box |
| Output checks, prompt injection rule | story, explanation, petition |

There are 120 stories: 40 to develop the prompt, 40 to validate it and 40 to test it. Half of them are typed badly, without punctuation or Turkish letters and with typos. The test stories were scored once, after the prompt was frozen.

![Prompt versions](report/figures/versions.png)

| | Development | Validation | Test |
|---|---|---|---|
| First prompt | 1/40 | 0/40 | |
| Final prompt | 40/40 | 37/40 | 32/40 |

In the test 2 of the 40 answers were a wrong amount, the other 6 misses were a question that was not needed. [prompts/README.md](prompts/README.md) tells what changed in each version. [results/README.md](results/README.md) has all measurements, also for typos, attacks, nine models and an English version of the prompt.

## Run it

1. Install [LM Studio](https://lmstudio.ai), download `gemma-4-e2b-it` and start the server in the Developer tab.
2. Then:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.server
```

Open http://localhost:5002. The model runs on your own computer and nothing is sent to the internet.

Any other server that speaks the OpenAI chat format works too. Set `LLM_URL`, `LLM_MODEL` and, if it needs one, `LLM_KEY`.

## Test it

```bash
python -m pytest                                       # the code around the model, no model needed
python -m tests.evaluate understand --set dogrulama    # the final prompt on the 40 validation stories
python -m tests.evaluate_rag                           # the question box
python -m tests.experiments typing                     # typos, attacks and other experiments
```

## Folders

| | |
|---|---|
| [app](app) | the prompt chain, the code that checks it, the calculator, the web page |
| [prompts](prompts) | the five prompts and the earlier versions of the main one |
| [data](data) | the regulation, its rules in plain words, airport positions |
| [tests](tests) | 120 stories, 62 questions, 16 attacks, the scripts that score them |
| [results](results) | every answer and the summary |
| [report](report) | the project report |

The app is for information, not legal advice. Airport positions come from [OurAirports](https://ourairports.com/data/) (public domain).

Made by Arda Aydın, December 2026.
