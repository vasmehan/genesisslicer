/* "Run one job" box: type your name, the commands update, copy each one. */
(function () {
  var css = document.createElement("style");
  css.textContent =
    ".rb{border:3px solid transparent;border-radius:20px;padding:22px;background:linear-gradient(var(--surface,#fff),var(--surface,#fff)) padding-box," +
    "linear-gradient(120deg,#e0561b,#f08a24,#8a3ffc,#2457c5) border-box;box-shadow:0 10px 30px rgba(20,20,40,.08)}" +
    ".rb h3{margin:0 0 4px;font-size:22px}.rb>p{margin:0 0 14px;color:var(--ink-2,#444)}" +
    ".rb label{display:block;font-weight:700;margin:0 0 6px}" +
    ".rb input{width:100%;max-width:360px;font:16px system-ui,sans-serif;padding:10px 12px;border:2px solid var(--line,#ddd);border-radius:10px}" +
    ".rb input:focus{outline:none;border-color:#8a3ffc}" +
    ".rb .os{display:flex;gap:6px;margin:16px 0 8px;flex-wrap:wrap}" +
    ".rb .os button{border:1px solid var(--line,#ddd);background:none;border-radius:999px;padding:6px 14px;font:600 14px system-ui,sans-serif;cursor:pointer;color:inherit}" +
    ".rb .os button[aria-pressed=true]{background:#2457c5;border-color:#2457c5;color:#fff}" +
    ".rb .osnote{margin:0 0 14px;color:var(--ink-2,#444);font-size:14.5px}" +
    ".rb ol{margin:0;padding-left:22px;display:grid;gap:14px}.rb li p{margin:0 0 6px}" +
    ".rb .cmd{display:flex;align-items:center;gap:8px;background:#0f1218;border-radius:10px;padding:10px 10px 10px 14px;overflow-x:auto}" +
    ".rb .cmd code{color:#d7dde8;font:14px/1.4 ui-monospace,Menlo,Consolas,monospace;white-space:nowrap;flex:1}" +
    ".rb .cmd button{flex:none;border:1px solid #3a404c;background:#1a1f29;color:#fff;border-radius:8px;padding:6px 10px;font:600 12.5px system-ui,sans-serif;cursor:pointer}" +
    ".rb .after{margin:14px 0 0;font-size:14.5px;color:var(--ink-2,#444)}";
  document.head.appendChild(css);

  var OS = {
    win: { label: "Windows", py: "python", note: "Get Python 3.10 or newer from python.org and tick “Add python.exe to PATH” while installing. Then open the Start menu, type “PowerShell” and open it. If “python” is not found, use “py” instead." },
    mac: { label: "Mac", py: "python3", note: "Get Python 3.10 or newer from python.org. Then press Cmd+Space, type “Terminal” and open it." },
    linux: { label: "Linux", py: "python3", note: "Python 3.10 or newer is usually already there. Open a terminal (often Ctrl+Alt+T)." }
  };
  function guess() {
    var p = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || navigator.userAgent || "";
    return /win/i.test(p) ? "win" : /mac|iphone|ipad/i.test(p) ? "mac" : /linux|x11/i.test(p) ? "linux" : "win";
  }
  function clean(n) { return (n || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 39); }

  function build(box) {
    var os = guess(), name = "";
    try { name = clean(localStorage.getItem("gs-name")); } catch (e) {}
    box.className = "rb";
    box.innerHTML =
      '<h3>Run one job on your computer</h3>' +
      '<p>Free. No account, no API key. One job takes a few seconds to a minute.</p>' +
      '<label for="rb-name">Your GitHub name (it goes in the commands below)</label>' +
      '<input id="rb-name" autocomplete="off" spellcheck="false" placeholder="your-github-name" maxlength="39">' +
      '<div class="os" role="group" aria-label="Your computer"></div><p class="osnote"></p>' +
      '<ol>' +
      '<li><p>Get the code (or <a href="https://github.com/vasmehan/genesisslicer/archive/refs/heads/main.zip">download the ZIP</a> and unzip it). If you already have it, skip this: the runner brings its folder up to date by itself.</p><div class="cmd"><code data-c="1"></code><button type="button">Copy</button></div></li>' +
      '<li><p>Go into the folder and install once:</p><div class="cmd"><code data-c="2"></code><button type="button">Copy</button></div></li>' +
      '<li><p>Once: make a free <a href="https://github.com/signup">GitHub account</a>, install the <a href="https://cli.github.com">GitHub CLI</a> and log in, so your results are sent by themselves:</p><div class="cmd"><code>gh auth login</code><button type="button">Copy</button></div></li>' +
      '<li><p>Run jobs on every processor core and keep going. Results go out 128 at a time; GitHub runs them again and adds them by itself when they all come out the same. Computers with 32 GB or more also take big-memory jobs. Stop any time with Ctrl+C:</p><div class="cmd"><code data-c="3"></code><button type="button">Copy</button></div>' +
      '<p style="margin-top:6px">Just want to try one? Use this instead:</p><div class="cmd"><code data-c="4"></code><button type="button">Copy</button></div></li>' +
      '</ol>' +
      '<p class="after">No GitHub CLI? Leave out <code>--submit</code> and <a href="https://github.com/vasmehan/genesisslicer/upload/main/pool/results">upload the files from <code>pool/results/</code> in the browser</a>. Every result is run again automatically before it counts, then your name appears in the list. ' +
      'Full guide: <a href="https://github.com/vasmehan/genesisslicer/tree/main/pool">pool/README</a>.</p>';
    var input = box.querySelector("input"), osg = box.querySelector(".os"), note = box.querySelector(".osnote");
    input.value = name;
    Object.keys(OS).forEach(function (k) {
      var b = document.createElement("button");
      b.type = "button"; b.textContent = OS[k].label; b.dataset.os = k;
      b.onclick = function () { os = k; render(); };
      osg.appendChild(b);
    });
    function render() {
      var n = clean(input.value) || "YOUR_GITHUB_NAME", py = OS[os].py;
      box.querySelector('[data-c="1"]').textContent = "git clone https://github.com/vasmehan/genesisslicer; cd genesisslicer";
      box.querySelector('[data-c="2"]').textContent = py + " -m pip install -r pool/requirements.txt";
      box.querySelector('[data-c="3"]').textContent = py + " pool/run.py --name " + n + " --workers auto --forever --submit";
      box.querySelector('[data-c="4"]').textContent = py + " pool/run.py --name " + n;
      note.textContent = OS[os].note;
      osg.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.os === os ? "true" : "false"); });
    }
    input.addEventListener("input", function () {
      var c = clean(input.value);
      if (c !== input.value) input.value = c;
      try { localStorage.setItem("gs-name", c); } catch (e) {}
      render();
    });
    box.querySelectorAll(".cmd button").forEach(function (b) {
      b.addEventListener("click", function () {
        var t = b.parentNode.querySelector("code").textContent;
        (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () {
          b.textContent = "Copied ✓"; setTimeout(function () { b.textContent = "Copy"; }, 1500);
        }, function () { b.textContent = "Select and copy"; });
      });
    });
    render();
  }
  function start() { document.querySelectorAll("[data-runbox]").forEach(build); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
