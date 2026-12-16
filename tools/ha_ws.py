"""Outil HA websocket (lecture du jeton dans ~/.ha_token_claude, jamais affiché).
Usage : python ha_ws.py expose script.a script.b | list | ask "texte" [pipeline_id]"""
import json, os, sys, websocket

HOST = os.environ.get("HA_HOST", "192.168.1.31")
TOKEN = open(os.path.expanduser("~/.ha_token_claude")).read().strip()
JARVIS = "01ma08q11z8gyqj6d0ppcadk55"

def connect():
    ws = websocket.create_connection("ws://%s/api/websocket" % HOST, timeout=60)
    ws.recv()
    ws.send(json.dumps({"type": "auth", "access_token": TOKEN}))
    if json.loads(ws.recv())["type"] != "auth_ok":
        sys.exit("auth refusée")
    return ws

def call(ws, i, msg):
    msg["id"] = i
    ws.send(json.dumps(msg))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == i and r["type"] == "result":
            return r

if __name__ == "__main__":
    ws = connect()
    cmd = sys.argv[1]
    if cmd == "expose":
        r = call(ws, 1, {"type": "homeassistant/expose_entity", "assistants": ["conversation"],
                         "entity_ids": sys.argv[2:], "should_expose": True})
        print(json.dumps(r.get("success")), r.get("error", ""))
    elif cmd == "list":
        r = call(ws, 1, {"type": "homeassistant/expose_entity/list"})
        for k, v in sorted(r["result"]["exposed_entities"].items()):
            print(k, v.get("conversation"))
    elif cmd == "ask":
        pid = sys.argv[3] if len(sys.argv) > 3 else JARVIS
        ws.send(json.dumps({"id": 2, "type": "assist_pipeline/run", "start_stage": "intent",
                            "end_stage": "intent", "input": {"text": sys.argv[2]},
                            "pipeline": pid}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") != 2: continue
            if r["type"] == "result" and not r.get("success"):
                print("ERREUR", r.get("error")); break
            ev = r.get("event", {})
            if ev.get("type") == "intent-end":
                print(json.dumps(ev["data"], ensure_ascii=False, indent=1))
            if ev.get("type") in ("run-end", "error"):
                if ev.get("type") == "error": print("ERREUR", ev["data"])
                break
