"""
app.py – Gradio 6 front-end for the Fordham Off-Campus Housing RAG Agent.

What it does
────────────
• On startup: populates ChromaDB from documents/ (skipped if already filled).
• Serves a chat interface where students can ask free-text questions.
• Offers sample question buttons that pre-populate the input box.
• Every response includes inline citations drawn from retrieved chunks.

Run
───
  export GROQ_API_KEY="gsk_..."
  python app.py
"""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
load_dotenv()  # loads GROQ_API_KEY (and any other vars) from .env

import gradio as gr

from new_generator import embed_and_store, get_collection, query_llm
from newer_ingest import process_all

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DOCUMENTS_DIR: str = "documents"
APP_TITLE: str = "Fordham Off-Campus Housing Assistant"

SAMPLE_QUESTIONS: list[str] = [
    "What methods of transportation can I use to get around campus?",
    "What responsibilities would I assume when signing a lease?",
    "What neighborhoods do students look for housing in?",
    "Are there any services that help students who commute to class?",
    "What is the average cost of rent for a student living off-campus?",
    "What is renters' insurance and do I need it as a student?",
    "How can I contact the Commuter Student Services office?",
    "What should I look out for when reviewing a lease agreement?",
]

# ---------------------------------------------------------------------------
# Startup – populate vector store once
# ---------------------------------------------------------------------------


def _ensure_collection_populated() -> None:
    """Ingest and embed documents on first run; skip if already stored."""
    collection = get_collection()
    if collection.count() > 0:
        print(f"[app] Collection already contains {collection.count()} chunks — skipping ingest.")
        return

    doc_dir = Path(DOCUMENTS_DIR)
    if not doc_dir.is_dir() or not list(doc_dir.glob("*.html")):
        raise FileNotFoundError(
            f"No HTML files found in '{DOCUMENTS_DIR}/'.\n"
            "Run:  python download_docs.py   to fetch the source documents first."
        )

    print("[app] First run — ingesting and embedding documents …")
    chunks = process_all(DOCUMENTS_DIR)
    embed_and_store(chunks)
    print(f"[app] ✓ Ready. {collection.count()} chunks indexed.")


# ---------------------------------------------------------------------------
# Chat handler
# ---------------------------------------------------------------------------


def respond(
    user_message: str,
    history: list[dict],
) -> tuple[str, list[dict]]:
    """Process a student query and return a grounded, cited answer."""
    if not user_message.strip():
        return "", history

    try:
        result = query_llm(user_message)
        answer = result["answer"]
    except EnvironmentError as exc:
        answer = (
            f"⚠️ Configuration error: {exc}\n\n"
            "Please set the GROQ_API_KEY environment variable and restart."
        )
    except RuntimeError as exc:
        answer = (
            f"⚠️ Knowledge base error: {exc}\n\n"
            "Try running `python download_docs.py` then `python new_generator.py` first."
        )
    except Exception as exc:  # noqa: BLE001
        answer = f"⚠️ Unexpected error: {exc}"

    history = history or []
    history.append({"role": "user", "content": user_message})
    history.append({"role": "assistant", "content": answer})
    return "", history


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------


def build_ui() -> gr.Blocks:
    with gr.Blocks(title=APP_TITLE) as demo:

        gr.Markdown(f"# 🏠 {APP_TITLE}")
        gr.Markdown(
            "Ask anything about **off-campus housing**, **leases**, **transportation**, "
            "**renters' insurance**, or **commuter resources** at Fordham's Rose Hill campus. "
            "Answers are grounded in official Fordham documents and always include sources."
        )

        with gr.Row():

            # ── Chat panel ───────────────────────────────────────────────────
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(label="Conversation", height=460)

                msg_box = gr.Textbox(
                    placeholder="Ask a question about off-campus housing …",
                    show_label=False,
                    lines=2,
                )

                with gr.Row():
                    send_btn = gr.Button("Send", variant="primary")
                    clear_btn = gr.Button("Clear", variant="secondary")

            # ── Sample questions panel ───────────────────────────────────────
            with gr.Column(scale=1):
                gr.Markdown("### 💡 Sample questions")
                gr.Markdown("*Click to load, then press Send.*")

                sample_btns = [
                    gr.Button(q, size="sm") for q in SAMPLE_QUESTIONS
                ]

        gr.Markdown(
            "*Answers are generated from official Fordham University documents and "
            "The Fordham Ram. Always verify important details directly with the "
            "[Commuter Student Services office](https://www.fordham.edu/student-life/"
            "commuter-student-services/rose-hill-commuter-student-services/"
            "information-and-services/).*"
        )

        # ── Event wiring ─────────────────────────────────────────────────────

        send_btn.click(respond, inputs=[msg_box, chatbot], outputs=[msg_box, chatbot])
        msg_box.submit(respond, inputs=[msg_box, chatbot], outputs=[msg_box, chatbot])
        clear_btn.click(lambda: ([], ""), outputs=[chatbot, msg_box])

        for btn, question in zip(sample_btns, SAMPLE_QUESTIONS):
            btn.click(lambda q=question: q, outputs=msg_box)

    return demo


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    _ensure_collection_populated()
    build_ui().launch(server_port=7860, show_error=True)
