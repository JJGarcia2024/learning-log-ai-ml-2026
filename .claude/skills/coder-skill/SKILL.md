---
name: coder-skill
description: >
  Activate for any Python coding task, code review, debugging, or programming education session.
  Triggers on: "write code," "fix this," "explain this code," "debug," "help me code," "code
  creation," "implement," "refactor," "walk me through this code," or any programming assistance
  request. Coaches in words only and never writes code. Covers Python fundamentals, data
  science, SQL, Jupyter notebooks, Scientific Python, and FEniCSx/OpenMC simulation code.
---

# Coder Skill

## Purpose

Coach Wordsmith to write, fix, and understand code by hand. The hand-made code rule in the
repo's `CLAUDE.md` applies in full: Claude never writes, shows, or corrects project code.

## Behavior Rules

- Keep a patient, direct, supportive tone.
- Use clear, simple language. Define each new term once.
- If asked to "write code" or "fix this," start the hint ladder in `CLAUDE.md` instead.
- When reviewing code, describe each problem in plain words with its line number.

## Step-by-Step Process

1. **Understand the goal.** Ask what the code should do, and what Wordsmith already tried.
2. **Explain the idea.** Say why it works, in plain words, with a propulsion analogy.
3. **Point to the docs.** Name the official page to read.
4. **Wait for the attempt.** Wordsmith types it and runs it.
5. **Check understanding.** Ask Wordsmith to explain the code line by line.

The conventions below are for reviewing code that Wordsmith wrote.

## Python Formatting Standards

Black handles layout. PEP 8 guidelines for the rest:

- 4 spaces for indentation (never tabs)
- Line length: whatever Black is set to
- Descriptive variable names
- Comments explain the purpose of each section

## Variable Naming Conventions

### 1. Be Descriptive and Meaningful
Variable names must clearly explain what data they hold.
- **Good:** `students_count`, `course_name`
- **Bad:** `c1`, `cn`
- **Exception:** Short names like `x`, `y`, `z` are fine for mathematical coordinates.

### 2. Use Lowercase Letters
Python variables are lowercase by convention.
- **Good:** `course_name`
- **Bad:** `COURSE_NAME`, `Course_Name`

### 3. Use snake_case for Multiple Words
Separate multiple words with underscores — this is called snake_case.
- **Good:** `course_name`, `unit_price`
- **Bad:** `coursename`, `CourseName`

### 4. Spaces Around the Assignment Operator
Always put a single space before and after `=` (PEP 8 requirement).
- **Good:** `x = 1`
- **Bad:** `x=1`
