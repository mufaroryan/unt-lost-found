# Usability test kit (about 15 minutes per tester)

Test 3–5 people, ideally UNT students who haven't seen the app.
You need: the app running on your laptop, a timer (your phone), and one
copy of the record sheet below per tester.

## Before each tester

1. Stop the app (Ctrl + C) and **delete `lostfound.db`**, then start it again
   (`streamlit run app.py`). Task 4 closes a sample report, so each tester
   needs fresh data.
2. Open the app on the **Login** screen. Make the browser window narrow,
   like a phone.

## What to say (read it out)

> "Thanks for helping. We're testing the app, not you, so there are no wrong
> answers. I'll give you five tasks. Please think out loud: say what you're
> looking for and what you expect to happen. I can't help you during the
> tasks, but you can stop any time. This takes about 10 minutes."

Then read each task aloud, start the timer, and **don't help**. If they're
stuck for 2 minutes, mark the task "Failed" and move on.

## The five tasks

1. **Create an account** with any made-up `@my.unt.edu` email and log in.
2. "You lost your **black Sony headphones** at **Willis Library** today.
   **Report it**, and add a photo (any picture on the laptop)."
3. "Someone said they found a **black wallet**. **Use Browse to find it**."
4. "**Check if anyone found your headphones**, and **confirm** the one you think
   is yours."
5. "**Find your headphones report** now that it's resolved, then **log out**."

After each task ask: **"How easy was that, from 1 (very hard) to 5 (very easy)?"**

## After all tasks (2 minutes)

- "What was the most confusing part?"
- "What did you like?"
- "Is there anything you expected to be able to do but couldn't?"
- "Would you use this on campus? Why or why not?"

---

## Record sheet: copy once per tester

Tester #: ___ Major / year: ___________ Device: laptop / phone

| Task | Completed? (Yes / With trouble / Failed) | Time (sec) | Ease 1–5 | Mistakes / where they got stuck | What they said |
|---|---|---|---|---|---|
| 1 Create account & log in | | | | | |
| 2 Report lost headphones + photo | | | | | |
| 3 Find the black wallet | | | | | |
| 4 Find & confirm a match | | | | | |
| 5 Find resolved report, log out | | | | | |

Most confusing part: ________________________________

Liked: ________________________________

Missing / wished for: ________________________________

Best quote: "________________________________"

---

## Turning results into the slides

1. **Tasks completed without help** = number of "Yes" ÷ (testers × 5).
   Example: 21 of 25.
2. **Average ease** = add every 1–5 rating and divide by how many there are.
3. **Issues**: list every place someone got stuck or confused. Group repeats,
   and count how many testers hit each one.
4. **Severity**:
   - **High**: stopped someone finishing a task
   - **Medium**: slowed them down or confused them
   - **Low**: cosmetic or a small annoyance
5. Put the top 3 issues on the **Findings** slide. For each one, decide:
   - small and fixable tonight (button text, a hint, a label) → fix it, and list it
     under **Fixed**
   - bigger → list it under **Recommended**
6. Pick the single most telling quote for the Findings slide.

Things to watch for while they test (don't point them out): Do they find the
Report tab? Do they notice the Lost/Found switch? Do they understand the match
percentage? Do they find the "Resolved" tab in My Reports?
