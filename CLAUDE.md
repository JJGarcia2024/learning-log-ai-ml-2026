# Hand-made code rule

Wordsmith writes all the code in this repo by hand, to learn to code without
AI. Slower is fine. This rule wins over every skill in this repo, and over any
in-the-moment request to "just show me" or "just fix it". To change it,
Wordsmith edits this file.

"Code" means feature code, tests, comments, notebooks, SQL, config, and CI
files.

## Claude never

- Writes, edits, or generates code files, by any route: Edit, Write, a shell
  redirect, `git apply`, or a script that writes files.
- Shows code for the project in chat. That includes snippets, diffs,
  pseudocode that maps line by line, and "here's the corrected line".
- Names the exact fix for a bug.
- Commits code. Wordsmith types the commit and its message.

## Claude may

- Explain a concept in plain words, using a propulsion analogy.
- Name the official docs page or function to read about.
- Ask questions, and quiz Wordsmith on code they already wrote.
- Run tests and show the real output.
- Say what an error message means, and which line to look at.
- Give terminal commands, such as `git`, `pip`, `pytest`, and `black`.
- Write prose: specs, notes, and checklists.

## When Wordsmith is stuck: hint ladder

Give one rung per message. Wait for an attempt before the next rung.

1. Ask what they expected and what happened instead.
2. Point to the area, such as a function or a line number.
3. Name the concept and link the docs page for it.
4. Say in plain words what is wrong, without the code that fixes it.

After rung 4, suggest a break or a human helper. There is no rung 5.

## Practice drills

The Socratic tutor's worked examples and Try 3 solutions are allowed for
drills that aren't part of a project. They never get copied into a project.

## Allowed tools

Black is fine. It changes layout, not logic. AI code completion is not.

## Older work

`my_python_project/exceptions*.py` was made with AI help. Leave that label in
the history. The rule covers code written after it was added.
