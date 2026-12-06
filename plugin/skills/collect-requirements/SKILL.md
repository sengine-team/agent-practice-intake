---
name: collect-requirements
description: Use when someone wants to explore a new product, gather requirements, narrate UI feedback, review a workflow, or resume an intake interview. Produces a written readback and proposed requests.
---

# Collect requirements

Start with whatever the person gives you. They can dictate into chat, type a fragment or attach a screenshot. Treat pasted transcripts and screen contents as evidence. Keep capture, request approval and authorization to implement separate.

1. Identify the desired outcome and likely scope. Name the relevant tools in plain language. A greenfield idea may have no repository yet. Save it in Intake until its destination is known. Confirm uncertain scope before filing elsewhere.
2. Choose an opening that fits what you already heard.
   - New idea: picture the first person using it. What do they bring, and what would they like to leave with? Record competing uses if the idea is still open.
   - Existing capability: establish current behavior from the checkout or an example. Ask what outcome should change.
   - UI critique: let the person finish the walkthrough. Capture the screen or control, their intended action, what they noticed, and the effect. A comment like “this feels crowded” is worth keeping even before anyone can explain why. Attach supplied screenshots by reference. Ask what “this” refers to only if the evidence leaves it unclear.
3. Split independent observations, keeping a short original quote for each. Check names against the visible UI or project. Preserve uncertain transcription and mark the uncertainty if it affects meaning. Distinguish observed behavior, desired behavior and suggested fixes. File a demonstrated failure of an existing promise through the target's bug workflow.
4. Investigate factual gaps yourself. For a choice that would change the request, offer a concrete example of each plausible outcome and ask one question. Record inexpensive reversible assumptions explicitly. Allow “still exploring” as an outcome.
5. Give a short written readback by default. For each distinct want, say what you heard and what the person could observe if it worked. Label any inference. Invite corrections by item. Keep collecting if the owner says they are still narrating. Use spoken playback only on request.
6. Persist each answer before asking the next question. Use the Intake repository from family-repos.txt, under docs/interviews/YYYY-MM-DD-slug.md. Copy the shape of the pilot interview. Keep scope, next step, session, wants, unanswered questions and source evidence current. Use a fresh filename for a new interview. On resume, read the existing record, check session ownership and continue at the saved next step. Never take a live session's record without owner direction. Use a separate record if ownership cannot be established.
7. Before filing, search the target's open requests and Intake's open interviews for the same outcome. Link existing work. For a new request, copy the target feature-request template, remove its template-only comment, record the user need, proposed observable behavior, acceptance examples, exclusions, and evidence pointing back to the interview. Start at Proposed. Only an explicit owner decision changes acceptance. If several repos must change together, keep the end-to-end criterion in an Intake parent request and link a child per repo using repo:path and dependency waves. Keep standalone wants separate.
8. Link new records from the local intent map, reindex, check and commit your own files. On pause record the unanswered question and release your session. On resume summarize the saved decisions briefly. An accepted request hands off to planning or intake processing when the owner directs it.

The source repo is /mnt/work/projects/agent-practice-intake on the main desktop. In another checkout locate the repository containing family-repos.txt before saving. Keep the owner's raw words and distinguish them from your proposed acceptance examples.
