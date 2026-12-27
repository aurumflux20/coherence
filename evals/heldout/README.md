# Held-out-publisher evaluation (Dec 27 2026)

Scripts used for rounds 5-8: score Coherence with each public-data publisher held out of the sentence
reader's training. They read labels and transcripts from local working folders (not in git: they hold
session text). Labels are model-drafted and unverified.

- ft_lopo3.py: train the reader with one publisher left out (EXTRA= adds other-agent sentences, training only)
- pubscore.py / pubagg.py / pubeval.sh: full-audit scoring broken down by publisher
- fastsent.py: fast sentence-level proxy (matches the full audit on the sets checked)
- feats.py / cutoff.py: recall at 95% precision for reader, rules and a combined score
- pool_oh.py: pick OpenHands (SWE-Gym, MIT) sentences where rules and reader disagree
- DECISIONS.md: Rule W2, the frozen decision list for works / confirmed / done lines
