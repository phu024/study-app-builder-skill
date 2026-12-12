---
name: study-app-builder
description: Build an offline, single-file HTML study app for any certification exam or course (lessons, practice questions with explanations, memorize mode, flashcards, mock exams, spaced repetition, time statistics) with an optional translation layer for learners whose exam is in another language. Use when someone wants to study for an exam, turn a syllabus, notes or question bank into a study tool, or make "the same kind of study app" for another subject.
---

# Study app builder

Builds one self-contained HTML file that works offline, on desktop and phone, with progress saved in the browser. It was designed with a Thai learner preparing for an English-language exam, which is where the translation rules below come from. Everything course-specific now lives in one `course.json` file. `assets/template.html` holds the app and `scripts/build_app.py` puts the two together.

## What the learner gets

- **Learn:** a reading page for each chapter (topics, figures with an explanation under each one, a quick recap, official definitions), plus practice and a full question list. Practice shows the answer and explanation as soon as an option is picked.
- **Memorize:** groups of ten, in three steps. (1) See the question with the answer, translation and a one-line memory hook. (2) Answer with options shuffled, translation available. (3) Answer in the exam language only. A wrong answer drops the question back to step 2. An exam-language-only test of the questions already learned is available.
- **Flashcards:** definition cards with spaced repetition (1, 3, 7, 14, 30 days).
- **Mock exam:** timed or untimed, balanced by chapter weight. Every question must be answered before submitting. The result page shows the score by chapter, which sections to read, and where the time went.
- **Review:** open mistakes (each leaves the list after two right answers in a row), an exam-readiness estimate and attempt history.
- **Time statistics:** every answer is timed, with idle time capped at 3 minutes. Shows pace against the real exam, a 14-day chart, figures by activity and by chapter, and the slowest questions.
- **Settings:** switch question sets on or off globally (each page can narrow further), back up or restore progress as a file, and delete all progress.
- **Translation layer:** hidden by default. One button per question, and one per chapter that shows the translation directly under each line in the exam language. Tapping an underlined term shows its translation.

## Workflow

1. **Collect the facts and sources.** You need the exam format (number of questions, minutes, pass mark, exam language), the syllabus with chapter weightings, and the question sources (quizzes, sample papers, a question bank). You also need the learner's language, if a translation layer is wanted. Read the person's files first. Ask only for what is missing, in one short question.
2. **Plan the sets.** Each source becomes a set. Questions duplicated across sources get one copy with `also`. Official sample papers get `official: true, ordered: true`.
3. **Write `course.json`.** The format is in `references/course-schema.md`, and `examples/mini-course/` is a working example. For a real course, generate the JSON with a Python script that assembles the parts (questions parsed from the source, chapters from the syllabus, translations in their own dict keyed by id). Don't hand-write one giant JSON file. Content rules:
   - Every question gets an explanation that says why the right answer is right. Add `why` entries for the wrong options where they teach something. Tie each question to a syllabus `section`, and set `refs` to sections that exist in `sections`.
   - Topic points use the pattern `Term: definition.` so the term renders in bold. Keep them short, one idea per bullet.
   - Figures: crop them from the source PDF (PyMuPDF `page.get_pixmap(clip=…)`). Every figure gets `explain`: what it shows and what to remember for the exam.
   - Memory hooks: one line, keyword → answer, for example "Authorizes budget → sponsor." Never refer to option letters, because Memorize shuffles the options.
4. **Check coverage.** Run `python3 scripts/build_app.py course.json --check-only`. It validates the file and prints question, translation and hook counts per chapter. If a weighted chapter has few or no questions, tell the person. Offer to write extra practice questions in their own set, labelled unofficial, for example `"label": "Extra practice (unofficial)"`.
5. **Build:** `python3 scripts/build_app.py course.json -o out/index.html`. Add `--no-fonts` to skip the embedded IBM Plex Sans Thai font, which saves about 60 KB. Only do that when no Thai text is needed.
6. **Test:** `python3 scripts/check_app.py out/index.html --shots out/shots`. Install Playwright first if needed: `pip install playwright && python3 -m playwright install chromium`. The script walks every page on desktop and phone, answers questions in each mode, and fails on JavaScript errors or a page wider than a phone screen. Look at a few screenshots before delivering.
7. **Deliver** the HTML file. In one or two lines, say how many questions per chapter and which chapters are thin.

## Translation rules

These came from the first learner's feedback. Keep them unless the person asks otherwise.

- The exam language is primary. The translation helps, but never replaces it.
- Keep exam terms in the exam language, in brackets, inside the translation: `ผลลัพธ์ (outcome)`. The learner must recognize the English term in the exam.
- Put the translation directly under the line it translates (topic `points_tr` matches `points` one to one). Never put it in a separate block after the whole text, and never in headings.
- Use one translate button per question and one per chapter. Don't scatter buttons, and don't use a single global switch.
- Translations must read naturally in the learner's language, not as word-for-word calques. For Thai prose, use the kien-thai skill if it is available.
- Write bullets, not paragraphs. The learner found walls of text hard to read.

## Changing the app itself

Edit `assets/template.html`. It reads everything from `DATA`: `CFG` (course settings), `SETS`, `DECKS`, `GROUPS`, `Q`, `S`, `F`, `T`, `CH`, `CHEAT`, `CHTH`, `SECTH`, `TOPTH`, `CHEN`, `CARDS`. Views are `V.<name>` functions that render into `#app`, and navigation is `go(view, arg)`. Progress is `store`, saved to `localStorage[CFG.storage_key]`. Run `check_app.py` after any template change.

## Privacy, copyright and hosting

- Progress lives in the learner's browser only. Clearing site data erases it, so point them to Settings → Download backup.
- Official definitions, figures and sample papers are usually copyrighted (for example, by the exam body). Put the source in `course.footer` and `figure_source`. Advise against public hosting. A file opened locally is fine. If they want a link for their own phone, recommend a private host such as Cloudflare Pages behind Cloudflare Access with an email allow-list. The app already sets `noindex`, but noindex does not stop someone who has the link.
