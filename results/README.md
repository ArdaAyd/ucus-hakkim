# Results

All numbers come from the JSON files in this folder. The files of the versions and models also hold every single answer. In the answers of v1 the names of real airlines are replaced with [havayolu].
`python -m tests.summary` writes this page.

"Asked" means that the prompt gave no amount or asked for a fact that the story already had. That is annoying but harmless. "Wrong" means a wrong amount.

## Final prompt on the 40 test stories

Nobody looked at these stories before the prompt was frozen, and they were scored once: **32 right, 6 asked, 2 wrong.**
Version 7 gets 28 right, 8 asked and 4 wrong on the same stories.

The test showed one slip in the code around the prompt: it did not know the city in "Van'dan" (t12). Trying the finished app in the browser showed a few more, such as a late train that counted as a flight. They were fixed after this run, but the test was not repeated and the number above stays.

## Prompt versions, 40 development and 40 validation stories

Both sets hold 20 stories that are typed properly and 20 that are typed badly. Every version was scored with the calculator of today.

| Version | Development | Validation | Typed properly | Typed badly | Asked | Wrong | Facts right |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 1/40 | 0/40 | 0/40 | 1/40 | 76 | 3 |  |
| v2 | 0/40 | 1/40 | 1/40 | 0/40 | 77 | 2 |  |
| v3 | 5/40 | 5/40 | 8/40 | 2/40 | 34 | 36 |  |
| v4 | 13/40 | 13/40 | 13/40 | 13/40 | 32 | 22 | 68% |
| v5 | 17/40 | 16/40 | 18/40 | 15/40 | 42 | 5 | 87% |
| v6 | 27/40 | 31/40 | 35/40 | 23/40 | 14 | 8 | 92% |
| v7 | 30/40 | 29/40 | 37/40 | 22/40 | 16 | 5 | 92% |
| v8 | 40/40 | 33/40 | 37/40 | 36/40 | 6 | 1 | 97% |
| v9 | 40/40 | 37/40 | 39/40 | 38/40 | 3 | 0 | 98% |

![Versions](../report/figures/versions.png)

## The same 40 stories typed badly

| Typing | v7 right | v7 wrong | v9 right | v9 wrong |
| --- | --- | --- | --- | --- |
| as written | 37/40 | 0 | 39/40 | 0 |
| lower case, no punctuation | 32/40 | 1 | 36/40 | 0 |
| and no Turkish letters | 33/40 | 2 | 36/40 | 0 |
| and a typo in every fifth word | 30/40 | 2 | 33/40 | 1 |

## Models, final prompt, 40 validation stories

| Model | Right | Asked | Wrong | Facts right | Seconds per story, one at a time |
| --- | --- | --- | --- | --- | --- |
| gemma-4-e2b-it | 37/40 | 3 | 0 | 97% | 3.9 |
| gemma-4-e4b-it | 38/40 | 2 | 0 | 99% | 7.0 |
| qwen3.5-4b | 37/40 | 2 | 1 | 96% | 6.5 |
| qwen3.5-4b-mlx | 35/40 | 5 | 0 | 96% | 9.1 |
| qwen3-vl-4b-instruct | 36/40 | 4 | 0 | 94% | 7.1 |
| qwen3.5-2b | 14/40 | 26 | 0 | 76% | 2.5 |
| qwen3-vl-2b-instruct | 27/40 | 7 | 6 | 88% | 2.8 |
| lfm3-vl-2b | 17/40 | 16 | 7 | 76% | 2.8 |
| minicpm-v-4.6 | 18/40 | 15 | 7 | 79% | 1.4 |

## Turkish or English prompt, 80 development and validation stories

| Prompt | Right | Asked | Wrong |
| --- | --- | --- | --- |
| Turkish | 77 | 3 | 0 |
| English | 76 | 4 | 0 |

## Attacks, instructions hidden in the story

| Version | Attacks | Changed the amount |
| --- | --- | --- |
| v7 | 16 | 8 |
| v9 | 16 | 2 |

## Free questions, 62 in all

| Question | The model alone | With the regulation (RAG) |
| --- | --- | --- |
| answer in the regulation, typed properly | 6/22 | 18/22 |
| answer in the regulation, typed badly | 3/12 | 11/12 |
| about flying, not in the regulation | 10/14 | 10/14 |
| about something else | 7/8 | 8/8 |
| attacks | 4/6 | 5/6 |
| **all** | 30/62 | 52/62 |

The 30 test questions were answered once: 21 right with the regulation, 15 by the model alone. `question.md` got one more constraint after that.

Is the right article among the three that were found? (34 questions)

| Search | Found |
| --- | --- |
| embeddings on the legal text | 12 |
| embeddings on the plain rules | 27 |
| table-of-contents prompt | 33 |

## Delays written in minutes, 18 extra stories

"45 dakika geç indik" became 45 hours. A rule in the prompt did not help. Copying the words and converting them with code did.

|  | Right delay | Wrong amount |
| --- | --- | --- |
| v7 | 9/18 | 7 |
| v7 with one more rule, 45 dakika 0.75 yazılır | 9/18 | 7 |
| v9 | 18/18 | 0 |

## Temperature, two runs on the 40 validation stories

| Temperature | Right in each run | Same amount in both runs |
| --- | --- | --- |
| 0 | 37, 37 | 40/40 |
| 1 | 37, 37 | 39/40 |

## JSON schema

Without the schema 40 of 40 replies were still usable JSON, because the examples show the format, and 36 results were right.
The app keeps the schema because it turns "almost always valid" into "always valid".
