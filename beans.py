import json
import time
import urllib.request
from pathlib import Path

history = Path("history.json")
messages = json.loads(history.read_text()) if history.exists() else []
mode = "fast"

print("\n🫘 BEANS AI v0.32")
print("Local AI Research Assistant")
print("/fast /think /research /new /bye\n")

while True:
    q = input(f"You [{mode}]: ").strip()

    if not q:
        continue

    if q == "/bye":
        break

    if q == "/new":
        messages = []
        history.write_text("[]")
        print("Conversation cleared.")
        continue

    if q in ["/fast", "/think", "/research"]:
        mode = q[1:]
        print("Mode:", mode)
        continue

    user = {"role":"user","content":q}

    data = {
        "model":"qwen3:4b",
        "messages":[
            {"role":"system","content":
            "You are BEANS. Give clear, accurate, concise answers. Follow the user's exact instructions."}
        ] + messages[-20:] + [user],
        "stream":False,
        "think":mode != "fast"
    }

    try:
        start = time.monotonic()
        print("\nProcessing...")

        req = urllib.request.Request(
            "http://localhost:11434/api/chat",
            data=json.dumps(data).encode(),
            headers={"Content-Type":"application/json"}
        )

        with urllib.request.urlopen(req,timeout=300) as r:
            result = json.load(r)

        msg = result["message"]
        answer = msg["content"]
        reasoning = msg.get("thinking","")

        if "</think>" in answer:
            before, answer = answer.split("</think>",1)
            reasoning = reasoning or before.replace("<think>","")

        answer = answer.strip()
        elapsed = time.monotonic()-start

        if mode == "research":
            print("\nREASONING OUTPUT:")
            print(reasoning or "No separate reasoning returned.")

        if not answer:
            print("No final answer received.")
            continue

        print("\nBEANS:",answer)
        print(f"\nTime: {elapsed:.2f} seconds\n")

        messages.extend([user,{"role":"assistant","content":answer}])
        history.write_text(json.dumps(messages))

    except Exception as e:
        print("Error:",e)
