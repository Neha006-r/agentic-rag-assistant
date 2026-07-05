import { useState, useRef, useEffect } from "react";

const API_URL = "http://localhost:8000/chat";

const TOOL_LABELS = {
  search_knowledge_base: "📚 Knowledge base",
  web_search: "🌐 Web search",
  calculate: "🧮 Calculator",
  get_weather: "⛅ Weather",
};

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendMessage = async () => {
    const text = input.trim();
    if (!text || loading) return;

    // Build history from the conversation so far (role/content only —
    // tool traces are per-turn and don't need to be replayed).
    const priorHistory = messages.map((m) => ({
      role: m.role,
      content: m.content,
    }));

    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, history: priorHistory }),
      });

      if (!res.ok) throw new Error(`Server responded with ${res.status}`);

      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.answer, trace: data.trace },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            "Couldn't reach the backend. Make sure it's running at http://localhost:8000 (see README).",
          trace: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>Agentic RAG Assistant</h1>
        <p>Ask it something — watch which tool it picks and why.</p>
      </header>

      <main className="chat">
        {messages.length === 0 && (
          <div className="empty-state">
            <p>Try one of these:</p>
            <ul>
              <li>"What is retrieval-augmented generation?" → knowledge base</li>
              <li>"What's today's weather in Bangalore?" → web search</li>
              <li>"What's 4832 divided by 17?" → calculator</li>
            </ul>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`message ${m.role}`}>
            <div className="bubble">{m.content}</div>
            {m.trace && m.trace.length > 0 && (
              <div className="trace">
                {m.trace.map((t, j) => (
                  <div key={j} className="trace-item">
                    <span className="trace-tool">
                      {TOOL_LABELS[t.tool] || t.tool}
                    </span>
                    <span className="trace-input">
                      {JSON.stringify(t.input)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="message assistant">
            <div className="bubble thinking">Thinking…</div>
          </div>
        )}
        <div ref={bottomRef} />
      </main>

      <footer className="input-row">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask something..."
          rows={1}
        />
        <button onClick={sendMessage} disabled={loading}>
          Send
        </button>
      </footer>
    </div>
  );
}

export default App;
