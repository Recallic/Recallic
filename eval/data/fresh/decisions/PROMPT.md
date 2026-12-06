# Prompt for fresh decision batches (paste into the Gemini app as is; change only the TEAM line per batch)

Written on 2026-12-06 before any decision pick-up rule existed. It describes the task and the format only.
Save Gemini's answer unedited as `gemini_dec<N>.jsonl` in this folder and add its SHA-256 to README.md.

---

TEAM: a 14-person engineering team at a payments startup in Pune (backend, frontend, mobile, data, one designer, one PM).

Write 80 messages from this team's work chat (like Slack), spread over a few weeks, in the order they were sent.
Use many different people and topics: databases, libraries, cloud and hosting, tools, release dates, processes,
vendors, design choices, hiring, meetings. Write the way real people write at work: some formal, many casual, some
all lowercase, short and long, abbreviations, the odd typo, emoji now and then, Indian English where natural.

Exactly 35 of the messages record a decision the team has actually made (it is settled and the team commits to it).
The other 45 are not decisions, and many of them should look close to one: proposals, questions, options being
weighed, opinions, maybes, plans that are not settled yet, decisions that some other company or team made,
something that was decided against, a decision being reopened, jokes, status updates. A few decisions should
later be changed by a newer decision on the same thing.

For each message, output one JSON object on its own line (JSON Lines, no other text, no code fences), with keys:

- "id": "m01" to "m80"
- "author": the person's first name
- "text": the message exactly as sent
- "is_decision": true or false
- "subject": what the decision is about, in a few words as a teammate would name it (e.g. "orders database"),
  or null when is_decision is false
- "choice": what was chosen, copied word for word from the text, or null
- "alternatives": options mentioned in the text that were not chosen, each copied word for word ([] if none)
- "reasons": the reasons given in the text, each copied word for word ([] if none)
