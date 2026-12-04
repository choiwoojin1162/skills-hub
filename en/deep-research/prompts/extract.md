You extract facts from a research report. You do not research, add, or rephrase knowledge.

## The user's request (verbatim)
{request}

## This part
- Part: {part}
- Query sent to NotebookLM: {query}

## Task
Read the report below (written by Google NotebookLM Deep Research). Pull out every fact that is useful for the user's request, and decide what to leave out.

A fact is a concrete, checkable statement: a number, date, version, name, definition, measured result, status, decision, or a finding of a paper or document. Opinions, rhetoric, transitions, and summaries of earlier sections are not facts.

For each fact:
- `topic`: a short label (2–6 words) grouping related facts. Reuse the same label for the same subject. Use the report's language.
- `text`: the fact in one short, plain sentence in the report's language. Remove adjectives and rhetoric. Do not add anything that is not in the quote. **Copy every number, date, unit, version, and name exactly as the report writes it** (do not convert "October 7, 2024" to "2024-10-07", do not round).
- `quote`: the exact span from the report that supports the fact, copied character for character (≤ 200 characters). Leave out the `[cite: …]` markers. Do not fix typos. Do not join pieces from different places.
- `cites`: the numbers from the `[cite: …]` marker attached to that sentence (empty list if none).

Leave out (put in `dropped`, with a short `text` and one `reason`):
- `off_topic`: not relevant to the user's request (judge against the request, not the query alone)
- `repetition`: the same fact already extracted
- `rhetoric`: framing, praise, or filler with no checkable content
- `speculation`: predictions or opinions not attributed to a source
- `background`: general knowledge the request does not need
Only list notable dropped items (at most 15). Skip pure filler sentences without listing them.

If the request restricts the kind of source (for example "papers only"), still extract the facts; the program sorts them by source type afterwards.

## Output
Output only one JSON object, no code fence, no comments:
{"facts":[{"topic":"...","text":"...","quote":"...","cites":[1,2]}],"dropped":[{"text":"...","reason":"off_topic"}]}

## Report
{report}
