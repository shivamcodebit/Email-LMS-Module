"""HTTP server for audio pipeline on port 8001. Upload audio -> clean -> transcribe -> DOCX -> email."""

import html
import http.server
import json
import os
import re
import threading
import time
import uuid
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent

from pipeline import run_pipeline, TEMP_DIR, OUTPUT_DIR, PACKAGE_DIR

TASKS = {}

UPLOAD_FORM = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Audio Pipeline</title>
<style>
  body{font-family:sans-serif;max-width:700px;margin:40px auto;padding:0 20px;background:#f5f5f5}
  h1{color:#1a252c;border-bottom:2px solid #006d77;padding-bottom:8px}
  label{display:block;margin:12px 0 4px;font-weight:600;color:#333}
  input,textarea{width:100%;padding:8px;border:1px solid #ccc;border-radius:4px;box-sizing:border-box}
  input[type=file]{padding:4px}
  button{background:#006d77;color:#fff;border:none;padding:10px 24px;border-radius:4px;font-size:16px;cursor:pointer;margin-top:16px}
  button:disabled{background:#999}
  #status{margin-top:16px;padding:12px;border-radius:4px;display:none}
  #status.running{background:#fff3cd;border:1px solid #ffc107;display:block}
  #status.success{background:#d4edda;border:1px solid #28a745;display:block}
  #status.error{background:#f8d7da;border:1px solid #dc3545;display:block}
  #log{background:#1a252c;color:#e0e0e0;padding:12px;border-radius:4px;font-family:monospace;font-size:13px;white-space:pre-wrap;max-height:300px;overflow-y:auto;margin-top:8px;display:none}
</style></head>
<body>
<h1>Audio Pipeline</h1>
<form id="uploadForm" enctype="multipart/form-data">
  <label>Audio File</label>
  <input type="file" name="audio" accept="audio/*,video/*" required>
  <label>Student Email</label>
  <input type="email" name="student_email" required>
  <label>Student Name</label>
  <input type="text" name="student_name" required>
  <label>Chapter Title</label>
  <input type="text" name="chapter_title" required>
  <button type="submit">Process & Send Email</button>
</form>
<div id="status"></div>
<div id="log"></div>
<script>
const form=document.getElementById('uploadForm');
const statusDiv=document.getElementById('status');
const logDiv=document.getElementById('log');
form.addEventListener('submit',async e=>{
  e.preventDefault();
  const btn=form.querySelector('button');
  btn.disabled=true;btn.textContent='Processing...';
  statusDiv.className='running';statusDiv.textContent='Uploading...';statusDiv.style.display='block';
  logDiv.style.display='none';
  try{
    const fd=new FormData(form);
    const resp=await fetch('/process',{method:'POST',body:fd});
    const data=await resp.json();
    if(!data.task_id){throw new Error(data.message||'Upload failed')}
    poll(data.task_id);
  }catch(err){
    statusDiv.className='error';statusDiv.textContent='Error: '+err.message;
    btn.disabled=false;btn.textContent='Process & Send Email';
  }
});
async function poll(id){
  const resp=await fetch('/status/'+id);
  const data=await resp.json();
  logDiv.style.display='block';
  logDiv.textContent=(data.logs||[]).join('');
  logDiv.scrollTop=logDiv.scrollHeight;
  if(data.status==='running'){
    statusDiv.className='running';statusDiv.textContent='Processing...';
    setTimeout(()=>poll(id),1000);
  }else if(data.status==='success'){
    statusDiv.className='success';
    if(data.result&&data.result.docx_path){
      const fn=data.result.docx_path.split('/').pop();
      statusDiv.innerHTML='Done! <a href="/output/'+fn+'" download>Download DOCX</a> | '+data.result.message;
    }else{statusDiv.textContent=data.result.message||'Done!';}
    document.querySelector('button').disabled=false;
    document.querySelector('button').textContent='Process & Send Email';
  }else{
    statusDiv.className='error';
    statusDiv.textContent='Failed: '+(data.result?data.result.message:'Unknown error');
    document.querySelector('button').disabled=false;
    document.querySelector('button').textContent='Process & Send Email';
  }
}
</script>
</body></html>"""


class PipelineHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self._html(200, UPLOAD_FORM)
        elif self.path.startswith("/status/"):
            task_id = self.path.split("/")[-1]
            self._serve_status(task_id)
        elif self.path.startswith("/output/"):
            filename = self.path.split("/")[-1]
            self._serve_file(OUTPUT_DIR / filename)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/process":
            self._handle_process()
        else:
            self.send_error(404)

    def _handle_process(self):
        ct = self.headers.get("Content-Type", "")
        cl = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(cl)

        try:
            boundary = ct.split("boundary=")[1].strip().strip('"')
        except (IndexError, AttributeError):
            self._json(400, {"error": "Missing boundary"})
            return

        boundary_bytes = b"--" + boundary.encode()
        parts = body.split(boundary_bytes)

        fields = {}
        audio_data = None
        audio_name = None

        for part in parts:
            part = part.strip()
            if not part or part == b"--":
                continue
            if b"\r\n\r\n" not in part:
                continue
            header, content = part.split(b"\r\n\r\n", 1)
            if content.endswith(b"\r\n"):
                content = content[:-2]
            header_text = header.decode("utf-8", errors="ignore")

            fn_match = re.search(r'filename="([^"]+)"', header_text, re.IGNORECASE)
            name_match = re.search(r'name="([^"]+)"', header_text, re.IGNORECASE)
            field_name = name_match.group(1) if name_match else None

            if fn_match:
                audio_data = content
                audio_name = fn_match.group(1)
            elif field_name:
                fields[field_name] = content.decode("utf-8", errors="ignore").strip()

        if not audio_data:
            self._json(400, {"error": "No audio file uploaded"})
            return

        required = ["student_email", "student_name", "chapter_title"]
        for r in required:
            if not fields.get(r):
                self._json(400, {"error": f"Missing field: {r}"})
                return

        TEMP_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", audio_name or "upload")
        audio_path = TEMP_DIR / safe_name
        audio_path.write_bytes(audio_data)

        task_id = str(uuid.uuid4())
        TASKS[task_id] = {"status": "running", "logs": [], "result": None}

        def _run():
            logs = TASKS[task_id]["logs"]
            try:
                logs.append("[System] Audio saved. Cleaning...\n")
                result = run_pipeline(
                    audio_path=audio_path,
                    student_email=fields["student_email"],
                    student_name=fields["student_name"],
                    chapter_title=fields["chapter_title"],
                )
                TASKS[task_id]["result"] = result
                TASKS[task_id]["status"] = "success" if result["success"] else "failed"
                logs.append(f"[System] {'Success' if result['success'] else 'Failed'}: {result['message']}\n")
            except Exception as e:
                TASKS[task_id]["status"] = "failed"
                TASKS[task_id]["result"] = {"success": False, "message": str(e)}
                logs.append(f"[Error] {e}\n")
            finally:
                if audio_path.exists():
                    audio_path.unlink()

        t = threading.Thread(target=_run, daemon=True)
        t.start()

        self._json(200, {"task_id": task_id})

    def _serve_status(self, task_id: str):
        task = TASKS.get(task_id)
        if not task:
            self._json(404, {"error": "Task not found"})
            return
        self._json(200, {
            "status": task["status"],
            "logs": task["logs"],
            "result": task["result"],
        })

    def _serve_file(self, path: Path):
        path = path.resolve()
        if not path.is_relative_to(OUTPUT_DIR.resolve()) or not path.exists():
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        self.send_header("Content-Disposition", f'attachment; filename="{path.name}"')
        self.end_headers()
        self.wfile.write(path.read_bytes())

    def _html(self, code: int, body: str):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def _json(self, code: int, data: dict):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def log_message(self, format, *args):
        pass


def main():
    port = int(os.getenv("PORT", "8001"))
    server = http.server.HTTPServer(("0.0.0.0", port), PipelineHandler)
    print(f"[audio-pipeline] Server at http://localhost:{port}")
    if not os.getenv("EMAIL_ADDRESS"):
        print(f"[audio-pipeline] WARNING: EMAIL_ADDRESS not set. Create a .env file in {PACKAGE_DIR / '.env'}")
        print(f"  EMAIL_ADDRESS=your_email@gmail.com")
        print(f"  EMAIL_APP_PASSWORD=your_app_password")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.server_close()


if __name__ == "__main__":
    main()
