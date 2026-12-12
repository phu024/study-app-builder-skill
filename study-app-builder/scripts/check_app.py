#!/usr/bin/env python3
"""Smoke-test a built study app in headless Chromium (desktop and phone width).

Usage: python3 check_app.py out/index.html [--shots DIR]
Needs: pip install playwright && python3 -m playwright install chromium

Walks every page, answers practice / memorize / mock-exam questions, flips flashcards,
opens the time statistics, checks the translation toggle, and fails on any JavaScript
error or horizontal overflow on a phone. Screenshots go to --shots for a visual check.
"""
import asyncio, os, sys, argparse
from playwright.async_api import async_playwright

VIEWS = ['home', 'learn', 'drill', 'cards', 'exam', 'review', 'notes', 'settings', 'stats']


async def run(path, shots):
    url = 'file://' + os.path.abspath(path)
    problems = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, tag in [(1280, 900, 'desktop'), (390, 844, 'phone')]:
            pg = await b.new_page(viewport={'width': w, 'height': h})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto(url)
            for v in VIEWS:
                await pg.evaluate(f"go('{v}')")
                if shots:
                    await pg.screenshot(path=f'{shots}/{tag}-{v}.png', full_page=True)
                if tag == 'phone':
                    sw = await pg.evaluate('document.documentElement.scrollWidth')
                    if sw > w + 1:
                        problems.append(f'{tag}: page "{v}" is {sw}px wide (wider than the {w}px screen)')
            # every chapter's reading page renders, translation toggle works
            nch = await pg.evaluate('CH.length')
            for c in range(1, nch + 1):
                await pg.evaluate(f"go('learn',{{ch:{c},tab:'read'}})")
            before = await pg.evaluate("[...document.querySelectorAll('[data-cth]')].filter(e=>e.offsetParent).length")
            btn = pg.locator('button.thb').first
            if await btn.count():
                await btn.click()
                after = await pg.evaluate("[...document.querySelectorAll('[data-cth]')].filter(e=>e.offsetParent).length")
                if before != 0:
                    problems.append(f'{tag}: translation is visible before the toggle is pressed')
                if after == 0 and await pg.evaluate(f"!!(TOPTH && Object.keys(TOPTH).length)"):
                    problems.append(f'{tag}: chapter translation toggle showed nothing')
            # practice chapter 1 (or the first chapter with questions)
            first = await pg.evaluate('QBY.findIndex(l=>l.length)+1')
            await pg.evaluate(f"startPractice({first})")
            for _ in range(3):
                await pg.evaluate("clk.t-=20000;prPick(QI[pr.ids[pr.i]].a);if(pr.i<pr.ids.length-1)prMove(1)")
            # memorize: one full group
            await pg.evaluate("go('drill');startDrill(0)")
            for _ in range(80):
                st = await pg.evaluate("view==='drillrun'?(lv(dr.cur)===0&&!dr.test?'see':(dr.ans===null?'ask':'done')):'end'")
                if st == 'end':
                    break
                await pg.evaluate({'see': 'drSeen()', 'ask': 'clk.t-=15000;drPick(QI[dr.cur].a)', 'done': 'drillNext()'}[st])
            else:
                problems.append(f'{tag}: memorize group did not finish')
            # flashcards
            await pg.evaluate("go('cards')")
            if await pg.evaluate('CARDS.length'):
                await pg.evaluate("startCards();fcFlip();fcMark(true)")
            # mock exam, untimed, then result page
            await pg.evaluate("go('exam');exOpt.timed=false;exOpt.n=Math.min(10,Q.length);startExam()")
            await pg.evaluate("run.ids.forEach((id,k)=>{run.cur=k;run.vt-=12000;exPick(0)});finishExam()")
            if shots:
                await pg.screenshot(path=f'{shots}/{tag}-examresult.png', full_page=True)
            await pg.evaluate("go('stats')")
            n_log = await pg.evaluate('store.tlog.length')
            if n_log < 5:
                problems.append(f'{tag}: only {n_log} timed answers were recorded')
            if shots:
                await pg.screenshot(path=f'{shots}/{tag}-stats-filled.png', full_page=True)
            problems += [f'{tag}: JavaScript error: {e}' for e in errs]
            await pg.close()
        await b.close()
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('html')
    ap.add_argument('--shots', default='')
    a = ap.parse_args()
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
    probs = asyncio.run(run(a.html, a.shots))
    if probs:
        print('PROBLEMS:')
        for x in probs:
            print(' -', x)
        sys.exit(1)
    print('OK: all pages render, practice / memorize / flashcards / exam / stats work on desktop and phone, no JavaScript errors.')


if __name__ == '__main__':
    main()
