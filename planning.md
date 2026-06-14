# Project 1 Planning: The Unofficial Guide

> Write this document before you write any pipeline code.
> Your spec and architecture diagram are what you'll use to direct AI tools (Claude, Copilot, etc.) to generate your implementation — the more specific they are, the more useful the generated code will be.
> Update the Retrieval Approach and Chunking Strategy sections if you change your approach during implementation.
> Update this file before starting any stretch features.

---

## Domain

<!-- What domain did you choose? Why is this knowledge valuable and hard to find through official channels? --

--->

For my domain, I'm focusing on off-campus housing for the Rose Hill Fordham University Campus. The reason I choose this domain over others is because the all of the information pertaining to off-campus living is deeply nested.

While housing around the Rose Hill Campus is affordable no official documentation or knowledge bases made mention of any external resources students can leverage to actually find housing off-campus. The only document that made recommendations on neighborhoods students should seek or which realities student should contact was a student article.

## Documents

<!-- List your specific sources: URLs, subreddit names, forum threads, or file descriptions.
     Aim for at least 10 sources that together cover different subtopics or perspectives within your domain. -->

| # | Source | Description | URL or location |
|---|--------|-------------|-----------------|
| 1 | Fordham University (Rose Hill Campus) | Responsibilities you assume when living off-campus | https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/|
| 2 | Fordham University (Rose Hill Campus) | General tips for commuters living off-campus |https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/offcampus-housing-tips/ |
| 3 | Fordham University (Rose Hill Campus) | General Information about what to look out for when signing a lease | https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/leases-and-landlords/|
| 4 | Fordham University (Rose Hill Campus) | Information about what renters' insurance is and where to obtain it | https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/renters-insurance/|
| 5 | The Fordham Ram (Official student newspaper) | Off Campus Housing Guide written by staff writter | https://thefordhamram.com/news/fordham-off-campus-housing-guide/|
| 6 | Fordham University (Rose Hill Campus) | Information about Off Campus Transportation Options | https://www.fordham.edu/student-life/safety-health-and-wellness/public-safety/services/campus-shuttle/off-campus-shuttle-information/|
| 7 | Fordham University (Rose Hill Campus) | General information about housing Etiquette | https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/neighborly-etiquette/|
| 8 | Fordham University (Rose Hill Campus) | Information about the Commuter Student Association | https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/commuting-students-association/|
| 9 | Fordham University (Rose Hill Campus) | Information about the services provided by Comuter Assistants | https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/commuter-assistants/|
| 10 | Fordham University (Rose Hill Campus) | Information for contacting the Commuter Student Services Office | https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/information-and-services/|

---

## Chunking Strategy

<!-- How will you split documents into chunks?
     State your chunk size (in tokens or characters), overlap size, and explain why those
     numbers fit the structure of your documents.
     A review-heavy corpus warrants different chunking than a long FAQ. -->

After reviewing the documentation and leveraging Claude for help in choosing a strategy, I believe heading-based semantic chucking would yield the best results. 

**Chunk size:**
Split on the in-body heading patterns we identified. Each heading + its following content = one chunk. This can result in larger than normal chunks if the content under the heading contains more than one paragraph.

**Overlap:**
No overlap is needed in this strategy

**Reasoning:**
All of the documents follow a consistent formatting which allows for this strategy to preserve headings as metadata. This should improve overrall retrievial quality using far less chunks than fix chunks.

---

## Retrieval Approach

<!-- Which embedding model are you using (e.g., all-MiniLM-L6-v2 via sentence-transformers)?
     How many chunks will you retrieve per query (top-k)?
     If you were deploying this for real users and cost wasn't a constraint, what tradeoffs
     would you weigh in choosing a different embedding model — context length, multilingual
     support, accuracy on domain-specific text, latency? -->

**Embedding model:**
all-MiniLM-L6-v

**Top-k:** 10

**Production tradeoff reflection:**
| Concern | Lower K (e.g. 3–5) | Higher K (e.g. 20–50) |
| :--- | :--- | :--- |
| **Latency** | Faster LLM call (shorter prompt) | Slower — more tokens to process |
| **Cost** | Fewer tokens billed | More tokens billed |
| **Recall** | Risk of missing the right chunk | More likely the answer is included |
| **Noise / hallucination** | Less off-topic context injected | More irrelevant chunks can confuse the LLM |
| **Context window pressure** | Lots of headroom | May hit context limits on large chunk sizes |
---

