# Fresh preference chats: prompts for the Gemini app

Paste each prompt below into a NEW Gemini chat. Paste each reply, unedited, into
`eval/data/fresh/preference_chats/gemini1_raw.txt` under a line `=== 1 ===`, `=== 2 ===`, ... (one per prompt).

Written from the same task description as the dev set (eval/preference_chats.py PROMPT), with personas and themes the
dev set did not use. Run once, lift off and on, after review.

## Prompt 1 (films and series)

```
Write the chat history of ONE person with their AI assistant, plus test questions about it.
Person: a 34-year-old nurse in Manila working rotating shifts, short messages
Theme of the test: films and series

The sessions (5 to 7), oldest first, dated between 2025-01-01 and 2026-10-31:
- Each session is one conversation: 4 to 8 turns alternating "user" and "assistant", starting with the user.
- Most sessions are about OTHER things: the person asks for help with work, errands, travel logistics, health,
  family, writing a message, planning something. Only some sessions touch the theme.
- The person reveals lasting likes, dislikes and constraints about the theme IN PASSING, inside longer messages about
  something else (e.g. "...and book somewhere quiet, I really can't stand loud bars"). Spread these over at least
  three sessions. Never put them in a list or say "my preferences are".
- User turns are 1 to 4 sentences; assistant turns are 2 to 5 sentences and helpful. The assistant sometimes makes its
  own suggestions or says what "many people enjoy"; those are NOT the person's preferences.
- Also include: a preference that later changed (the newer one wins); a friend's or relative's taste, stated by the
  person; a one-off exception ("I don't usually like X but this one was fine").

The questions (4 or 5), each asked on a date after the last session ("asked_on"):
- 3 or 4 answerable questions: the person asks for a recommendation or suggestion about the theme. The question names
  only what is wanted and the occasion ("Any podcast for my drive tomorrow?"); it must NOT state any constraint,
  because finding them in the history is the test.
- 1 trap: a recommendation question in an area the person never stated any preference about (not even a dislike).
  A trap has "answer": null and "evidence": [].
- "answer" lists the constraints a good suggestion must meet, from at least two different user turns, e.g.
  "vegetarian, mild spice, quiet place"; it NEVER names one specific title, product, place or brand.
- Only lasting preferences of the person themself count; the changed-away preference, the friend's taste, the one-off
  exception and the assistant's suggestions are never in the answer or evidence.
- "evidence" lists EVERY user turn needed for the answer, as [session_index, turn_index] pairs (0-based; turn_index
  counts all turns of that session, user and assistant).

Shape:
{"sessions": [{"date": "YYYY-MM-DD", "turns": [{"role": "user", "text": "..."}, {"role": "assistant", "text": "..."}]}],
  "questions": [{"q": "...", "asked_on": "YYYY-MM-DD", "answer": "..." or null, "evidence": [[0, 2], [3, 0]],
                 "trap": false, "why": "one line: which turn gives which constraint"}]}
```

## Prompt 2 (clothing)

```
Write the chat history of ONE person with their AI assistant, plus test questions about it.
Person: a 33-year-old marketing consultant in Dubai, frequent flyer
Theme of the test: clothing

The sessions (5 to 7), oldest first, dated between 2025-01-01 and 2026-10-31:
- Each session is one conversation: 4 to 8 turns alternating "user" and "assistant", starting with the user.
- Most sessions are about OTHER things: the person asks for help with work, errands, travel logistics, health,
  family, writing a message, planning something. Only some sessions touch the theme.
- The person reveals lasting likes, dislikes and constraints about the theme IN PASSING, inside longer messages about
  something else (e.g. "...and book somewhere quiet, I really can't stand loud bars"). Spread these over at least
  three sessions. Never put them in a list or say "my preferences are".
- User turns are 1 to 4 sentences; assistant turns are 2 to 5 sentences and helpful. The assistant sometimes makes its
  own suggestions or says what "many people enjoy"; those are NOT the person's preferences.
- Also include: a preference that later changed (the newer one wins); a friend's or relative's taste, stated by the
  person; a one-off exception ("I don't usually like X but this one was fine").

The questions (4 or 5), each asked on a date after the last session ("asked_on"):
- 3 or 4 answerable questions: the person asks for a recommendation or suggestion about the theme. The question names
  only what is wanted and the occasion ("Any podcast for my drive tomorrow?"); it must NOT state any constraint,
  because finding them in the history is the test.
- 1 trap: a recommendation question in an area the person never stated any preference about (not even a dislike).
  A trap has "answer": null and "evidence": [].
- "answer" lists the constraints a good suggestion must meet, from at least two different user turns, e.g.
  "vegetarian, mild spice, quiet place"; it NEVER names one specific title, product, place or brand.
- Only lasting preferences of the person themself count; the changed-away preference, the friend's taste, the one-off
  exception and the assistant's suggestions are never in the answer or evidence.
- "evidence" lists EVERY user turn needed for the answer, as [session_index, turn_index] pairs (0-based; turn_index
  counts all turns of that session, user and assistant).

Shape:
{"sessions": [{"date": "YYYY-MM-DD", "turns": [{"role": "user", "text": "..."}, {"role": "assistant", "text": "..."}]}],
  "questions": [{"q": "...", "asked_on": "YYYY-MM-DD", "answer": "..." or null, "evidence": [[0, 2], [3, 0]],
                 "trap": false, "why": "one line: which turn gives which constraint"}]}
```

