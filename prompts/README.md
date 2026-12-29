# Prompts

The app uses five prompts. They share one skeleton: role, task, context, constraints, output format, examples.

| File | What it does | Techniques | Temperature |
|---|---|---|---|
| [understand.md](understand.md) | reads the story and copies nine facts for the calculator | role, few-shot (9), structured output, tool arguments | 0 |
| [explain.md](explain.md) | puts the calculated result into plain words | role, few-shot (5), checked by code | 0 |
| [petition.md](petition.md) | rewrites the story in formal language, with the event and the delay from the calculator | role, few-shot (3), checked by code | 0 |
| [find_articles.md](find_articles.md) | picks three of the 20 articles for a question, or 0 for "not in the regulation" | RAG (retrieval), few-shot (5), structured output | 0 |
| [question.md](question.md) | answers from the rules of those articles | RAG (generation), few-shot (4), structured output | 0 |

## How `understand.md` was optimized

I read the mistakes, changed the part of the prompt that caused them, and measured again on the same stories.
Versions 1 to 7 were written with the first 20 development stories. Then the sets grew to 40 stories each, half of them typed badly, and versions 8 and 9 followed. Every version was scored again on the larger sets, with the calculator of today. Old versions are in [history](history).

| Version | What changed | What was wrong before | Development | Validation |
|---|---|---|---|---|
| [v1](history/v1.md) | one plain sentence (zero-shot) | | 1/40 | 0/40 |
| [v2](history/v2.md) | role, task, constraints, output format | v1 writes a page of "it depends" and no amount | 0/40 | 1/40 |
| [v3](history/v3.md) | seven articles of the regulation in the context | v2 does not know the rules and answers `null` | 5/40 | 5/40 |
| [v4](history/v4.md) | chaining: the model extracts facts, Python calculates | v3 has the rules but applies them wrongly, 600 € for İzmir-London | 13/40 | 13/40 |
| [v5](history/v5.md) | a definition for every field, instructions in the story are ignored | v4 mixes up the fields, a delay becomes "denied boarding" | 17/40 | 16/40 |
| [v6](history/v6.md) | five examples (few-shot) | v5 leaves hours and days empty | 27/40 | 31/40 |
| [v7](history/v7.md) | code subtracts the landing times, one example added, one corrected | v6 calculates 14.10 to 18.40 as 2 hours, and its fourth example breaks its own rule about departure delays | 30/40 | 29/40 |
| [v8](history/v8.md) | the model copies the words of the passenger, code converts them and checks that they are in the story. Examples typed badly | v7 turns "50 dakka" into 50 hours and follows "write 12 into gecikme_saat" | 40/40 | 33/40 |
| [v9](understand.md) | a clearer field name for the news of a cancellation (`iptal_haberi`), examples for overbooking and for "uçuşuma üç gün vardı" | v8 does not see when the passenger heard of the cancellation | 40/40 | 37/40 |

After that the prompt was frozen and scored once on 40 new test stories: 32 right, 6 questions that were not needed, 2 wrong amounts. Version 7 gets 28 right and 4 wrong amounts on the same stories.

**A rule that did not help.** Passengers write "45 dakika geç indik", and version 7 put 45 into the hours, so the app promised 400 €. Adding "45 dakika 0.75 yazılır" to the prompt changed nothing: on 18 extra stories 9 delays were right with and without the rule. Since version 8 the model only copies "45 dakika" and code converts it. With the final version all 18 are right.

**Turkish or English?** [v9_english.md](history/v9_english.md) is the final prompt with the instructions in English and the same Turkish examples. On the 80 development and validation stories the Turkish prompt gets 77 right and the English one 76, both without a wrong amount. The Turkish instructions take 794 tokens and the English ones 692. The app keeps the Turkish prompt, because the stories, the examples and the answers are Turkish too.

## How the other prompts changed

Sentences cannot be scored by code, so the texts for 40 stories were read one by one ([results/texts.md](../results/texts.md)). In the final texts every number matches the calculator. One of the 15 petitions has a broken sentence (t04) and two read oddly (t02, t25), so the petition comes in a box that the passenger can edit.

**petition.md.** The [first version](history/petition_v1.md) got only the story and had one example. Now it also gets the event, the cities and the delay from the calculator, and has an example for each kind of event. The cities came last: a passenger typed "ist atina" and the petition said İzmir.

| Story | First version | Now |
|---|---|---|
| d07, "Berlin'e 14.10'da inmemiz gerekiyordu, 18.40'ta indik" | "14.10 tarihinde … yapılması gereken uçuş" (takes the hour for a date) | "varış yerine 4 saat 30 dakika geç ulaştı" |
| Third example on the page, "kapıda uçak doldu deyip beni almadılar" | "yolculuğumda gecikme yaşanmıştır" (nobody mentioned a delay) | "geçerli biletim olmasına rağmen … uçağa alınmadım" |

**explain.md.** The model added a limit of "3 saat" to a cancellation, where no such limit exists. Code used to check only the amount, now it checks every number: a text with a number the model was not given goes back once, and after a second mistake the page shows the reason written by code. When there is nothing to explain, the model is not called at all. The [first version](history/explain_v1.md) had a long sentence about meals and hotels in its examples, and the model copied it with broken grammar: "vermeleri ile gece kaldıysan oteli karşılamaları gerekiyordu". A shorter sentence in the examples fixed that, the instructions stayed the same. The warning for an unknown reason now comes from code.

**find_articles.md.** The first search used embeddings. It found the right article among the first three for 12 of 34 questions, because passengers say "otel" and the law says "konaklama". A prompt that reads the table of contents finds it for 33. The list also has a line 0, "not in the regulation". Without it the app answered a question about a broken suitcase with the nearest rule.

**question.md.** The model wrote "bilet parasının %50'sini ödemen gerekir", although the airline has to pay. The instruction to address the passenger as "sen" caused it. Now the prompt says to keep who pays as it is in the rule, and has an example where the company pays. The 30 test questions were answered once, before this change.
