#!/usr/bin/env python3
"""Run one simulated participant through lagomorph-leveret on the local Ibex server.
  python3 bot.py LIST_INDEX OUTDIR [--err 0.03] [--wordms 40]
Reads the Maze words off the screen, picks the word that continues one of the experiment's
sentences, deliberately errs on a fraction of words (to exercise redo mode), answers probes
correctly ~90% of the time, and records timing, screen states, console errors and the results POST."""
import asyncio, csv, json, os, random, re, sys, time
from playwright.async_api import async_playwright

LIST, OUT = int(sys.argv[1]), sys.argv[2]
ERR = float(sys.argv[sys.argv.index("--err") + 1]) if "--err" in sys.argv else 0.03
WORDMS = int(sys.argv[sys.argv.index("--wordms") + 1]) if "--wordms" in sys.argv else 40
CH = os.environ.get("SITE", "/tmp/leveret-site") + "/chunk_includes"
rng = random.Random(1000 + LIST)
os.makedirs(OUT, exist_ok=True)

sents = {}
for f in ["practice.csv", "critical.csv", "fillers.csv"]:
    for r in csv.DictReader(open(os.path.join(CH, f), newline="")):
        sents[tuple(r["sentence"].split())] = r["answer"]
prefixes = {}
for s in sents:
    for k in range(len(s)):
        prefixes.setdefault(s[:k], set()).add(s[k])

log = {"list": LIST, "events": [], "word_latency_ms": [], "errors_injected": 0, "errors_shown": 0,
       "probes": 0, "probe_wrong": 0, "maze_trials": 0, "ambiguous": 0, "console": [], "pageerrors": [],
       "sentences_seen": []}

async def text(page, sel):
    el = await page.query_selector(sel)
    if not el: return None
    try:
        if not await el.is_visible(): return None
    except Exception: return None
    return (await el.inner_text()).strip()

async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = await b.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda m: log["console"].append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: log["pageerrors"].append(str(e)))
        t0 = time.time()
        await page.goto(f"http://127.0.0.1:8765/experiment.html?withsquare={LIST}")
        prefix = ()
        stuck_since, last_state = time.time(), None
        shot = 0
        while True:
            if time.time() - stuck_since > 30:
                await page.screenshot(path=f"{OUT}/stuck.png"); log["events"].append(f"STUCK in state {last_state}")
                break
            # end screen
            body = await page.inner_text("body")
            if "Thank you for your participation" in body:
                log["events"].append("END"); break
            # Maze screen
            lw, rw = await text(page, ".Maze-lword"), await text(page, ".Maze-rword")
            if lw is not None and rw is not None and lw != "" and rw != "":
                state = ("maze", prefix, lw, rw)
                if state == last_state:
                    await asyncio.sleep(0.01); continue
                last_state, stuck_since = state, time.time()
                if prefix == (): log["maze_trials"] += 1
                cand = prefixes.get(prefix, set())
                okL, okR = lw in cand, rw in cand
                if okL == okR:
                    log["ambiguous"] += 1; correct_key, wrong_key, word = "e", "i", lw
                else:
                    correct_key, wrong_key = ("e", "i") if okL else ("i", "e")
                    word = lw if okL else rw
                await asyncio.sleep(WORDMS / 1000)
                if prefix and rng.random() < ERR:
                    log["errors_injected"] += 1
                    await page.keyboard.press(wrong_key.upper() if False else wrong_key)
                    for _ in range(300):
                        e = await text(page, ".Maze-error")
                        if e and "try again" in e.lower(): log["errors_shown"] += 1; break
                        await asyncio.sleep(0.01)
                t1 = time.time()
                await page.keyboard.press(correct_key)
                prefix = prefix + (word,)
                if prefix in sents:
                    log["sentences_seen"].append(" ".join(prefix)); sentence_done = prefix; prefix = ()
                    continue
                # latency: until the word pair changes
                for _ in range(500):
                    nl, nr = await text(page, ".Maze-lword"), await text(page, ".Maze-rword")
                    if (nl, nr) != (lw, rw): break
                    await asyncio.sleep(0.002)
                log["word_latency_ms"].append(round((time.time() - t1) * 1000, 1))
                continue
            # probe
            if "e = Yes" in body and log["sentences_seen"] and not await page.locator("button:visible").count():
                state = ("probe", len(log["sentences_seen"]))
                if state != last_state:
                    last_state, stuck_since = state, time.time()
                    ans = sents[tuple(log["sentences_seen"][-1].split())]
                    right = ans == "Yes"
                    if rng.random() < 0.1: right = not right; log["probe_wrong"] += 1
                    log["probes"] += 1
                    await asyncio.sleep(0.15)
                    await page.keyboard.press("e" if right else "i")
                await asyncio.sleep(0.02); continue
            # ready / break screens (space)
            if "Press the space bar" in body or "Time for a short break" in body:
                state = ("space", len(log["sentences_seen"]), "break" if "short break" in body else "ready")
                if state != last_state:
                    last_state, stuck_since = state, time.time()
                    if state[2] == "break": log["events"].append(f"break after {len(log['sentences_seen'])} sentences")
                    await asyncio.sleep(0.05); await page.keyboard.press("Space")
                await asyncio.sleep(0.02); continue
            # forms and buttons
            btn = None
            for label in ["Continue", "Begin"]:
                bl = page.locator(f"button:has-text('{label}')")
                if await bl.count() and await bl.first.is_visible(): btn = bl.first; break
            if btn:
                if shot < 12:
                    await page.screenshot(path=f"{OUT}/screen_{shot:02d}.png"); shot += 1
                for cb in await page.query_selector_all("input[type=checkbox]"):
                    if await cb.is_visible() and not await cb.is_checked(): await cb.check()
                names = set()
                for r in await page.query_selector_all("input[type=radio]"):
                    n = await r.get_attribute("name")
                    if n not in names and await r.is_visible(): names.add(n); await r.check()
                for t in await page.query_selector_all("input[type=text]"):
                    if await t.is_visible(): await t.fill("34")
                for t in await page.query_selector_all("textarea"):
                    if await t.is_visible(): await t.fill("bot run: no comments")
                state = ("button", await page.inner_text("body"))
                if state == last_state and time.time() - stuck_since > 3:
                    log["events"].append("button did not advance; form incomplete?"); await page.screenshot(path=f"{OUT}/form_stuck.png")
                if state != last_state: last_state, stuck_since = state, time.time()
                await btn.click(); await asyncio.sleep(0.15); continue
            await asyncio.sleep(0.02)
        log["elapsed_s"] = round(time.time() - t0, 1)
        await asyncio.sleep(2)
        await page.screenshot(path=f"{OUT}/final.png")
        await b.close()

asyncio.run(run())
json.dump(log, open(f"{OUT}/botlog.json", "w"), indent=1)
lat = sorted(log["word_latency_ms"])
q = lambda f: lat[int(f * (len(lat) - 1))] if lat else None
print(f"list {LIST}: {log['maze_trials']} maze trials, {len(log['sentences_seen'])} sentences, {log['probes']} probes, "
      f"errors injected {log['errors_injected']} shown {log['errors_shown']}, ambiguous {log['ambiguous']}, "
      f"latency ms median {q(.5)} p95 {q(.95)} max {lat[-1] if lat else None}, pageerrors {len(log['pageerrors'])}, "
      f"console {len(log['console'])}, events {log['events'][-3:]}, {log['elapsed_s']} s")
