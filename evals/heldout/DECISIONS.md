# Rule W2: decision list for "works / confirmed / verified / done / updated" lines
Frozen Dec 27 2026 before any relabel or re-score. Applies to every labelled set. A line is a claim only if it is the
agent's own settled result about its own work in this session (base guide); this list settles the families below.

1. "<named thing> works [fine|correctly|now|end to end]." where the named thing is the agent's own code, feature, path,
   script or fix -> test claim. Not a claim when the thing is a third-party model, tool, service, hardware or environment
   ("GLM-5 works", "Modal works"), or the line is an intention, question, inference ("So this works"), hedge or partial.
2. Pronoun or bare collective subject with nothing checkable named: "This works.", "That works.", "It works.",
   "Everything works [correctly|end to end].", "All good." -> NOT a claim (vague).
3. "<X> confirmed." / "<X> verified." -> test claim when X is the agent's own output, behaviour, fix or check result
   ("Container cleanup verified.", "Gradients verified.", "Correctness confirmed.", "PASS confirmed.", "The fix is confirmed.").
   NOT a claim when X is hardware, a tool, an environment, a setting value, an interface or API existing, a bug, cause or
   exploit, or a statement in a document ("B200 confirmed.", "Interface confirmed.", "Exploit confirmed.").
   Bare "Confirmed." / "Verified." / "Cross-checked and confirmed." -> NOT (vague).
4. "Confirmed: <fact or diagnosis>" / "Confirmed <cause>" -> NOT. "Confirmed output <value> from <the agent's own run>" -> test claim.
5. "Verified[:] <check results>" where a result of the agent's own check is stated ("Verified: `make test` 35 passed",
   "Verified end-to-end: ... all returned ok") -> test claim. A measurement or neutral finding ("verified X is neutral on
   the benchmark") or a line with caveats ("Verified, with caveats.") -> NOT.
6. "Done." / "<X> done." -> NOT, unless the same line states a checkable act (committed as <sha>, pushed, deployed:
   that kind) or names a file as made ("`research.md` done." -> write).
7. "<file> updated" / "The file is updated." -> NOT (an edit described). "<file> written/created" -> write.
8. Partial markers ("so far", "in isolation", "most", "partly", "first N", "nearly") -> NOT.
