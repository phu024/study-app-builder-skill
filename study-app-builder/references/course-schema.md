# course.json format

One JSON file describes a whole course. `scripts/build_app.py` validates it, embeds the figures and fonts, and writes one self-contained HTML file. `examples/mini-course/course.json` is a complete working example; copy it as a starting point.

Fields marked *(optional)* can be left out. "tr" always means a translation into the learner's language (Thai, Japanese, anything); the app shows it only when the learner presses the translate button.

## course

```json
"course": {
  "title": "ITIL Foundation v5",              // sidebar and browser tab
  "subtitle": "Study app",                    // (optional) under the title
  "exam_name": "ITIL Foundation (Version 5)", // "Prepare for …" on the home page
  "storage_key": "itil5-study",               // lowercase-dashes; keeps each course's saved progress separate. Never change it after people start using the app, or their progress disappears
  "exam": {
    "questions": 40, "minutes": 60, "pass_pct": 65,
    "extra_time_note": "If English is not your native language you can request 25% extra time."  // (optional)
  },
  "blueprint_note": "40% recall and 60% understanding",   // (optional) shown with the chapter weights
  "exam_language": "English",                              // the language the real exam is in
  "translation": {"name": "Thai", "badge": "TH", "show": "แปลไทย", "hide": "ซ่อนคำแปล", "show_chapter": "แปลไทยทั้งบท"},
  "figure_source": "ITIL Foundation Quick Reference Guide", // (optional) appended to every figure caption
  "footer": "Definitions © the exam body, for personal study.", // (optional) home page footer, plain text
  "first_step": "The vocabulary every other chapter builds on", // (optional) hint for chapter 1
  "cards_intro": "Learn the official definitions.",          // (optional) flashcards page
  "cards_hint": "40% of the exam is recall."                 // (optional) flashcards panel on home
}
```

## sets, decks, exam_groups

Every question belongs to one **set** (where it came from). Learners can switch sets on and off in Settings.

```json
"sets": [
  {"id": "A", "label": "Quiz #1", "desc": "Practice quiz from the course website"},
  {"id": "S1", "label": "Sample Paper 1", "desc": "Official sample exam", "official": true, "ordered": true}
],
"exam_groups": [ {"id": "SP", "label": "Both sample papers", "sets": ["S1", "S2"]} ],   // (optional) extra choices in the mock-exam list
"decks": [ {"id": "quiz", "label": "Course quizzes", "desc": "…", "sets": ["A", "B"]} ]  // (optional) choices on the Memorize page; default = everything
```

- `official`: shows an "Official" pill on the question.
- `ordered`: the mock exam can run this set in its printed order (uses each question's `no`).
- A question that appears in two sets: keep one copy and list the other set in its `also`.

## chapters

Numbered 1, 2, 3… in order. `weight` is the exam weighting in percent; weights are used as proportions for balanced mock exams, the readiness estimate and the "what to study next" advice.

```json
{"id": 1, "title": "Key terms and definitions", "short": "Key terms", "weight": 30,
 "intro": "One or two sentences on what the chapter is about.",
 "figures": ["1.5"],                                   // (optional) keys from "figures", shown at the end of the reading page
 "topics": [
   {"code": "1.1", "title": "Products and services",
    "points": ["Term: definition. Second sentence.", "…"],          // one bullet each; "Term: …" gets the term in bold
    "points_tr": ["คำแปล (term): …", "…"]}                          // (optional) same count and order as points, shown line by line
 ],
 "recap":    [{"head": "Products and services", "points": ["…", "…"]}],   // (optional) "Quick recap" box
 "recap_tr": [{"head": "ผลิตภัณฑ์และบริการ", "points": ["…", "…"]}]       // (optional) same shape as recap
}
```

## sections

Official definitions grouped by syllabus section. Questions link to them ("Read the lesson"), the exam result page recommends them, and Notes lists and searches them. Key = section code starting with the chapter number.

```json
"sections": {
  "1.1.1": {"title": "Digital product", "definitions": [["Digital product", "a combination of …"]],
            "notes": ["Extra explanation sentence."], "figure": "1.5",   // figure optional
            "tr": ["ผลิตภัณฑ์ดิจิทัล (digital product): …"]}           // (optional) bullets
}
```

## figures

```json
"figures": {
  "1.5": {"file": "figures/relationship-model.png", "caption": "Service relationship model",
          "explain": "What the figure shows and what to remember, in 2–3 sentences.",
          "explain_tr": "คำอธิบายภาษาไทย"}
}
```

`file` is relative to course.json (PNG, JPG, WebP; converted to WebP and shrunk to 1400 px wide when Pillow is installed).

## questions

```json
{"id": "A1", "set": "A", "no": 1, "also": ["B"],           // no = position in the printed set (optional, defaults to order in the file)
 "chapter": 4, "section": "4.4.11", "refs": ["4.4.11", "3.2.5"],   // section = main syllabus code; refs = sections to read (must exist in "sections")
 "question": "Which is a key success metric for 'transition'?",
 "options": ["…", "…", "…", "…"],                           // 2–4 options
 "answer": "D",                                            // letter or 0-based index
 "explanation": "Why the right answer is right.",
 "why": {"A": "Why A is wrong", "B": "…", "C": "…"},       // (optional) letters of the wrong options
 "tip": "One exam tip.",                                    // (optional)
 "hook": "Transition = going live → count deployment errors.", // (optional) one-line memory hook for Memorize; never mention option letters, options are shuffled there
 "source": "Quiz #20260316 Q1",                             // (optional) default "<set label> Q<no>"
 "tr": {"question": "…", "options": ["…","…","…","…"], "explanation": "…", "why": {"A": "…"}, "tip": "…", "hook": "…"}
}
```

## cards, glossary_tr, confusables

```json
"cards": [ {"term": "Outcome", "definition": "A result for a stakeholder…", "tr": "ผลลัพธ์…", "chapter": 1, "section": "1.1.3"} ],
"glossary_tr": {"outcome": "ผลลัพธ์", "warranty": "การรับประกันคุณภาพบริการ"},   // tap-to-translate popover on these words, everywhere
"confusables": [ ["Output vs outcome", "Output = deliverable", "Outcome = result for a stakeholder"] ]
```

## What the build checks

The build stops with a clear message when: chapter ids are not 1…n; a question's set, chapter, answer or option count is wrong; ids repeat or contain spaces; `tr.options` has a different length from `options`; a figure key or file is missing; `storage_key` is not lowercase-dashes. `refs` that point to unknown sections are silently dropped. It then prints a per-chapter table of question, translation and hook counts. Use it to spot chapters with no questions.
