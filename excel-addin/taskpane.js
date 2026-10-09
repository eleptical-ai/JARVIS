/* JARVIS Excel task pane. No API key is embedded in this file. */
(function () {
  const $ = (id) => document.getElementById(id);
  let lastAnswer = "";
  const store = {
    get: (key) => { try { return sessionStorage.getItem(key) || ""; } catch (_) { return ""; } },
    set: (key, value) => { try { sessionStorage.setItem(key, value); } catch (_) {} }
  };
  $("endpoint").value = store.get("jarvis_endpoint");
  $("token").value = store.get("jarvis_token");

  function status(message) { $("connection").textContent = message; }
  function endpoint() { return $("endpoint").value.trim().replace(/\/+$/, ""); }

  $("save").addEventListener("click", () => {
    const url = endpoint();
    if (!/^https:\/\//i.test(url)) {
      status("Please use an HTTPS server URL.");
      return;
    }
    store.set("jarvis_endpoint", url);
    store.set("jarvis_token", $("token").value.trim());
    status("Connection settings saved for this session.");
  });

  $("selection").addEventListener("click", async () => {
    if (!window.Excel) { status("Open this task pane inside Excel to read cells."); return; }
    try {
      await Excel.run(async (ctx) => {
        const range = ctx.workbook.getSelectedRange();
        range.load(["address", "values", "formulas"]);
        await ctx.sync();
        $("prompt").value = "Help me with selected Excel range " + range.address +
          ". Values: " + JSON.stringify(range.values) +
          ". Formulas: " + JSON.stringify(range.formulas) +
          ". Explain in Hindi/Hinglish and suggest improvements.";
        status("Selected cells loaded into the prompt. Review before sending.");
      });
    } catch (err) { status("Could not read selection: " + err.message); }
  });

  $("ask").addEventListener("click", async () => {
    const url = endpoint();
    const token = $("token").value.trim() || store.get("jarvis_token");
    const message = $("prompt").value.trim();
    if (!/^https:\/\//i.test(url)) { status("Enter a valid HTTPS server URL."); return; }
    if (!token) { status("Enter the access token from your hosting environment."); return; }
    if (!message) { status("Type a question first."); return; }
    $("answer").textContent = "JARVIS is thinking…";
    $("ask").disabled = true;
    try {
      const response = await fetch(url + "/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Authorization": "Bearer " + token },
        body: JSON.stringify({ message })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.message || data.error || ("HTTP " + response.status));
      lastAnswer = data.answer || data.message || JSON.stringify(data, null, 2);
      $("answer").textContent = lastAnswer;
      status(data.status === "degraded" ? "Server is online, but its AI provider is not configured or reachable." : "Reply received.");
    } catch (err) {
      lastAnswer = "";
      $("answer").textContent = "Connection failed: " + err.message;
      status("Check server URL, token, CORS settings, and hosting logs.");
    } finally { $("ask").disabled = false; }
  });

  $("insert").addEventListener("click", async () => {
    if (!lastAnswer) { status("Ask JARVIS first."); return; }
    if (!window.Excel) { status("Open this task pane inside Excel to insert an answer."); return; }
    try {
      await Excel.run(async (ctx) => {
        const range = ctx.workbook.getSelectedRange();
        range.values = [[lastAnswer]];
        await ctx.sync();
        status("Answer inserted into the selected cell.");
      });
    } catch (err) { status("Could not insert answer: " + err.message); }
  });

  $("clear").addEventListener("click", () => { $("prompt").value = ""; $("answer").textContent = ""; lastAnswer = ""; });
  if (window.Office && Office.onReady) {
    Office.onReady(() => status("Excel add-in loaded. Configure the server URL and access token."));
  }
})();