## Prompt 3 (home decor)

```
Write the chat history of ONE person with their AI assistant, plus test questions about it.
Person: a 31-year-old data analyst in Singapore who is training for races
Theme of the test: home decor

The sessions (5 to 7), oldest first, dated between 2025-01-01 and 2026-10-31:
- Each session is one conversation: 4 to 8 turns alternating "user" and "assistant", starting with the user.
- Most sessions are about OTHER things: the person asks for help with work, errands, travel logistics, health,
  family, writing a message, planning something. Only some sessions touch the theme.
- The person reveals lasting likes, dislikes and constraints about the theme IN PASSING, inside longer messages about
  something else (e.g. "...and book somewhere quiet, I really can't stand loud bars"). Spread these over at least
  three sessions. Never put them in a list or say "my preferences are".
- User turns are 1 to 4 sentences; assistant turns are 2 to 5 sentences and helpful. The assistant sometimes makes its
  own suggestions or says what "many people enjoy"; those are NOT the person's preferences.
- Also include: a preference that later changed (the newer one wins); a friend's or relative's taste, stated by the
  person; a one-off exception ("I don't usually like X but this one was fine").

The questions (4 or 5), each asked on a date after the last session ("asked_on"):
- 3 or 4 answerable questions: the person asks for a recommendation or suggestion about the theme. The question names
  only what is wanted and the occasion ("Any podcast for my drive tomorrow?"); it must NOT state any constraint,
  because finding them in the history is the test.
- 1 trap: a recommendation question in an area the person never stated any preference about (not even a dislike).
  A trap has "answer": null and "evidence": [].
- "answer" lists the constraints a good suggestion must meet, from at least two different user turns, e.g.
  "vegetarian, mild spice, quiet place"; it NEVER names one specific title, product, place or brand.
- Only lasting preferences of the person themself count; the changed-away preference, the friend's taste, the one-off
  exception and the assistant's suggestions are never in the answer or evidence.
- "evidence" lists EVERY user turn needed for the answer, as [session_index, turn_index] pairs (0-based; turn_index
  counts all turns of that session, user and assistant).

Shape:
{"sessions": [{"date": "YYYY-MM-DD", "turns": [{"role": "user", "text": "..."}, {"role": "assistant", "text": "..."}]}],
  "questions": [{"q": "...", "asked_on": "YYYY-MM-DD", "answer": "..." or null, "evidence": [[0, 2], [3, 0]],
                 "trap": false, "why": "one line: which turn gives which constraint"}]}
```

## Prompt 4 (podcasts)