Pieces OS (https://docs.pieces.app/products/core-dependencies/pieces-os) helped produce this chart via the following prompt: "What is Top-K in a production RAG Pipeline?"

The reason why am going with a much lower Top-K than what would normally be used in production is because of the chucking strategy I've choosen. Chucking via Heading-based semantics allows me to be a lot accurate out-the-box compared to a fixed chucking strategy. 

Since I found this pattern in all source docs, I want to take full advantage and leverage what could otherwise be lost in translation in a fixed chucking strategy that may bleed or cut off into irrelevant headers that may contain some semantic relevance. I would much rather reduce the noise as much as possible and dial up or down if I needed to. 

## Evaluation Plan

<!-- List your 5 test questions with their expected correct answers.
     Questions should be specific enough that you can judge whether the system's response
     is right or wrong. "What are good dining halls?" is too vague.
     "What do students say about wait times at [dining hall name] during lunch?" is testable. -->

| # | Question | Expected answer |
|---|----------|-----------------|
| 1 | "What methods of transportation can I use to get around campus?" | Fordham university offers a shuttle bus that is free of charge. |
| 2 | "What responsibilities would I assume when signing a lease?" | Living off campus means you become responsible for playing bills monthly, cooking and cleaning and living in a neighborhood with both students and families. |
| 3 | "What neighborhoods do students look for housing in" | Students usually seek to live in the Belmont neighborhood. |
| 4 | "Are there any services that help students who commute to class" | Yes, Fordham university offers services via the Commuters Services Office. |
| 5 | "What is the average cost of rent for a student living off-campus" | The average cost of rent for a student living off campus depends on the area but typically average rents are $1200 in the Belmont area. |

---

## Anticipated Challenges

<!-- What could go wrong? Name at least two specific risks with reasoning.
     Consider: noisy or inconsistent documents, missing source attribution, off-topic
     retrieval, chunks that split key information across boundaries. -->

1. Missing source or chucks entirely from the "Fordham Off-Campus Housing Guide". This article just so happens to not have the same boiler plate code found in all the other documents.

Planned Fixed: I would need to account for this by evaluating how best to remove not only the boiler plate nav bar but also employ a fixed chucking strategy along side my original chuck by heading strategy. This implementation would mean that ingest.py would need to change. 

2. It is possible for heading-based chucks to produce larger than normal chucks depending on how paragraphs are formatted under a heading and/or subheading. This can be addressed by chucking after a chuck reaches a certain length but I have not yet implemented this since I would first need to evaluate that to be the case.

Planned Fix: If I do run into this issue a potential fix would be to still keep a chuck_size variable to ensure not to large of a chuck is being stored for retrieval. This should allow for chucks that are still semantically relevant to live close together while still perserving both 'heading' and 'subheading' for metadata in the retrieval phase.

3. Ingesting chucks that contain nested headings and subheadings with diverse structures may result in a refactor or adjustment my chucking strategy. I want to perserve this as metadata since I will prepend the heading and subheading to ensure there isn't an issue with source attribution. 

Planned Fix: I will re-evaluate my planning by using Claude + PiecesOS to build a full picture of what can be the done to ensure I am not only preserving metadata such as heading / subheading but ensure source attribution doesn't become fragmented in the retrieval / generation phase.

This is will likely result in a hybird of the two chucking methods being used by further chunking heading-based chunks into multi-part chunks that still draw from one source document in parts.

---

## Architecture

<!-- Draw a diagram of your pipeline showing the five stages:
     Document Ingestion → Chunking → Embedding + Vector Store → Retrieval → Generation
     Label each stage with the tool or library you're using.
     You can use ASCII art, a Mermaid diagram, or embed a sketch as an image.
     You'll use this diagram as context when prompting AI tools to implement each stage. -->

---

User query
    │
    ▼

[1] INGEST          ──► Fordham University Documents are chucked and stored at startup.
    ingest.py
                      Packages: beautifulsoup4 (https://pypi.org/project/beautifulsoup4/), re, pathlib (standard lib)
    |               Main Function: process_all() - chucks all .html files located in "documents" folder
    │               Helper Functions: clean_text() - removes whitespaces and strips any residual HTML artifacts
    |               build_metadata() - used to append metadata to chucks
    

[2] RETRIEVE        ──► Query is embedded and matched against stored chunks.
    retriever.py    Packages: ChromaDB (https://pypi.org/project/chromadb/)
    |               Main Functions: get_collection() - fetches vector store, embed_and_store(chunks) - embeds and store 
    |               chucks, retrieve(query, n_results=N_RESULTS)
    │               
    

[3] GENERATE        ──► Retrieved chunks are passed as context to an LLM, which produces a grounded, cited answer.
    generator.py    Packages: SentenceTransformers
    │               Main Function: query_llm() - embeds the query from the end user and retrieves the semantically
    |               relevant chucks to inject as context for the LLM (Groq) to generate a response. 
    

[4] UI              ──► Gradio chat interface serves the response to the user
    app.py

## AI Tool Plan

<!-- For each part of the pipeline below, describe:
     - Which AI tool you plan to use (Claude, Copilot, ChatGPT, etc.)
     - What you'll give it as input (which sections of this planning.md, which requirements)
     - What you expect it to produce
     - How you'll verify the output matches your spec

     "I'll use AI to help me code" is not a plan.
     "I'll give Claude my Chunking Strategy section and ask it to implement chunk_text()
     with my specified chunk size and overlap" is a plan. -->

**Milestone 3 — Ingestion and chunking:**

AI Tool Use: Pieces OS + Claude

Prompt 1: "I've gathered 10 documents to ingest for a RAG pipeline. This RAG Pipeline will answer questions students may have about off campus living from the Rose Hill Fordham University campus. 

Combing the documents, what similarities in formatting do these documents share that can be leveraged for chucking?"

Expected Output: Claude + Pieces - should produce a response that isn't a fixed chucking strategy since I've validated the documents I've choosen all have the same Nav bar with the exception of Document #5: "https://thefordhamram.com/news/fordham-off-campus-housing-guide/"

Validation Step: I will implement the code produced by Claude and print all chucks to test and validate that each documents is getting chucked begining by it's header and with the relavant content. 


**Milestone 4 — Embedding and retrieval:**

AI Tool Use: Pieces OS + Claude

Prompt: "In a production RAG Pipeline what is standard practice for passing in chucks for the embedding and retrieval phase?

I want to ensure I'm passing in important context like relevant chucks and metadata to allow the LLM to make an informed and grounded response.

Tech Stack: Language: Python 
Module/Packages Used:

* Groq (LLM)
* BeautifulSoup (used to extract the HTML boilerplate code from the source documents used from retrieval)
* Sentence-transformer (SBERT)
* ChromaDB Vector Datebase (used to store chunks including metadata)

Attached is what my ingest.py looks like - please evaluate how best to proceed with querying semantically relevant chucks, embedding and storeing chucks for retrieval.

Create a separate class called generator.py to handle those functions.

Guidance:

* Embed all chucks using the Sentence Transformer module using the: all-MiniLM-L6-v2 embedding model
* All embedded chucks should be stored using ChromaDB along with all the metadata
* The retrieval function should accept a query string and returns the top-k most relevant chucks along with its source information. k, should be a variable I can adjust that will return the chucks that match that carteria"

Expected Output: I expect Claude to produce a generator.py file with all the necessary functionality I need to interface with the generation and inference portion of this applications. 

Testing and Validation:
I will test and validate two to three cases outlined in "Evaluation Plan" to ensure that I can retrieve the expected response and/or chuck that is most semantically relevant to answering a students (end-users) question.


**Milestone 5 — Generation and interface:**

Prompt: "In a production RAG Pipeline, how would I extend off of the generator.py class to in turn - create a user interface with Gradio (python package) that allow an end user (student) to ask a varies questions of an LLM that will then retrieve semantically relevant chucks for generating a response. 

Attached is ingest.py while handles the ingestion and chucking phase of the RAG pipeline. 

generator.py that by handles the embedding and vector store for the chucks in the RAG pipeline. 

Build app.py that will serve the frontend to the end-user (student) how will ask questions to this agent to receive grounded responses using the context provided by generator.py

rules:

* outputs generated should also include the source or citation in the response"

Expected Output: I expect Claude to build upon ingest.py and generator.py to create a frontend U.I for students (end-users) to interface with. 
