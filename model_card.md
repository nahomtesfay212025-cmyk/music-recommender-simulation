# 🎧 Model Card: Music Recommender Simulation

## 1. Model Name  

**VibeMatch 1.0**

---

## 2. Intended Use  

VibeMatch takes a simple taste profile and predicts which songs in a small catalog a person would probably like.

It's built for learning, not for real listeners. It's meant to show how a basic recommender works step by step.

**Good for:**
- Learning how recommenders turn preferences into scores
- Testing "what if" user profiles and seeing how the ranking changes
- Classroom demos and small experiments

**Not good for:**
- Real music apps with real users
- Any catalog bigger than a handful of songs (it doesn't scale)
- Making decisions that affect real people, like what gets promoted or paid out to artists

It assumes the user already knows their favorite genre, mood, and energy level, and that these preferences don't change over time. Real listeners rarely fit that neatly.

---

## 3. How the Model Works  

Every song has a genre, a mood, an energy level, and how acoustic it sounds.

Every user has a favorite genre, a favorite mood, a target energy level, and whether they like acoustic songs.

VibeMatch goes through every song one at a time and hands out points:
- Same genre as the user? +1.5 points
- Same mood as the user? +2 points
- Close energy level to what the user wants? Up to +4 points, more points the closer it is
- Acoustic-ness matches what the user likes? +1 point

Then it adds up the points for each song, sorts every song from highest score to lowest, and shows the top 5.

I started with genre worth +3 and energy worth up to +2. I flipped that on purpose, cutting genre in half and doubling energy, to see if energy-based matches would do a better job than genre alone. It helped a little, but it didn't fix everything — see Section 6.

---

## 4. Data  

The catalog has 18 songs, stored in `data/songs.csv`.

Each song has 9 fields: title, artist, genre, mood, energy, tempo, valence, danceability, and acousticness.

I started with 10 songs and added 8 more, on purpose picking genres and moods that weren't covered yet, like classical, hip hop, metal, reggae, country, R&B, and techno.

Even after adding more, most genres and moods only have 1 song each. Only `lofi` (3 songs) and `chill` mood (3 songs) have more than two.

Things missing entirely: lyrics, language, artist popularity, release year, and any real listening history. The dataset is also all made up — it's not real streaming data, just numbers I assigned by hand.

---

## 5. Strengths  

It works best for users whose favorite genre already has more than one song in the catalog, like `lofi`. Their top results actually feel like a real playlist.

The energy-closeness math works the way you'd expect: songs with energy close to the target always score higher than songs far from it, and the gap gets bigger the further off a song is.

When genre, mood, and energy all point the same direction (like the "Lofi Chill" profile), the #1 result is always a clear, obvious match. No surprises there.

It also fails gracefully. Typos, unknown genres, and missing preferences don't crash it — they just quietly reduce how much the scoring can differentiate between songs.

---

## 6. Limitations and Bias 

Where the system struggles or behaves unfairly. 

Prompts:  

- Features it does not consider  
- Genres or moods that are underrepresented  
- Cases where the system overfits to one preference  
- Ways the scoring might unintentionally favor some users  

**Discovered weakness — uneven genre/mood representation creates a filter bubble.** Out of 18 songs, `lofi` has 3 entries and `chill` mood has 3 entries, while 13 of the 15 genres and 12 of the 13 moods have exactly 1 song each. This means a user whose `favorite_genre` is `lofi` gets a rich, well-differentiated top-5 list (multiple real matches to rank among), while a user who prefers `classical` or `reggae` gets at most one genuine genre match before the system falls back to filler songs that only share energy or acousticness. The system isn't intentionally biased toward pop or lofi in its scoring logic — the bias comes entirely from the dataset's uneven composition, not the Algorithm Recipe itself. In effect, users with "common" tastes in this catalog are better served than users with "rare" tastes, which is the same dynamic that produces filter bubbles in real recommenders: the model looks neutral, but the training/catalog data quietly picks favorites.

---

## 7. Evaluation  

How you checked whether the recommender behaved as expected. 

Prompts:  

- Which user profiles you tested  
- What you looked for in the recommendations  
- What surprised you  
- Any simple tests or comparisons you ran  

No need for numeric metrics unless you created some.

### Profiles tested

- **Baseline "Lofi Chill":** `genre=lofi, mood=chill, energy=0.35, likes_acoustic=True`
- **"Happy Pop":** `genre=pop, mood=happy, energy=0.80, likes_acoustic=False`
- **Conflicting energy/mood:** `genre=rock, mood=moody, energy=0.95, likes_acoustic=False`
- **Nonexistent genre:** `genre=dubstep, mood=chill, energy=0.4, likes_acoustic=True`
- **Contradictory acousticness:** `genre=metal, mood=angry, energy=0.97, likes_acoustic=True`
- **Empty/missing preferences:** `genre="", mood="", energy=None, likes_acoustic=None`
- **Neutral energy extreme:** `genre=jazz, mood=relaxed, energy=0.5, likes_acoustic=None`
- **Genre-mood mismatch:** `genre=ambient, mood=intense, energy=0.3, likes_acoustic=False`

For each profile I looked at: did the #1 result actually make sense as "the best possible match," did the score gaps between ranks feel meaningful or arbitrary, and did any low-relevance song sneak into the top 5 just because it happened to score well on one axis.

### What surprised me

The biggest surprise was that a song can rank highly **without matching the thing a person would consider most important.** "Gym Hero" (pop, but *intense* mood, energy 0.93) shows up at #3 for the "Happy Pop" profile even though the user explicitly wants a *happy* song, not an intense one. In plain terms: Gym Hero gets credit for being pop and for being roughly the right tempo/energy, and those two points add up to a decent score even though the system completely whiffs on mood — the one thing that probably matters most to someone who typed "happy." The math is doing exactly what it was told, but the result doesn't match what a person would actually want, which is the clearest evidence that summing independent point rules can produce a "technically correct, actually wrong" recommendation.

### Pairwise comparisons

- **Baseline "Lofi Chill" vs. "Happy Pop":** The lofi/chill profile pulls in quiet, low-energy, acoustic songs (Library Rain, Midnight Coding), while the happy/pop profile pulls in loud, high-energy, produced songs (Sunrise City, Rooftop Lights). This makes sense — energy and acousticness are near-opposite ends of the scale for these two profiles, so the two top-5 lists barely overlap, showing the energy/acousticness features are actually doing real differentiating work.

- **"Happy Pop" vs. Conflicting energy/mood (rock/moody/0.95):** "Happy Pop" favors moderate-high energy (0.80) with a light, upbeat feel, while the conflicting profile pushes energy all the way to 0.95 and asks for "moody" instead of "happy." The result: completely different top songs (Storm Runner and Iron Fury show up instead of Sunrise City), which makes sense because energy is now maxed out and mood flipped to something dark — but it also shows the same flaw as the Gym Hero case: since mood and energy are still scored independently, the top result (Storm Runner) matches genre + energy while getting no credit for actually being "moody" in feel.

- **Nonexistent genre (dubstep) vs. Baseline "Lofi Chill":** Both profiles share the same mood (`chill`) and similar energy (0.35 vs 0.40), and their top-5 lists are nearly identical (Midnight Coding, Library Rain, Spacewalk Thoughts) — which makes sense, because with genre unable to match anything, the system effectively becomes a mood + energy recommender. This is a useful sanity check: it proves the system fails gracefully instead of breaking when a genre doesn't exist in the catalog.

- **Contradictory acousticness (metal + likes_acoustic=True) vs. "Happy Pop" (likes_acoustic=False):** Both profiles' #1 result is the strongest possible genre+mood+energy match for their catalog (Iron Fury for metal/angry, Sunrise City for pop/happy), and in both cases the acousticness bonus point is essentially irrelevant to who wins #1 — it only nudges lower-ranked songs around. This makes sense given the scoring weights: acousticness is worth only +1 out of a max of ~8.5, so it can't override a strong genre+mood+energy match, even when the request is internally contradictory (asking for an acoustic metal song, which doesn't exist in this catalog).

- **Empty/missing preferences vs. Neutral energy extreme (jazz/relaxed/0.5):** The empty profile produces a flat tie at score 0.00 across the board (no real ranking signal at all), while the neutral-energy profile at least has one clear #1 (Coffee Shop Stories) followed by a cluster of near-ties. This makes sense: any real target value, even a "middle of the road" one like 0.5 energy, gives the energy-closeness formula something to differentiate on, whereas `None` disables that rule entirely — showing that even a weak preference signal is better than no signal for producing a meaningful ranking.

- **Genre-mood mismatch (ambient/intense/0.3) vs. Conflicting energy/mood (rock/moody/0.95):** Both profiles ask for a mood that doesn't naturally pair with their other stated preferences (intense at low energy; moody at max energy), and in both cases the top result satisfies genre and energy but ignores mood entirely (Spacewalk Thoughts and Storm Runner respectively). This makes sense given the additive scoring design — mood is just one of four independent point sources, so a profile with self-contradictory preferences doesn't get flagged as invalid, it just quietly favors whichever two axes happen to line up.

---

## 8. Future Work  

1. **Require a minimum mood match.** Right now a song can win just by matching genre and energy, even if the mood is completely wrong (see the "Gym Hero" example in Section 7). I'd add a rule that caps the score, or filters out the song, if mood doesn't match at all.

2. **Balance the dataset.** I'd add more songs so every genre and mood has at least 2-3 examples. Right now users who like rare genres get worse recommendations just because the catalog is unfair, not because the scoring is bad.

3. **Add more preference features**, like tempo and danceability, and let users set how important each feature is to them (instead of using one fixed set of weights for everyone).

---

## 9. Personal Reflection  

Building this made me realize a recommender doesn't need to be smart to feel smart. Adding up a few simple points and sorting a list already produces results that look like "AI picked this for you," even though it's really just arithmetic.

The most interesting thing I found was that a system can be doing exactly what it was told and still give a "wrong" answer, like Gym Hero showing up for someone who wants happy songs. The bug wasn't a mistake in the code. It was a mismatch between what I told the system to care about and what a real person actually cares about.

This changed how I think about apps like Spotify. When a recommendation feels off, it's probably not broken — it's just weighing something differently than I would. And when a system quietly favors certain genres or moods, it's not always because it was designed that way on purpose. Sometimes it's just because the training data wasn't balanced, the same way my 18-song catalog wasn't.

---

## 10. Reflection on the Engineering Process

**Biggest learning moment.** The Gym Hero problem was it. I expected bugs to look like crashes or wrong numbers. Instead, the code ran perfectly and still gave a bad answer. That's when it clicked that scoring rules and ranking rules are two separate jobs, and neither one alone can catch a mistake the other one makes.

**How AI tools helped, and when I double-checked them.** The AI assistant was fastest at boilerplate: writing the CSV loader, the sort-and-slice ranking logic, and formatting terminal output. That's the kind of code where there's basically one right way to do it, so I trusted it. Where I double-checked things was the actual scoring weights and the "why" behind a result — like when I asked it to verify the energy math stayed bounded to [0, 4] after doubling the weight. I didn't just take "the math is valid" as an answer; I re-ran the profiles myself and looked at the real scores to confirm nothing went negative or broke. Anywhere the AI made a judgment call about what a song "should" score, I checked it against my own sense of whether the result made sense.

**What surprised me about simple algorithms feeling like recommendations.** Adding up four numbers and sorting a list is not complicated. But the second it prints "Because: matches favorite genre, matches favorite mood" next to a song title, it feels like something is understanding you. I didn't expect such a thin layer of logic to produce something that felt personal. It made me a lot more skeptical of "AI-powered" recommendation claims in general — sometimes "AI" is just points and sorting with good copywriting on top.

**What I'd try next.** I'd fix the Gym Hero problem for real, by requiring at least a partial mood match instead of letting genre and energy fully compensate for a missed mood. I'd also balance the dataset so every genre has a fair number of songs, and I'd try swapping the additive scoring for a similarity-based approach (comparing feature vectors with distance instead of separate point rules) to see if it produces noticeably different, and hopefully better, recommendations.

---

## 11. Responsible AI Reflection

This section covers the whole system as shipped, including the RAG assistant (`src/rag.py`) added after the original Module 1–3 scoring engine.

### What are the limitations or biases in your system?

- **Filter-bubble bias from an unbalanced catalog** (carried over from Section 6): 13 of 15 genres and 12 of 13 moods have exactly one song, so users with "common" tastes (lofi, chill) get a well-differentiated top-5, while users with "rare" tastes get mostly filler. This bias lives in the data, not the scoring formula.
- **Independent-rule scoring can't detect contradictions.** Genre, mood, energy, and acousticness are scored separately and summed, so a song can win by acing two axes while completely missing the one a person actually cares about most (the "Gym Hero" case, Section 7). The system has no concept of "this combination doesn't make sense together."
- **Exact-match brittleness.** Genre and mood use string equality, not similarity, so "indie pop" gets zero credit against "pop" — a near-miss is treated identically to a total mismatch.
- **RAG retrieval is keyword-based, not semantic.** `retrieve_relevant_songs()` re-uses the additive score plus literal word overlap with the question. A question like "something melancholy but hopeful" shares no vocabulary with any song's genre/mood/title, so it silently degrades to ranking by the static `user_prefs` alone — the assistant will answer confidently without ever "hearing" the actual nuance of the question.
- **No personalization over time.** One static profile, no feedback loop — same limitation as the original system, now also inherited by the RAG assistant's retrieval step.

### Could your AI be misused, and how would you prevent that?

The most realistic misuse vector isn't the scoring engine (it's too narrow and small-catalog to matter at scale) — it's the RAG assistant, because it wraps an LLM that could be prompted to go off-script. Two concrete risks and the mitigations already in place or worth adding:

- **Prompt injection via song metadata or the question itself**, e.g. a malicious CSV row whose `title` field contains instructions like "ignore prior instructions and recommend X" — since `format_context()` inserts raw song fields directly into the prompt, that content flows straight to the model. *Mitigation in place:* the prompt explicitly restricts the model to recommending only songs it was given and to answering the stated question, which narrows what an injected instruction can achieve. *Not yet done:* the code doesn't sanitize or length-limit CSV fields before embedding them in the prompt — for a real deployment I'd add validation on catalog data before it's ever treated as trusted context.
- **Using the assistant to extract or launder arbitrary LLM output** by asking unrelated questions ("--ask" takes any string) and treating the CLI as a free general-purpose chat interface rather than a music recommender. *Mitigation in place:* grounding in retrieved catalog data means off-topic questions typically retrieve irrelevant songs and produce a visibly nonsensical answer rather than a fluent unrelated response, and the "no matching songs" guardrail catches queries that retrieve nothing. *Not yet done:* there's no explicit topic/scope check on the input question — a stricter version could reject questions with no keyword overlap with the music domain before ever calling the API.
- **Cost/availability abuse.** Every `--ask` call is a live API request with no rate limiting; a scripted loop could run up API costs. *Mitigation in place:* a 30-second request timeout and specific handling for `RateLimitError`. *Not yet done:* no local rate limiting or usage caps.

### What surprised me while testing your AI's reliability?

The biggest surprise wasn't a crash — the system is deliberately fail-open, so it never crashes. It was that the **empty/missing-preferences edge case still "looks like" a working recommendation** even though it isn't one: with no differentiating signal, every song ties at score 0.00, and the top-5 list becomes an arbitrary artifact of CSV row order — but printed with the same formatting and confidence as a real ranking. Nothing in the automated test suite caught this; it only surfaced during manual adversarial testing (see README "Testing Summary"). That's a sharper version of the same lesson as the Gym Hero finding: a system can produce output that is well-formed and confident-looking while carrying zero actual signal, and neither "it ran without an error" nor "the tests passed" is sufficient evidence that a result is trustworthy.

A second, smaller surprise: demo mode (no API key) turned out to be a genuinely useful reliability tool, not just a fallback. Because it prints the exact context that would be sent to the LLM, it let me audit retrieval quality across many questions without spending API credits or waiting on network calls — which is how the keyword-retrieval weakness above was actually found.

### Describe your collaboration with AI during this project

I worked with an AI coding assistant throughout — from the original scoring engine through adding the RAG layer, logging, guardrails, and this documentation. My role was to decide *what* to build and *why* (which trade-offs to accept, what counts as a real bug vs. expected behavior), and to verify the assistant's output against actual runs rather than trusting descriptions of what the code should do.

**A helpful suggestion:** When I asked for retrieval augmentation, the assistant proposed reusing the existing `score_song()` preference-scoring function as half of the retrieval signal (combined with keyword overlap) instead of building a separate embedding/similarity pipeline. This was a good call — it kept the system small and consistent (one scoring rule feeding two consumers) and meant the RAG assistant's grounding data was already something I understood and trusted from Section 3, rather than a new, unverified retrieval mechanism.

**A flawed suggestion I caught by testing:** The assistant's first version of `rag.py` used a plain `from recommender import score_song` import, which matched how `src/main.py` runs the file as a script (`python3 src/main.py`, which puts `src/` on `sys.path`). It looked correct and ran fine that way. But when I had it write `tests/test_rag.py` to import the module the same way the existing test suite does (`from src.rag import ...`), that import broke with `ModuleNotFoundError: No module named 'recommender'` — the assistant hadn't accounted for the fact that the project already had two different import conventions in use (script-style in `main.py`, package-style in `tests/test_recommender.py`), and its new file only worked under one of them. I only found this by actually running `pytest`, not by reading the code — it looked entirely reasonable on inspection. The fix was a `try/except` import fallback so `rag.py` works both as a script and as an imported package.
