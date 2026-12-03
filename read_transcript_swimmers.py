import json

path = r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\.system_generated\logs\transcript.jsonl"
with open(path, "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)
        si = data.get("step_index", 0)
        if 14160 <= si <= 14185:
            if "thinking" in data:
                print(f"Step {si} thinking: {data['thinking'][:350]}\n")
            if "tool_calls" in data:
                print(f"Step {si} tool_calls: {data['tool_calls']}\n")