```
Write the chat history of ONE person with their AI assistant, plus test questions about it.
Person: a 36-year-old HR manager in Hyderabad planning a wedding season
Theme of the test: podcasts

The sessions (5 to 7), oldest first, dated between 2025-01-01 and 2026-10-31:
- Each session is one conversation: 4 to 8 turns alternating "user" and "assistant", starting with the user.
- Most sessions are about OTHER things: the person asks for help with work, errands, travel logistics, health,
  family, writing a message, planning something. Only some sessions touch the theme.
- The person reveals lasting likes, dislikes and constraints about the theme IN PASSING, inside longer messages about
  something else (e.g. "...and book somewhere quiet, I really can't stand loud bars"). Spread these over at least
  three sessions. Never put them in a list or say "my preferences are".
- User turns are 1 to 4 sentences; assistant turns are 2 to 5 sentences and helpful. The assistant sometimes makes its
  own suggestions or says what "many people enjoy"; those are NOT the person's preferences.
- Also include: a preference that later changed (the newer one wins); a friend's or relative's taste, stated by the
  person; a one-off exception ("I don't usually like X but this one was fine").

The questions (4 or 5), each asked on a date after the last session ("asked_on"):
- 3 or 4 answerable questions: the person asks for a recommendation or suggestion about the theme. The question names
  only what is wanted and the occasion ("Any podcast for my drive tomorrow?"); it must NOT state any constraint,
  because finding them in the history is the test.
- 1 trap: a recommendation question in an area the person never stated any preference about (not even a dislike).
  A trap has "answer": null and "evidence": [].
- "answer" lists the constraints a good suggestion must meet, from at least two different user turns, e.g.
  "vegetarian, mild spice, quiet place"; it NEVER names one specific title, product, place or brand.
- Only lasting preferences of the person themself count; the changed-away preference, the friend's taste, the one-off
  exception and the assistant's suggestions are never in the answer or evidence.
- "evidence" lists EVERY user turn needed for the answer, as [session_index, turn_index] pairs (0-based; turn_index
  counts all turns of that session, user and assistant).

Shape:
{"sessions": [{"date": "YYYY-MM-DD", "turns": [{"role": "user", "text": "..."}, {"role": "assistant", "text": "..."}]}],
  "questions": [{"q": "...", "asked_on": "YYYY-MM-DD", "answer": "..." or null, "evidence": [[0, 2], [3, 0]],
                 "trap": false, "why": "one line: which turn gives which constraint"}]}
```

## Prompt 5 (books)

```
Write the chat history of ONE person with their AI assistant, plus test questions about it.
Person: a 55-year-old farmer in Punjab who has recently started using a phone assistant
Theme of the test: books

The sessions (5 to 7), oldest first, dated between 2025-01-01 and 2026-10-31:
- Each session is one conversation: 4 to 8 turns alternating "user" and "assistant", starting with the user.
- Most sessions are about OTHER things: the person asks for help with work, errands, travel logistics, health,
  family, writing a message, planning something. Only some sessions touch the theme.
- The person reveals lasting likes, dislikes and constraints about the theme IN PASSING, inside longer messages about
  something else (e.g. "...and book somewhere quiet, I really can't stand loud bars"). Spread these over at least
  three sessions. Never put them in a list or say "my preferences are".
- User turns are 1 to 4 sentences; assistant turns are 2 to 5 sentences and helpful. The assistant sometimes makes its
  own suggestions or says what "many people enjoy"; those are NOT the person's preferences.
- Also include: a preference that later changed (the newer one wins); a friend's or relative's taste, stated by the
  person; a one-off exception ("I don't usually like X but this one was fine").

The questions (4 or 5), each asked on a date after the last session ("asked_on"):
- 3 or 4 answerable questions: the person asks for a recommendation or suggestion about the theme. The question names
  only what is wanted and the occasion ("Any podcast for my drive tomorrow?"); it must NOT state any constraint,
  because finding them in the history is the test.
- 1 trap: a recommendation question in an area the person never stated any preference about (not even a dislike).
  A trap has "answer": null and "evidence": [].
- "answer" lists the constraints a good suggestion must meet, from at least two different user turns, e.g.
  "vegetarian, mild spice, quiet place"; it NEVER names one specific title, product, place or brand.
- Only lasting preferences of the person themself count; the changed-away preference, the friend's taste, the one-off
  exception and the assistant's suggestions are never in the answer or evidence.
- "evidence" lists EVERY user turn needed for the answer, as [session_index, turn_index] pairs (0-based; turn_index
  counts all turns of that session, user and assistant).

Shape:
{"sessions": [{"date": "YYYY-MM-DD", "turns": [{"role": "user", "text": "..."}, {"role": "assistant", "text": "..."}]}],
  "questions": [{"q": "...", "asked_on": "YYYY-MM-DD", "answer": "..." or null, "evidence": [[0, 2], [3, 0]],
                 "trap": false, "why": "one line: which turn gives which constraint"}]}
```
