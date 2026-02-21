#!/usr/bin/env python3
import http.server
import json
import sys
import os
import subprocess
import tempfile
import shutil
import cgi

PORT = int(os.environ.get("PORT", 3000))
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src", "web")

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def do_GET(self):
        if self.path == "/api/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True}).encode())
        else:
            super().do_GET()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        if self.path == "/api/analyze":
            content_type = self.headers.get("Content-Type", "")
            
            if content_type.startswith("application/json"):
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length)
                
                with tempfile.NamedTemporaryFile(mode="wb", suffix=".json", delete=False) as tf:
                    tf.write(body)
                    tf_path = tf.name
                
                try:
                    result = subprocess.run(
                        ["./cli.sh", tf_path],
                        capture_output=True,
                        text=True,
                        cwd=os.path.dirname(os.path.abspath(__file__))
                    )
                    
                    self.send_response(200 if result.returncode == 0 else 400)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    
                    if result.returncode == 0:
                        self.wfile.write(result.stdout.encode())
                    else:
                        out = result.stdout.strip()
                        if out.startswith("{"):
                            self.wfile.write(out.encode())
                        else:
                            self.wfile.write(json.dumps({
                                "ok": False,
                                "error": {
                                    "code": "ANALYSIS_FAILED",
                                    "message": result.stderr or out or "Failed to analyze transaction"
                                }
                            }).encode())
                finally:
                    os.unlink(tf_path)

            elif content_type.startswith("multipart/form-data"):
                form = cgi.FieldStorage(
                    fp=self.rfile,
                    headers=self.headers,
                    environ={'REQUEST_METHOD': 'POST', 'CONTENT_TYPE': self.headers['Content-Type']}
                )
                
                if "blk" not in form or "rev" not in form or "xor" not in form:
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": False, "error": {"code": "MISSING_FILES", "message": "Need blk, rev, and xor files"}}).encode())
                    return

                temp_dir = tempfile.mkdtemp()
                try:
                    blk_path = os.path.join(temp_dir, "blk.dat")
                    rev_path = os.path.join(temp_dir, "rev.dat")
                    xor_path = os.path.join(temp_dir, "xor.dat")

                    with open(blk_path, 'wb') as f: f.write(form["blk"].file.read())
                    with open(rev_path, 'wb') as f: f.write(form["rev"].file.read())
                    with open(xor_path, 'wb') as f: f.write(form["xor"].file.read())

                    result = subprocess.run(
                        ["./cli.sh", "--block", blk_path, rev_path, xor_path],
                        capture_output=True,
                        text=True,
                        cwd=os.path.dirname(os.path.abspath(__file__))
                    )
                    
                    if result.returncode != 0:
                        self.send_response(400)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.end_headers()
                        out = result.stdout.strip()
                        if out.startswith("{"):
                            self.wfile.write(out.encode())
                        else:
                            self.wfile.write(json.dumps({
                                "ok": False,
                                "error": {
                                    "code": "BLOCK_ANALYSIS_FAILED",
                                    "message": result.stderr or out or "Failed to analyze block"
                                }
                            }).encode())
                        return
                    
                    import glob
                    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
                    latest_files = sorted(glob.glob(os.path.join(out_dir, "*.json")), key=os.path.getmtime)
                    if not latest_files:
                        raise Exception("No output file generated")
                        
                    with open(latest_files[-1], 'r') as f:
                        report_data = f.read()
                        
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(report_data.encode())

                except Exception as e:
                    self.send_response(500)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "ok": False, 
                        "error": {"code": "INTERNAL_ERROR", "message": str(e)}
                    }).encode())
                finally:
                    shutil.rmtree(temp_dir)
            else:
                self.send_response(400)
                self.end_headers()
                
        else:
            self.send_response(404)
            self.end_headers()

def main():
    print(f"http://127.0.0.1:{PORT}")
    sys.stdout.flush()
    class QuietHandler(Handler):
        def log_message(self, format, *args):
            pass
            
    http.server.HTTPServer(("", PORT), QuietHandler).serve_forever()

if __name__ == "__main__":
    main()

