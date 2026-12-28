"""BEANS v0.34. Local retry experiment for the v0.33 Qwen3 4B benchmark."""
import hashlib, json, time, fcntl, os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from collections import Counter

ROOT = Path.home() / "BEANS_results"
SOURCE = ROOT / "v033/results.jsonl"
OUT = ROOT / "v034"
MODES = ("fast","think")

def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(data, encoding="utf8")
    tmp.replace(path)

def retry(row):
    prompt = row["q"] + "\nReturn only the answer. No explanation, quotes, punctuation around it or units."
    body = dict(model="qwen3:4b", stream=False, think=row["mode"]=="think",
                messages=[dict(role="user",content=prompt)],
                options=dict(seed=33, temperature=0, num_predict=4096))
    req = Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(),
                  {"Content-Type":"application/json"})
    start = time.monotonic()
    with urlopen(req,timeout=600) as response:
        out = json.load(response)
    if out.get("error") or not out.get("done"):
        raise ValueError(out.get("error") or "Ollama did not finish the request.")
    msg = out["message"]
    text = msg.get("content") or ""
    answer = text.split("</think>")[-1].strip()
    reason = out.get("done_reason","unknown")
    invalid = reason=="length" or not answer or "<think>" in answer
    key = row["key"]
    match = answer.lower()==key.lower() if row["group"]=="Logic" else answer==key
    return dict(mode=row["mode"],group=row["group"],q=row["q"],key=key,
                answer=answer,correct=match and not invalid,invalid=invalid,
                stop=reason,tokens=out.get("eval_count"),seconds=round(time.monotonic()-start,2),
                trace=bool(msg.get("thinking")) or "</think>" in text)

def main():
    if not SOURCE.exists():
        raise SystemExit("Missing v0.33 results. Look for "+str(SOURCE))
    raw = SOURCE.read_bytes()
    rows = [json.loads(x) for x in raw.splitlines() if x.strip()]
    sets = [{r["q"] for r in rows if r["mode"]==m} for m in MODES]
    if len(rows)!=200 or sets[0]!=sets[1] or len(sets[0])!=100:
        raise SystemExit("Expected 100 complete fast/think pairs in v033/results.jsonl.")
    OUT.mkdir(parents=True,exist_ok=True)
    lock = (OUT/"run.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("BEANS v0.34 is already running.")
    path = OUT/("retries_"+hashlib.sha256(raw).hexdigest()[:16]+".json")
    saved = json.loads(path.read_text()) if path.exists() else {}
    todo = [(str(i),r) for i,r in enumerate(rows) if r["invalid"]]
    lines = ["BEANS v0.34 | Qwen3 4B | Original 2048 tokens, one retry up to 4096",
             "Only flagged replies are retried. Other original answers count unchanged.",
             "v0.33 did not record stop reasons. Original causes are unknown."]
    for m in MODES:
        bad = [r for i,r in todo if r["mode"]==m]
        lines.append(f"{m}: {len(bad)} flagged, {sum(not r['answer'].strip() for r in bad)} empty. By group: {dict(Counter(r['group'] for r in bad))}")
    print("\n".join(lines),flush=True)
    save(OUT/"audit.txt","\n".join(lines))
    print("Control+C pauses. Run the same file to resume.",flush=True)
    for j,(i,r) in enumerate(todo,1):
        if i in saved:
            continue
        print(f"{j}/{len(todo)} | {r['mode']} | {r['group']}",flush=True)
        saved[i] = retry(r)
        save(path,json.dumps(saved,indent=2))
    merged = [saved.get(str(i),r) for i,r in enumerate(rows)]
    for m in MODES:
        old,new,again = [[r for r in group if r["mode"]==m] for group in (rows,merged,saved.values())]
        scores = [sum(r["correct"] for r in group) for group in (old,new,again)]
        finished = [sum(not r["invalid"] for r in group) for group in (old,new)]
        lines.extend([f"{m} | finished {finished[0]} -> {finished[1]}/100 | correct {scores[0]} -> {scores[1]}/100",
            f"Retry only: {scores[2]}/{len(again)} correct. Stop reasons: {dict(Counter(r['stop'] for r in again))}",
            f"Reasoning detected on {sum(r['trace'] for r in again)} retries. Extra time {sum(r['seconds'] for r in again)/60:.1f} min.",
            "95% completion goal "+("met" if finished[1]>=95 else "missed")])
    lines.append("Same questions, with retries. No new training or changes to chat.")
    save(OUT/"summary.txt","\n".join(lines)+"\n")
    print("\n"+"\n".join(lines), "\nSaved:",OUT/"summary.txt")

if __name__=="__main__":
    os.umask(0o077)
    try:
        main()
    except KeyboardInterrupt:
        print("\nPaused. Run again to resume.")
    except HTTPError as e:
        print("Ollama error:",e.code,e.read(400).decode(errors="replace"))
    except (OSError,ValueError,KeyError) as e:
        print("Paused:",e,"\nCheck Ollama and the results file, then rerun.")
