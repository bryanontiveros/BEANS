import json, random, time, urllib.request as web
from pathlib import Path
from statistics import median

folder = Path.home() / "BEANS_results" / "v033"
folder.mkdir(parents=True, exist_ok=True)
cases = []
def add(group, prompt, key):
    cases.append((group, prompt, str(key)))

for i, word in enumerate(["Orbit", "Garden", "BriDge", "Lantern"]):
    n = 7 + 2*i
    a = 17 + 6*i
    add("Math", f"{a} times {n} minus 19?", a*n-19)
    add("Math", f"Two prices total {110+4*i} cents and differ by 100 cents. Smaller price in cents?", 5+2*i)
    add("Math", f"How many multiples of 3 or 5, but not both, from 1 through {a}?", a//3+a//5-2*(a//15))
    add("Math", f"Mean of 4 numbers is {n}. Three are 2, 9, 8. Fourth?", 4*n-19)
    add("Math", f"Remainder when {a} squared is divided by 7?", a*a%7)

    add("Logic", f"You pass the runner in place {n}. No other changes. Your new place?", n)
    add("Logic", f"Today is Monday. Weekday {a} days later?", "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()[a%7])
    add("Logic", f'Bits A and B differ. B and C {"differ" if i<2 else "match"}. C is {i%2}. A?', i%2 if i<2 else 1-i%2)
    add("Logic", f"All {word} members wear hats. Kim wears a hat. Must Kim be a {word} member? YES or NO.", "NO")
    add("Logic", f"Facing north, turn right 90 degrees {n+i} times. Final compass direction in English?", ["north","east","south","west"][(n+i)%4])

    for code, key in [
        (f"'{word}'[::-1]", word[::-1]),
        (f"'{word}'[1::2]", word[1::2]),
        (f"sum(range({a},1,-3))", sum(range(a,1,-3))),
        (f"sum(k*k for k in range({n}) if k%2)", sum(k*k for k in range(1,n,2))),
        (f"0 or {a} and {n}", n)]:
        add("Python", f"Exact Python 3 output of print({code})", key)

    add("Everyday", f"Print {i+3} separate {n}-page reports double-sided. Each starts on a fresh sheet. Total sheets?", (i+3)*((n+1)//2))
    add("Everyday", f"Work 08:15 to 16:45 with {a} unpaid minutes. Paid minutes?", 510-a)
    add("Everyday", f"A bus leaves at 07:05 then every {n} minutes. First at or after 08:00 in HH:MM?", f"08:{(-55)%n:02d}")
    add("Everyday", f"{n} people split a bill of {n*12} dollars plus one fee of {n*2} dollars. Dollars each?", 14)
    add("Everyday", f"{i+2} clubs each need {a} hats. Packs of 6 cannot be shared. Total packs needed?", (i+2)*((a+5)//6))

    add("Instructions", f"Remove vowels AEIOUaeiou from {word}. Preserve case.", ''.join(c for c in word if c.lower() not in 'aeiou'))
    add("Instructions", f"Keep only digits in A0{n}b{a}Z. Keep leading zeros.", f"0{n}{a}")
    add("Instructions", f"Give only the text inside brackets in abc[{word}]xyz", word)
    add("Instructions", f"Uppercase only the last letter of {word.lower()}", word[:-1].lower()+word[-1].upper())
    add("Instructions", f"Give reversed initials of Green {word} Sky in uppercase without spaces.", "S"+word[0]+"G")

assert len(cases)==len(set(q for g,q,k in cases))==100
random.Random(33).shuffle(cases)
log = folder / "results.jsonl"
rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
done = {(r["q"],r["mode"]) for r in rows}
print("BEANS v0.33 | 200 calls | Ctrl+C to pause", flush=True)
for j,(group,q,key) in enumerate(cases):
    for think in [bool(j%2),not bool(j%2)]:
        mode = "think" if think else "fast"
        if (q,mode) in done:
            continue
        data = dict(model="qwen3:4b", stream=False, think=think,
            messages=[dict(role="user", content=q+"\nReturn only the answer. No explanation, quotes, punctuation around it or units.")],
            options=dict(seed=33,temperature=0,num_predict=2048))
        req = web.Request("http://127.0.0.1:11434/api/chat",json.dumps(data).encode(),{"Content-Type":"application/json"})
        print(f"{len(rows)+1}/200 {group} {mode}",flush=True)
        start = time.monotonic()
        try:
            with web.urlopen(req,timeout=300) as response:
                out = json.load(response)
        except OSError as e:
            raise SystemExit(f"Paused. Check Ollama and rerun to resume. {e}")
        msg = out["message"]
        raw = msg.get("content","")
        answer = raw.split("</think>")[-1].strip()
        trace = bool(msg.get("thinking","").strip()) or "</think>" in raw
        invalid = out.get("done_reason")=="length" or not answer or "<think>" in answer
        ok = answer==key if group!="Logic" else answer.lower()==key.lower()
        r = dict(group=group,q=q,key=key,mode=mode,answer=answer,trace=trace,
                 invalid=invalid,correct=ok and not invalid,seconds=time.monotonic()-start)
        with log.open("a") as f:
            f.write(json.dumps(r)+"\n")
        rows.append(r)

lines = ["BEANS v0.33 | Qwen3 4B | exact answers | fast -> think"]
for group in ["Overall","Math","Logic","Python","Everyday","Instructions"]:
    pairs = {}
    for r in rows:
        if group=="Overall" or group==r["group"]:
            pairs.setdefault(r["q"],{})[r["mode"]]=r["correct"]
    a,b = [[p[m] for p in pairs.values()] for m in ("fast","think")]
    gain = sum(y and not x for x,y in zip(a,b))
    loss = sum(x and not y for x,y in zip(a,b))
    lines.append(f"{group} /{len(a)}: {sum(a)} -> {sum(b)} | fixed {gain}, lost {loss}")
for m in ["fast","think"]:
    rs = [r for r in rows if r["mode"]==m]
    lines.append(f"{m}: median {median(r['seconds'] for r in rs):.2f}s | empty/cut off {sum(r['invalid'] for r in rs)} | reasoning detected {sum(r['trace'] for r in rs)}/100")
summary = "\n".join(lines)
(folder/"summary.txt").write_text(summary+"\n")
print(summary)
