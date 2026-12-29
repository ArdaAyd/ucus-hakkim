"""Type a story the way people type on a phone. Every style keeps the damage of the one before it.

The same story always gets the same typos, so a run can be repeated.
"""
import random
import re


def no_punctuation(text):
    """'İzmir'den Londra'ya uçtum. 14.10'da indik!' -> 'izmirden londraya uçtum 14.10da indik'"""
    text = text.replace("İ", "i").replace("I", "ı").lower()
    text = re.sub(r"['’\"!?;()]", "", text)
    return " ".join(re.sub(r"[.,:](?!\d)|(?<!\d)[.,:]", "", text).split())


def no_turkish_letters(text):
    return no_punctuation(text).translate(str.maketrans("çğıöşü", "cgiosu"))


def typos(text):
    """One word in five loses a letter, gets one twice or has two swapped."""
    dice = random.Random(text)
    words = no_turkish_letters(text).split()
    long_words = [i for i, w in enumerate(words) if len(w) > 3 and w.isalpha()]
    for i in dice.sample(long_words, round(len(words) / 5)):
        w, k = words[i], dice.randrange(1, len(words[i]) - 1)
        words[i] = dice.choice([w[:k] + w[k + 1:], w[:k] + w[k] + w[k:], w[:k] + w[k + 1] + w[k] + w[k + 2:]])
    return " ".join(words)


STYLES = {"düzgün": str, "noktasız": no_punctuation, "türkçe_harfsiz": no_turkish_letters, "yazım_hatalı": typos}
