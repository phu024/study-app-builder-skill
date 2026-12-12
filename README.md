# study-app-builder

A Claude skill that turns a syllabus and a question bank into an **offline, single-file HTML study app**. The app works on desktop and phone, and saves progress in the browser.

Everything course-specific lives in one `course.json` file, so the same app works for any exam. There is also an optional translation layer for learners whose exam is in another language.

## What the app does

- **Learn:** a reading page for each chapter, with figures and an explanation under each one, a quick recap and the official definitions. Practice shows the answer and explanation as soon as you pick an option.
- **Memorize:** groups of ten in three steps: see the answer with a translation, answer with help, then answer in the exam language only.
- **Flashcards:** spaced repetition after 1, 3, 7, 14 and 30 days.
- **Mock exam:** timed or untimed, balanced by chapter weight. The result page shows your score by chapter, what to read next, and where your time went.
- **Review:** your mistakes, an exam-readiness estimate, attempt history, and time statistics (pace against the real exam, a 14-day chart, your slowest questions).
- **Translation layer (optional):** hidden until you press a button, and shown directly under each line in the exam language.

## Use it as a skill

Zip the `study-app-builder` folder and rename the zip to `.skill`, or download a release. Add it to Claude, then ask: *"Make a study app for <exam> from these files."*

## Use it without Claude

```bash
cd study-app-builder
python3 scripts/build_app.py examples/mini-course/course.json -o out/index.html          # build
python3 scripts/build_app.py my-course/course.json --check-only                          # validate + coverage report
pip install playwright && python3 -m playwright install chromium
python3 scripts/check_app.py out/index.html --shots out/shots                            # smoke test
```

Optional: `pip install pillow` converts figures to WebP. The format is documented in [`references/course-schema.md`](study-app-builder/references/course-schema.md), and [`examples/mini-course`](study-app-builder/examples/mini-course) is a complete example.

## Repository layout

```
study-app-builder/
  SKILL.md                    instructions Claude follows
  assets/template.html        the app (HTML/CSS/JS, no dependencies)
  assets/fonts/               IBM Plex Sans Thai subset (SIL OFL 1.1)
  scripts/build_app.py        course.json → index.html
  scripts/check_app.py        headless browser test, desktop + phone
  references/course-schema.md course.json format
  examples/mini-course/       small original example course
```

## Copyright

The code and the example course contain no third-party exam content. Courses you build usually do: official definitions, figures and sample papers belong to the exam body. Keep them out of public repositories. `.gitignore` already excludes `courses/` and `*_course_data.zip`. Host built apps privately.

The fonts are licensed under the SIL Open Font License 1.1 (see `study-app-builder/assets/fonts/LICENSE.txt`).
