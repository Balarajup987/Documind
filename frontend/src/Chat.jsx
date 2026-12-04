
import { useEffect, useState } from "react";
import "./Chat.css";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API = "/api/v1";

// Add JWT authentication to API requests.
function getAuthHeaders(includeJson = false) {
  const token = localStorage.getItem("access_token");

  return {
    ...(includeJson && {
      "Content-Type": "application/json",
    }),
    ...(token && {
      Authorization: `Bearer ${token}`,
    }),
  };
}

export default function Chat() {
  const [documents, setDocuments] = useState([]);
  const [documentId, setDocumentId] = useState("");
  const [question, setQuestion] = useState("");

  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [conversationId, setConversationId] = useState("");
  const [conversations, setConversations] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [conversationsLoaded, setConversationsLoaded] = useState(false);

  // Load documents belonging to the logged-in user.
  useEffect(() => {
    async function loadDocuments() {
      try {
        const response = await fetch(`${API}/documents/`, {
          headers: getAuthHeaders(),
        });

        if (!response.ok) {
          throw new Error("Failed to load documents");
        }

        const data = await response.json();

        console.log("Documents API response:", data);

        const documentList = Array.isArray(data)
          ? data
          : Array.isArray(data.documents)
          ? data.documents
          : Array.isArray(data.items)
          ? data.items
          : Array.isArray(data.data)
          ? data.data
          : [];

        setDocuments(documentList);

        if (documentList.length > 0) {
          setDocumentId((currentId) => {
            const exists = documentList.some(
              (doc) => doc.document_id === currentId
            );

            return exists
              ? currentId
              : documentList[0].document_id;
          });
        }
      } catch (err) {
        console.error("Document loading error:", err);
        setError(err.message);
      }
    }

    loadDocuments();
  }, []);

  // Load conversations belonging to the logged-in user.
  useEffect(() => {
    async function loadConversations() {
      try {
        const response = await fetch(`${API}/conversations`, {
          headers: getAuthHeaders(),
        });

        if (!response.ok) {
          throw new Error("Failed to load saved conversations");
        }

        const data = await response.json();

        setConversations(Array.isArray(data) ? data : []);
      } catch (err) {
        console.error("Conversation loading error:", err);
        setError(err.message);
      } finally {
        setConversationsLoaded(true);
      }
    }

    loadConversations();
  }, []);

  // Automatically restore the latest conversation for the selected PDF.
  useEffect(() => {
    if (!documentId || !conversationsLoaded) {
      return;
    }

    const documentConversations = conversations
      .filter(
        (conversation) =>
          conversation.document_id === documentId
      )
      .sort(
        (a, b) =>
          new Date(b.updated_at) - new Date(a.updated_at)
      );

    if (documentConversations.length > 0) {
      setConversationId(documentConversations[0].id);
    } else {
      setConversationId("");
      setMessages([]);
    }
  }, [documentId, conversations, conversationsLoaded]);

  // Load selected conversation and its messages.
  useEffect(() => {
    if (!conversationId) {
      return;
    }

    let cancelled = false;

    async function loadConversation() {
      setHistoryLoading(true);

      try {
        // Load conversation details.
        const conversationResponse = await fetch(
          `${API}/conversations/${conversationId}`,
          {
            headers: getAuthHeaders(),
          }
        );

        if (!conversationResponse.ok) {
          throw new Error("Failed to load conversation details");
        }

        const conversation = await conversationResponse.json();

        if (cancelled) {
          return;
        }

        // Load conversation messages.
        const messagesResponse = await fetch(
          `${API}/conversations/${conversationId}/messages`,
          {
            headers: getAuthHeaders(),
          }
        );

        if (!messagesResponse.ok) {
          throw new Error("Failed to load conversation messages");
        }

        const data = await messagesResponse.json();

        if (cancelled) {
          return;
        }

        setMessages(
          data.map((message) => ({
            role: message.role,
            content: message.content,
            sources: message.sources || [],
          }))
        );
      } catch (err) {
        if (!cancelled) {
          console.error("Conversation loading error:", err);
          setError(err.message);
        }
      } finally {
        if (!cancelled) {
          setHistoryLoading(false);
        }
      }
    }

    loadConversation();

    return () => {
      cancelled = true;
    };
  }, [conversationId]);

  // Send question.
  async function sendQuestion(e) {
    e.preventDefault();

    if (!question.trim() || !documentId || loading) {
      return;
    }

    const userMessage = {
      role: "user",
      content: question.trim(),
    };

    const updatedMessages = [...messages, userMessage];

    setMessages(updatedMessages);
    setQuestion("");
    setLoading(true);
    setError("");

    try {
      const chatHistory = messages.map((message) => ({
        role: message.role,
        content: message.content,
      }));

      // Create a conversation if this is a new chat.
      let activeConversationId = conversationId;

      if (!activeConversationId) {
        const createResponse = await fetch(
          `${API}/conversations`,
          {
            method: "POST",
            headers: getAuthHeaders(true),
            body: JSON.stringify({
              title: "New Chat",
              document_id: documentId,
            }),
          }
        );

        if (!createResponse.ok) {
          const errorData = await createResponse.json();

          throw new Error(
            errorData.detail || "Failed to create conversation"
          );
        }

        const newConversation = await createResponse.json();

        activeConversationId = newConversation.id;

        setConversationId(activeConversationId);

        setConversations((previous) => [
          newConversation,
          ...previous,
        ]);
      }

      // Ask a question about the selected document.
      const response = await fetch(`${API}/ask`, {
        method: "POST",
        headers: getAuthHeaders(true),
        body: JSON.stringify({
          question: userMessage.content,
          document_id: documentId,
          chat_history: chatHistory,
          conversation_id: activeConversationId,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || data.message || "Failed to get answer"
        );
      }

      const answer =
        data.answer ??
        data.response ??
        data.message ??
        (typeof data === "string" ? data : "");

      if (!answer) {
        throw new Error("The API returned an empty answer");
      }

      setMessages([
        ...updatedMessages,
        {
          role: "assistant",
          content: answer,
          sources: data.sources || [],
        },
      ]);

      // Refresh conversation list.
      const conversationsResponse = await fetch(
        `${API}/conversations`,
        {
          headers: getAuthHeaders(),
        }
      );

      if (conversationsResponse.ok) {
        const conversationsData =
          await conversationsResponse.json();

        setConversations(
          Array.isArray(conversationsData)
            ? conversationsData
            : []
        );
      }
    } catch (err) {
      console.error("Chat error:", err);
      setError(err.message);

      // Remove the optimistic user message if the request failed.
      setMessages(messages);
    } finally {
      setLoading(false);
    }
  }

  const filteredConversations = conversations.filter(
    (conversation) =>
      conversation.document_id === documentId
  );

  return (
    <section className="chat-panel">
      <div className="chat-header">
        <div>
          <h2>Ask your documents</h2>
          <p>Get answers from your uploaded knowledge base.</p>
        </div>

        {/* Document selector */}
        <select
          value={documentId}
          onChange={(e) => {
            setDocumentId(e.target.value);
            setConversationId("");
            setMessages([]);
            setError("");
          }}
          disabled={documents.length === 0}
        >
          {documents.length === 0 ? (
            <option value="">No documents</option>
          ) : (
            documents.map((doc) => (
              <option
                key={doc.document_id}
                value={doc.document_id}
              >
                {doc.filename || "Untitled document"}
              </option>
            ))
          )}
        </select>

        {/* Saved conversation selector */}
        <select
          value={conversationId}
          onChange={(e) => {
            const selectedId = e.target.value;

            setConversationId(selectedId);
            setMessages([]);
            setError("");
          }}
        >
          <option value="">New Chat</option>

          {filteredConversations.map((conversation) => (
            <option
              key={conversation.id}
              value={conversation.id}
            >
              {conversation.title}
            </option>
          ))}
        </select>
      </div>

      <div className="chat-messages">
        {historyLoading && (
          <div className="chat-loading">
            <span>Loading conversation...</span>
          </div>
        )}

        {!historyLoading && messages.length === 0 && (
          <div className="chat-empty">
            <div className="chat-empty-icon">✦</div>
            <h3>Start a conversation</h3>
            <p>Ask a question about your selected PDF.</p>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`chat-message ${message.role}`}
          >
            <div className="message-avatar">
              {message.role === "user" ? "You" : "AI"}
            </div>

            <div className="message-content">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content.replace(/\\([*_`|])/g, "$1")}
              </ReactMarkdown>

              {/* Source citations */}
              {message.sources?.length > 0 && (
                <details className="message-sources">
                  <summary>
                    Sources ({message.sources.length})
                  </summary>

                  {message.sources.map((source, sourceIndex) => (
                    <div
                      key={source.chunk_id || sourceIndex}
                      className="source-item"
                    >
                      <strong>
                        Source {source.source_number || sourceIndex + 1}
                      </strong>

                      <p>
                        <strong>Document:</strong>{" "}
                        {source.filename || "Unknown filename"}
                      </p>

                      <p>
                        <strong>Page:</strong>{" "}
                        {source.page_number != null
                          ? source.page_number
                          : "Unavailable"}
                      </p>

                      <p>{source.text}</p>
                    </div>
                  ))}
                </details>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="chat-loading">
            <span className="loading-dot" />
            <span className="loading-dot" />
            <span className="loading-dot" />
            <span>Thinking...</span>
          </div>
        )}
      </div>

      {error && <div className="chat-error">{error}</div>}

      <form
        className="chat-input-form"
        onSubmit={sendQuestion}
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask something about your document..."
          disabled={!documentId || loading || historyLoading}
        />

        <button
          type="submit"
          disabled={
            !question.trim() ||
            !documentId ||
            loading ||
            historyLoading
          }
        >
          {loading ? "..." : "Send"}
        </button>
      </form>
    </section>
  );
}
