# Corrections, references and the one question

Open this when a correction, a "this" or a missing detail could be read more than one way.

## How far a correction reaches

A correction applies to the earlier item it identifies, even if it is not the nearest. If the target is implicit, prefer the nearest plausible item of the same kind only when the context supports it. Leave unrelated parts in force; if the target is ambiguous and the choice changes the result, ask.

| Said | Item replaced | Final request |
| --- | --- | --- |
| "Make it blue, actually red" | value (colour) | make it red |
| "Make the button blue and the banner green. Actually, make the button red." | button colour | button red; banner green |
| "Change the cup, actually just the bowl underneath" | target narrowed | change only the bowl; the cup is preserved |
| "Send it to Sam, no wait, to Priya" | recipient | send to Priya, not Sam |
| "After 5 min, no wait it's 15 min" | value | 15 minutes |
| "Post it to #general, scratch that, DM @maya" | whole step | DM @maya; do not post in a channel |
| "Run the tests and deploy, actually don't deploy" | one step | run the tests only |
| "Remove the background, actually keep the sky" | scope narrowed | remove the background except the sky |

Watch three patterns:

- **Narrowing.** "Just", "only" and "the ... underneath" after a marker shrink the target. The part outside the new target usually becomes something to preserve. Say so in the prompt, because the destination will otherwise touch it.
- **Cancel without replacement.** "Scratch that" with nothing after it removes the last step. If you cannot tell which step, ask.
- **Marker words that are not corrections.** "It's actually broken", "I mean it" and "rather large" use the same words with no change of mind. Read the sentence. A correction pairs a taken-back part with what replaces it.

Corrections can arrive late: "oh and the button, I meant the second one" can refer back three sentences. Apply it to the item it names, not to the sentence just before.

## Resolving "this", "that", "here"

Order of evidence:

1. The selection or highlighted item.
2. What is visibly in focus: the open file, the active frame, the element under the cursor, if the context says so.
3. The most recent thing the user named.

Write the resolved thing into the prompt by name, quoted where it is text. If the context is a screenshot you only have as a description, name it as described and add a `Read "this" as:` line so the user can catch a miss.

With no context and no earlier name, do not guess. Either ask, or keep the user's reference in a form the destination can resolve itself ("the selected text") when the destination will also see the screen.

## When to ask

Ask one question when, and only when, the two likely answers would produce different output or touch different things. Examples that qualify:

- Two files or two items fit "this".
- The scope of a delete, overwrite or send is unclear.
- The destination is unknown and the wording depends on it.
- A required value is missing (a date, an amount, a recipient).

Examples that do not qualify, so go ahead without asking:

- Tone, length or formatting the destination can pick.
- A detail that changes nothing in the output.
- Something the context already shows.

Make the question answerable in a word: "Which heading, 'Summer Sale' or 'New Arrivals'?" Ask before drafting, not after.
