"""Read-only loopback Mission Control HTTP server."""
from __future__ import annotations
import argparse
import json
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from .ledger import EventLedger
from .continuity import inspect_history
from .whetzy_stewardship import WhetzyStewardship
from .owner_auth import OwnerSessionAuthority, OwnerAuthenticationError
from .owner_channel import OwnerChannel

ROOT=Path(__file__).resolve().parents[2]
UI_ROOT=ROOT/"ui"
OFFICE_LAYOUT=ROOT/"config"/"office_layout.json"
ASSETS={"index.html":"text/html; charset=utf-8","app.js":"text/javascript; charset=utf-8","style.css":"text/css; charset=utf-8","quant-lab.html":"text/html; charset=utf-8","quant-lab.js":"text/javascript; charset=utf-8","quant-lab.css":"text/css; charset=utf-8"}

class Handler(BaseHTTPRequestHandler):
    server_version="WI-MissionControl/0.1"
    def log_message(self,fmt,*args):
        # Request targets can contain secrets by mistake; keep HTTP access logs silent.
        return

    def _send(self,status,body,content_type):
        payload=body if isinstance(body,bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; connect-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Referrer-Policy","no-referrer")
        self.end_headers()
        self.wfile.write(payload)

    def _host_allowed(self):
        host=self.headers.get("Host","").split(":")[0].lower()
        return host in {"127.0.0.1","localhost","[::1]"}

    def _owner_identity(self):
        authority = getattr(self.server, "owner_sessions", None)
        if authority is None:
            return None
        header = self.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return None
        try:
            return authority.verify(header[7:])
        except OwnerAuthenticationError:
            return None

    def _read_json_body(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Invalid Content-Length")
        if length < 1 or length > 65536:
            raise ValueError("Request body must be between 1 and 65536 bytes")
        raw = self.rfile.read(length)
        value = json.loads(raw.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("JSON body must be an object")
        return value

    def do_GET(self):
        if not self._host_allowed():
            self._send(403,"Forbidden","text/plain; charset=utf-8"); return
        path=urlsplit(self.path).path
        if path == "/api/owner/inbox" or path == "/api/executive/summary":
            identity = self._owner_identity()
            if identity is None:
                self._send(401, "Owner authentication required", "text/plain; charset=utf-8"); return
            if path == "/api/owner/inbox":
                self._json(self.server.owner_channel.list_for_owner(requester_id=identity.owner_id))
                return
            with sqlite3.connect(self.server.database) as db:
                counts = {}
                for table, key in (("missions", "missions"), ("task_queue", "tasks"),
                                   ("runtime_runs", "runtime_runs")):
                    try:
                        counts[key] = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    except sqlite3.OperationalError:
                        counts[key] = 0
                try:
                    counts["awaiting_owner_review"] = db.execute(
                        "SELECT COUNT(*) FROM missions WHERE status IN ('AWAITING_OWNER_REVIEW','AWAITING_REVIEW')"
                    ).fetchone()[0]
                except sqlite3.OperationalError:
                    counts["awaiting_owner_review"] = 0
            unread = sum(1 for item in self.server.owner_channel.list_for_owner(
                requester_id=identity.owner_id, limit=500) if item["status"] == "UNREAD")
            self._json({"owner_id": identity.owner_id, "authenticated": True,
                "counts": counts, "unread_owner_messages": unread,
                "history_chain_valid": inspect_history(self.server.ledger).chain_valid,
                "runtime_state": "NOT_STARTED_OR_NOT_ATTACHED",
                "external_delivery": "DISABLED"})
            return
        if path=="/api/health":
            report=inspect_history(self.server.ledger)
            self._json({"service":"wi-mission-control","status":"read_only","history_chain_valid":report.chain_valid,
                "event_count":report.event_count,"runtime":"not_started","external_connectors":"disabled"})
            return
        if path.startswith("/api/whetzy/"):
            stewardship = self.server.whetzy_stewardship
            if path == "/api/whetzy/summary":
                self._json(stewardship.summary()); return
            if path == "/api/whetzy/proposals":
                self._json(stewardship.list(limit=100)); return
            self._send(404, "Unknown Whetzy stewardship endpoint", "text/plain; charset=utf-8"); return

        if path=="/api/runtime/status":
            model_file=ROOT/"config"/"model_catalog.json"
            try:
                catalog=json.loads(model_file.read_text(encoding="utf-8"))
                models=catalog.get("models",[])
                enabled=[x for x in models if x.get("enabled") is True and x.get("available") is True]
            except (OSError,json.JSONDecodeError):
                enabled=[]
            with sqlite3.connect(self.server.database) as db:
                tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                runs=0; pending=0
                if "runtime_runs" in tables:
                    runs=db.execute("SELECT COUNT(*) FROM runtime_runs").fetchone()[0]
                    pending=db.execute("SELECT COUNT(*) FROM runtime_runs WHERE status='AWAITING_REVIEW'").fetchone()[0]
            self._json({"kernel":"AVAILABLE_IN_CODE","executor":"NOT_ATTACHED_TO_MISSION_CONTROL",
                "provider_candidates_enabled":len(enabled),"live_model_adapters":0,"active_agent_sessions":0,
                "recorded_runs":runs,"awaiting_review":pending,"execution_enabled":False if not enabled else "HOST_ADAPTER_REQUIRED",
                "note":"The runtime kernel is implemented, but this read-only Headquarters process does not host or activate model workers."})
            return
        if path=="/api/runtime/runs":
            with sqlite3.connect(self.server.database) as db:
                try:
                    rows=db.execute("SELECT run_id,task_id,agent_id,provider,model_id,status,artifact_hash,created_at FROM runtime_runs ORDER BY created_at DESC LIMIT 50").fetchall()
                except sqlite3.OperationalError: rows=[]
            self._json([{"run_id":r[0],"task_id":r[1],"agent_id":r[2],"provider":r[3],
                "model_id":r[4],"status":r[5],"artifact_hash":r[6],"created_at":r[7]} for r in rows])
            return
        if path=="/api/office-layout":
            try:
                layout=json.loads(OFFICE_LAYOUT.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                self._send(503,"Office layout configuration unavailable","text/plain; charset=utf-8"); return
            self._json(layout)
            return
        if path.startswith("/api/agents/") and path.endswith("/events"):
            agent_id=unquote(path[len("/api/agents/"):-len("/events")].strip("/"))
            if not agent_id or "/" in agent_id:
                self._send(400,"Invalid agent identifier","text/plain; charset=utf-8"); return
            events=[e for e in self.server.ledger.list_events(limit=10000,latest=True)
                    if e.actor_id==agent_id or e.aggregate_id==agent_id][:100]
            self._json([{"id":e.event_id,"time":e.timestamp_utc,"actor":e.actor_id,
                "domain":e.domain,"type":e.event_type,"aggregate":e.aggregate_id,
                "hash":e.event_hash} for e in events])
            return
        if path=="/api/presence":
            # Only explicit runtime location/presence events may place an agent in a live room.
            latest = {}
            try:
                layout = json.loads(OFFICE_LAYOUT.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                self._send(503, "Office layout configuration unavailable", "text/plain; charset=utf-8")
                return
            allowed_statuses = {"WORKING", "RESEARCHING", "REVIEWING", "IN_MEETING",
                                "WAITING", "BLOCKED", "IDLE", "RECREATION", "OFFLINE"}
            valid_rooms = {
                floor_id: {room["id"] for room in floor.get("rooms", [])}
                for floor_id, floor in layout.get("floors", {}).items()
            }
            for event in self.server.ledger.list_events(limit=10000, latest=True):
                if event.event_type not in {"agent.location.changed", "agent.presence.changed"}:
                    continue
                if event.aggregate_id in latest:
                    continue  # Events arrive newest-first; preserve the first valid event per agent.
                if event.actor_id != event.aggregate_id or event.actor_version.strip().lower() in {"", "unknown", "unassigned"}:
                    continue
                if event.payload.get("schema_version") != "1.0.0" or not event.payload.get("session_ref"):
                    continue
                location_id = event.payload.get("location_id")
                floor_id = event.payload.get("floor_id")
                status = event.payload.get("status", "UNKNOWN")
                mission_id = event.payload.get("mission_id")
                if (isinstance(location_id, str) and isinstance(floor_id, str)
                        and isinstance(status, str) and (mission_id is None or isinstance(mission_id, str))
                        and floor_id in valid_rooms and location_id in valid_rooms[floor_id]
                        and status in allowed_statuses):
                    latest[event.aggregate_id] = {
                        "agent_id": event.aggregate_id, "location_id": location_id,
                        "floor_id": floor_id, "status": status,
                        "mission_id": mission_id,
                        "event_id": event.event_id, "time": event.timestamp_utc,
                    }
            self._json(list(latest.values()))
            return
        if path=="/api/events":
            events=self.server.ledger.list_events(limit=100,latest=True)
            self._json([{"id":e.event_id,"time":e.timestamp_utc,"actor":e.actor_id,"version":e.actor_version,
                "domain":e.domain,"type":e.event_type,"aggregate":e.aggregate_id,"payload":e.payload,
                "hash":e.event_hash} for e in events])
            return
        if path=="/api/agents":
            with sqlite3.connect(self.server.database) as db:
                try:
                    rows=db.execute("""SELECT p.agent_id,p.display_name,p.department,p.role,
                        p.runtime_version,p.profile_version,COALESCE(m.metadata_json,'{}'),
                        COALESCE(m.metadata_version,0)
                        FROM agent_profiles p LEFT JOIN agent_profile_metadata m
                        ON m.agent_id=p.agent_id AND m.metadata_version=(
                            SELECT MAX(m2.metadata_version) FROM agent_profile_metadata m2
                            WHERE m2.agent_id=p.agent_id)
                        ORDER BY p.department,p.agent_id""").fetchall()
                except sqlite3.OperationalError:
                    try:
                        rows=db.execute("""SELECT agent_id,display_name,department,role,
                            runtime_version,profile_version,'{}',0
                            FROM agent_profiles ORDER BY department,agent_id""").fetchall()
                    except sqlite3.OperationalError:
                        rows=[]
            self._json([{"id":r[0],"name":r[1],"department":r[2],"role":r[3],
                "runtime":r[4],"profile_version":r[5],"metadata":json.loads(r[6]),
                "metadata_version":r[7]} for r in rows])
            return
        if path=="/api/tasks":
            with sqlite3.connect(self.server.database) as db:
                try:
                    rows = db.execute("""SELECT task_id, mission_id, title, department,
                        assigned_agent_id, required_skill, status, attempt_count, max_attempts,
                        lease_expires_at, last_error, updated_at
                        FROM task_queue ORDER BY updated_at DESC LIMIT 100""").fetchall()
                except sqlite3.OperationalError:
                    rows = []
            self._json([{"id": r[0], "mission_id": r[1], "title": r[2],
                "department": r[3], "assigned_agent_id": r[4], "required_skill": r[5],
                "status": r[6], "attempt_count": r[7], "max_attempts": r[8],
                "lease_expires_at": r[9], "last_error": r[10], "updated_at": r[11]}
                for r in rows])
            return
        if path=="/api/missions":
            with sqlite3.connect(self.server.database) as db:
                try:
                    rows=db.execute("SELECT mission_id,title,department,status,acceptance_json,owner_approval_required,approval_ref FROM missions ORDER BY updated_at DESC LIMIT 100").fetchall()
                except sqlite3.OperationalError: rows=[]
            self._json([{"id":r[0],"title":r[1],"department":r[2],"status":r[3],
                "acceptance":json.loads(r[4]),"approval_required":bool(r[5]),"approval_ref":r[6]} for r in rows])
            return
        asset="index.html" if path=="/" else path.lstrip("/")
        if asset not in ASSETS:
            self._send(404,"Not found","text/plain; charset=utf-8"); return
        try: content=(UI_ROOT/asset).read_bytes()
        except OSError:
            self._send(503,"Mission Control UI assets unavailable","text/plain; charset=utf-8"); return
        self._send(200,content,ASSETS[asset])

    def do_POST(self):
        if not self._host_allowed():
            self._send(403, "Forbidden", "text/plain; charset=utf-8"); return
        path = urlsplit(self.path).path
        if path == "/api/owner/session":
            authority = getattr(self.server, "owner_sessions", None)
            if authority is None:
                self._send(503, "Owner authentication is not configured", "text/plain; charset=utf-8"); return
            header = self.headers.get("Authorization", "")
            if not header.startswith("Bearer "):
                self._send(401, "Owner bootstrap credential required", "text/plain; charset=utf-8"); return
            try:
                token = authority.issue_from_bootstrap(header[7:])
            except (PermissionError, ValueError):
                self._send(401, "Owner bootstrap credential rejected", "text/plain; charset=utf-8"); return
            self._json({"access_token": token, "token_type": "Bearer",
                        "expires_in": authority.ttl_seconds})
            return
        identity = self._owner_identity()
        if identity is None:
            self._send(401, "Owner authentication required", "text/plain; charset=utf-8"); return
        try:
            if path == "/api/owner/messages":
                body = self._read_json_body()
                result = self.server.owner_channel.send_from_owner(
                    message_id=str(body.get("message_id", "")),
                    recipient_id=str(body.get("recipient_id", "")),
                    priority=str(body.get("priority", "NORMAL")),
                    subject=str(body.get("subject", "")), body=str(body.get("body", "")),
                    evidence_refs=body.get("evidence_refs", []))
                self._json(result); return
            prefix = "/api/owner/messages/"
            suffix = "/acknowledge"
            if path.startswith(prefix) and path.endswith(suffix):
                message_id = unquote(path[len(prefix):-len(suffix)].strip("/"))
                if not message_id or "/" in message_id:
                    self._send(400, "Invalid message identifier", "text/plain; charset=utf-8"); return
                self._json(self.server.owner_channel.acknowledge(
                    message_id=message_id, actor_id=identity.owner_id))
                return
        except (ValueError, KeyError, PermissionError, json.JSONDecodeError) as exc:
            self._send(400, str(exc), "text/plain; charset=utf-8"); return
        self._send(404, "Unknown owner endpoint", "text/plain; charset=utf-8")

    def _json(self,value):
        self._send(200,json.dumps(value,ensure_ascii=False,separators=(",",":")),"application/json; charset=utf-8")

def main():
    parser=argparse.ArgumentParser(prog="wi-mission-control")
    parser.add_argument("--data-dir",default=".wi-data")
    parser.add_argument("--host",default="127.0.0.1")
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    if args.host not in {"127.0.0.1","localhost"}:
        parser.error("Mission Control prototype must bind to loopback only")
    root=Path(args.data_dir); root.mkdir(parents=True,exist_ok=True)
    database=root/"wi.sqlite3"
    httpd=ThreadingHTTPServer((args.host,args.port),Handler)
    httpd.daemon_threads=True
    httpd.ledger=EventLedger(database)
    httpd.whetzy_stewardship=WhetzyStewardship(database,httpd.ledger,owner_id=None)
    httpd.owner_channel=OwnerChannel(database,httpd.ledger,owner_id=os.environ.get("WI_OWNER_ID","FGT"))
    session_secret=os.environ.get("WI_OWNER_SESSION_SECRET","").encode("utf-8")
    httpd.owner_sessions=(OwnerSessionAuthority(session_secret,database,
        owner_id=os.environ.get("WI_OWNER_ID","FGT"))
        if len(session_secret)>=32 else None)
    httpd.database=str(database)
    print(f"WI Mission Control (read-only) at http://{args.host}:{args.port}")
    try: httpd.serve_forever()
    except KeyboardInterrupt: pass
    finally: httpd.server_close()

if __name__=="__main__": main()
