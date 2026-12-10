from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent


class ProfileHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        if self.path != "/api/profile":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            profile = json.loads(body)

            basics = profile.get("basics") if isinstance(profile, dict) else None
            if (
                not isinstance(profile, dict)
                or not isinstance(basics, dict)
                or not (
                    str(basics.get("name", "")).strip()
                    or str(basics.get("handle", "")).strip()
                )
            ):
                self.send_error(400, "Invalid profile")
                return

            profile_path = ROOT / "published-profile.json"
            profile_path.write_text(
                json.dumps(profile, ensure_ascii=False),
                encoding="utf-8",
            )

            subprocess.run(["git", "add", "--", "published-profile.json"], cwd=ROOT, check=True)
            commit = subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Chris Romil Tugade",
                    "-c",
                    "user.email=chrisromiltugade-png@users.noreply.github.com",
                    "commit",
                    "-m",
                    "Update published glass profile",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            if commit.returncode not in (0, 1):
                raise RuntimeError(commit.stderr.strip())

            subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, check=True)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True}).encode("utf-8"))
        except Exception as error:
            print(f"Profile upload failed: {error}", flush=True)
            self.send_error(500, "Profile upload failed")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8080), ProfileHandler)
    print("Profile server listening on http://127.0.0.1:8080", flush=True)
    server.serve_forever()
