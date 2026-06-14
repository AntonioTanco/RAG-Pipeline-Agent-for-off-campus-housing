# The Unofficial Guide — Project 1

> **How to use this template:**
> Complete each section *after* you've built and tested the corresponding part of your system.
> Do not write placeholder text — if a section isn't done yet, leave it blank and come back.
> Every section below is required for submission. One-liners will not receive full credit.

---

## Domain

<!-- What topic or category of knowledge does your system cover?
     Why is this knowledge valuable, and why is it hard to find through official channels?
     Example: "Student reviews of CS professors at [university] — useful because official
     course descriptions don't reflect teaching style, exam difficulty, or workload." -->

For my domain, I'm focusing on off-campus housing for the Rose Hill Fordham University Campus. The reason I choose this domain over others is because the all of the information pertaining to off-campus living is deeply nested.

While housing around the Rose Hill Campus is affordable no official documentation or knowledge bases made mention of any external resources students can leverage to actually find housing off-campus. The only document that made recommendations on neighborhoods students should seek or which realities student should contact was a student article.

---

## Document Sources

<!-- List every source you collected documents from.
     Be specific: include URLs, subreddit names, forum thread titles, or file names.
     Aim for variety — sources that together cover different subtopics or perspectives. -->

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

<!-- Describe your chunking approach with enough specificity that someone else could reproduce it.
     Include:
     - Chunk size (characters or tokens) and why that size fits your documents
     - Overlap size and why (or why not) you used overlap
     - Any preprocessing you did before chunking (e.g., stripping HTML, removing headers)
     - What your final chunk count was across all documents -->

**Chunk size:**

# Oversized chunk safeguard: split any chunk exceeding this word count
# into numbered parts (planning.md challenge #2/#3).
MAX_CHUNK_WORDS: int = 300

# Fallback chunking: ~200 words per chunk when no headings are found at all
FALLBACK_WORDS_PER_CHUNK: int = 200

This is defined by the constants located at the begining of ingest.py this was implemented to solve the challenges outlined in planning.md. The first implementation of ingest.py omitted The Fordham Ram's article completely which contained key information about the realities and neighborhoods Rose Hill students seeked to live in. 

**Overlap:**

No overlap is required in this implementation because the use of multi-part heading-based semantic chunking and oversized chunking safegaurds made for a very accurate pool of chunks that would have otherwise been larger had I gone with a fixed-chunking strategy.

NOTE: The original heading-base chucking strategy was improved later on with multi-part chunking for nested heading / subheading structures

**Why these choices fit your documents:**

These choices ultimately lead me down a path of optimization since through multiple iterations of ingest.py (v1: ingest.py, v2: new_ingest.py, v3: newer_ingest.py - found in git commit history) each were uncovering deficiencies such as: non-clean text, larger than normal chunks, skipping over heading / subheading structures, etc. 

**Final chunk count:**

My final chunk count after 3 rounds of optimization is: 42 Chunks. 

Here is a breakdown of what this looks like per document ingested:

```
[app] First run — ingesting and embedding documents …
[ingest]  Fordham Off-Campus Housing Guide – The Fordham Ram.html   3 chunks  (strategy: intro_part)
[ingest]  Information and Services for Rose Hill Commuters _ Fordham.html   2 chunks  (strategy: heading_section)
[ingest]  Off-Campus Shuttle Information _ Fordham.html        5 chunks  (strategy: heading_section)
[ingest]  Off-Campus Student Info for RH Commuters _ Fordham.html   1 chunks  (strategy: heading_section)
[ingest]  Rose Hill Campus Commuting Students Association _ Fordham.html   2 chunks  (strategy: heading_section)
[ingest]  Rose Hill Commuter Assistants _ Fordham.html         4 chunks  (strategy: heading_section)
[ingest]  Rose Hill Commuters Info - Leases and Landlords _ Fordham.html  14 chunks  (strategy: subheading_section)
[ingest]  Rose Hill Commuters Info - Neighborly Etiquette _ Fordham.html   3 chunks  (strategy: subheading_section)
[ingest]  Rose Hill Commuters Info - Off–Campus Housing Tips _ Fordham.html   7 chunks  (strategy: subheading_section)
[ingest]  Rose Hill Commuters Info - Renters' Insurance _ Fordham.html   1 chunks  (strategy: heading_section)

[ingest] ✓ 42 total chunks from 10 files
[generator] Loading embedding model: all-MiniLM-L6-v2 …
[generator] Encoding 42 chunks …
Batches: 100%|███████████████████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00,  4.27it/s]
[generator] ✓ Stored 42 chunks in ChromaDB (chroma_db/).
[app] ✓ Ready. 42 chunks indexed.
```
---

## Embedding Model

<!-- Name the embedding model you used and explain your choice.
     Then answer: if you were deploying this system for real users and cost wasn't a constraint,
     what tradeoffs would you weigh in choosing a different model?
     Consider: context length limits, multilingual support, accuracy on domain-specific text,
     latency, and local vs. API-hosted. -->

**Model used:**

The embedding model: all-MiniLM-L6-v2, is the model I choose to use for this project. It is something that is lightweight enough to serve the needs of this application without the complexity of standing-up infrastructure.

**Production tradeoff reflection:**

In production, the locally downloaded embedding model will likely struggle when the documents directory grows to serve more and more students questions. The overhead is placed on CPU compute and I/O read and write limits, which in turn degrades performance over time. 

Whereas, if the embedding model was served via a API-Hosted service you'd have the advantage of providing features you'd otherwise need to program yourself such as context length limits, multilingual support, etc. The production tradeoff would be managing the underlying infrastructure that serves this embedding model to your application as latency and security becomes an immediate concern. 

---

## Grounded Generation

<!-- Explain how your system enforces grounding — how does it prevent the LLM from answering
     beyond the retrieved documents?
     Describe both your system prompt (what instruction you gave the model) and any structural
     choices (e.g., how you formatted the context, whether you filtered low-relevance chunks).
     Do not just say "I told it to use the documents" — show the actual instruction or explain
     the mechanism. -->

**System prompt grounding instruction:**

```
You are a knowledgeable and friendly assistant for Fordham University students \
seeking information about off-campus housing and university commuter resources \
at the Rose Hill campus.

Rules you must follow:
1. Answer using ONLY the numbered context chunks provided — do not fabricate \
   facts or draw on outside knowledge.
2. If the answer is not in the context, say so clearly and suggest the student \
   contact the Commuter Student Services office at Fordham.
3. Keep your answer concise and well-organised (short paragraphs preferred).
4. At the end of every response, include a "**Sources**" section that lists \
   the URL and section for each context chunk you actually used. \
   Format each line as:  • <heading> > <subheading> — <url>
5. Never repeat the same source twice in the Sources section.

```

**How source attribution is surfaced in the response:**

---

## Evaluation Report

<!-- Run your 5 test questions from planning.md through your system and record the results.
     Be honest — a partially accurate or inaccurate result that you explain well is more
     valuable than a suspiciously perfect result. -->

| # | Question | Expected answer | System response (summarized) | Retrieval quality | Response accuracy |
|---|----------|-----------------|------------------------------|-------------------|-------------------|
| 1 | "What methods of transportation can I use to get around campus?" | Fordham university offers a shuttle bus that is free of charge. | The university offers a neighborhood shuttle service to transport students and staff to and from the Rose Hill campus. This service is free of charge and operates 7 days a week between 8 p.m. and 5 a.m. during the Fall and Spring Semesters. | Relevant | Accurate |
| 2 | "What responsibilities would I assume when signing a lease?" | Living off campus means you become responsible for playing bills monthly, cooking and cleaning and living in a neighborhood with both students and families. | When signing a lease, you would assume various responsibilities. According to the lease agreement, you are bound by the lease until it expires, and you are required to pay rent monthly. You are also responsible for taking care of the rental unit and may be liable for any damages. Additionally, you should be aware of the terms and conditions outlined in the lease, including those related to pets, guests, and noise levels. | Relevant | Accurate |
| 3 | "What neighborhoods do students look for housing in" | Students usually seek to live in the Belmont neighborhood. | Fordham students looking for off-campus housing often consider the Belmont neighborhood, which is south of the Rose Hill campus. The neighborhood boundaries are Webster Avenue in the west and the Bronx Zoo to the east, and Belmont stretches south all the way to 180th Street. | Relevant | Accurate |
| 4 | "Are there any services that help students who commute to class" | Yes, Fordham university offers services via the Commuters Services Office. | es, there are services available to help students who commute to class at Fordham University's Rose Hill campus. The Commuter Student Services office, located in the Office for Student Involvement in McShane Center, Room 204, provides services specifically for commuters throughout the year. | Relevant | Accurate |
| 5 | "What is the average cost of rent for a student living off-campus" | The average cost of rent for a student living off campus depends on the area but typically average rents are $1200 in the Belmont area. | The average cost of rent for a Fordham University student living off-campus is between $900-$1,200 per month. | Relevant | Accurate |

**Retrieval quality:** Relevant / Partially relevant / Off-target  
**Response accuracy:** Accurate / Partially accurate / Inaccurate

---

## Failure Case Analysis

<!-- Identify at least one question where retrieval or generation did not work as expected.
     Write a specific explanation of *why* it failed, tied to a part of the pipeline.

     "The answer was wrong" is not an explanation.

     "The relevant information was split across a chunk boundary, so retrieval returned
     only half the context — the model didn't have enough to answer correctly" is an explanation.

     "The embedding model treated the professor's nickname as out-of-vocabulary and returned
     results from an unrelated review" is an explanation. -->

**Question that failed:**

What neighborhoods do students look for housing in?

Reason: The first implementation completely omitted results from the Fordham Ram's staff written article which contained the relevant information needed to answer this question.

**What the system returned:**

The system pointed the student to contact the ommuter Student Services office at Fordham University as a failback that is defined by Rule #2 of the system prompt in generator.py

**Root cause (tied to a specific pipeline stage):**

The root cause was tied to the ingestion phase of the RAG Pipeline. The first implementation before any of my optimization commits were made completely omitted these results.

**What you would change to fix it:**

I did apply the fix in a later commits but essentially I asked Claude + PiecesOS why was this document in particular was being omitted completely and attached both the .html and ingest.py files for context.

Claude helped me identified that the iter_content() function located in ingest.py who's responsibility is to walk the documents to figure out the depth of the HTML tags was not compatible with the Fordham Ram's .html doc because it was a wordpress website with a complete different structure entirely. 

---

## Spec Reflection

<!-- Reflect on how planning.md shaped your implementation.
     Answer both questions with at least 2–3 sentences each. -->

**One way the spec helped you during implementation:**

My spec (planning.md) gave me a great baseline to build upon which lead to the initial creation of: ingest.py, generator.py and app.py. The initial chunking strategy needed some fine-tuning as my first implementation only returned 10 chunks. This caused very poor retrieval quality which only answered 3 out of the 5 questions outlined in planning.md.

**One way your implementation diverged from the spec, and why:**

My implementation diverged from my original plans to just do heading-base chunking. The coursework suggests to use a fixed chunking strategy which I strayed away from once I recongized a pattern between heading / subheading structures for most of the documents.

While the heading-based chunking strategy resulted in a more advance implementation to account for differences in boiler-plate code (nav bar, heading, footers, etc) and heading / subheading structures, it allowed for at the end a very accurate pool of chunks that can be pulled from in the retrieval / generation phases of the RAG pipeline.

---

## AI Usage

<!-- Describe at least 2 specific instances where you used an AI tool during this project.
     For each: what did you give the AI as input, what did it produce, and what did you
     change, override, or direct differently?

     "I used Claude to help me code" is not sufficient.
     "I gave Claude my Chunking Strategy section from planning.md and asked it to implement
     chunk_text(). It returned a function using a fixed character split. I overrode the
     chunk size from 500 to 200 because my documents are short reviews, not long guides." -->

**Instance 1**

AI TOOL Usage: Claude (CodePath's Student Account), Pieces OS (https://docs.pieces.app/products/core-dependencies/pieces-os)

The first instance of using AI outside of producing my initial code: ingest.py, generator.py and app.py was trying to fix why one of my documents (The Fordham Ram) was completely omitted and not ingested for chunking.

*What I gave the AI:*

```
I have three issues with the responses I'm getting from this agent.

1. it hasn't ingested any chunks from the Fordham Ram's off-campus housing guide, which is an important document for context because it is the only one that includes which neighborhoods and or realities students are contacting for finding off-campus student housing.

2. Here is a sample chuck I got from running process_all("documents")


 {'metadata': {'chunk_type': 'heading_section',
               'file_name': 'Rose Hill Commuters Info - Leases and Landlords _ '
                            'Fordham.html',
               'heading': 'Rose Hill Commuters Info - Leases and Landlords',
               'source_url': 'https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/leases-and-landlords/',
               'url': 'https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/leases-and-landlords/'},
  'text': 'Rose Hill Commuters Info - Leases and Landlords\n'
          '\n'
          'The written rental agreement specifies all the terms of the '
          'agreement between you and the landlord. For example, it states the '
          'rent, the length of time between rent payments, and the landlord’s '
          'and your obligations. It may also contain clauses on pets, late '
          'fees, and length of notice.\n'
          'The length of time between rent payments is important. It '
          'determines the amount of advance notice that the landlord must give '
          'you before raising the rent, changing other terms of the tenancy, '
          'or lawfully ending the rental agreement. The length of time between '
          'rent payments also determines how much advance notice you must give '
          'to the landlord before you move out of the rental unit.\n'
          '1. Things to Remember\n'
          'A lease states the total number of months that the lease will be in '
          'effect.\n'
          'Most leases are in writing, although oral leases are legal. If the '
          'lease is for more than one year, it must be in writing.\n'
          'It is important to understand that even though the lease requires '
          'the rent to be paid monthly, you are bound by the lease until it '
          'expires.\n'
          'If you have a lease, the landlord cannot raise your rent while the '
          'lease is in effect, unless the lease expressly allows rent '
          'increases.\n'
          'The landlord usually cannot evict you during the period of the '
          'lease, except for reasons such as your damaging the property or '
          'failing to pay rent; however, check for any specific conditions in '
          'the document that may be listed as grounds for eviction.\n'
          'Even if the lease allows rent increases, the lease should specify a '
          'limit on how much and how often the rent can be raised.\n'
          'The disadvantage of a lease is that if you need to move, a lease '
          'may be difficult for you to break, especially if another tenant '
          'cannot be found to take over your lease.\n'
          'Before signing a lease, you may want to talk with a campus '
          'official, attorney, legal aid organization, or housing clinic to '
          'make sure that you understand all of the lease’s terms, your '
          'obligations, and any risks that you may face.\n'
          'There is no “standard rental agreement” or “standard lease.” '
          'Therefore, you must carefully read and understand the entire '
          'document before you sign it.\n'
          'The written rental agreement or lease should contain all of the '
          'promises that the landlord or the landlord’s agent has made to you, '
          'and should not contain anything that contradicts what the landlord '
          'or the agent told you.\n'
          'If the lease or rental agreement refers to another document, such '
          'as “tenant rules and regulations,” make sure you read a copy of it '
          'before you sign the written agreement.\n'
          'Don’t feel rushed into signing.\n'
          'It is important to obtain the signatures of all tenants involved so '
          'that your friends are just as legally bound as you.\n'
          '2. Key Items The written rental agreement or lease should contain '
          'key items, such as the following:\n'
          'The names of the landlord and the tenant\n'
          'The address of the rental unit\n'
          'The amount of the rent\n'
          'When the rent is due, to whom it is to be paid, and where it is to '
          'be paid\n'
          'The amount and purpose of the security deposit\n'
          'The amount of any late charge or returned check fee\n'
          'Whether pets are allowed\n'
          'The length of time guests are allowed to stay in the rental unit '
          'without additional charges\n'
          'The number of people allowed to live in the rental unit\n'
          'Whether attorney’s fees can be collected from the losing party in '
          'the event of a lawsuit between you and the landlord\n'
          'Who is responsible for paying utilities (gas, electric, water, and '
          'trash collection)\n'
          'Who is responsible for taking care of the yard (if there is one)\n'
          'Any promises by the landlord to make repairs, including the date by '
          'which the repairs will be completed\n'
          'The name and address of the authorized manager of the rental '
          'property and an owner (or an agent of the owner) who is authorized '
          'to receive legal notices for the owner. This information can be '
          'posted conspicuously in the building instead of being disclosed in '
          'the rental agreement or lease\n'
          'Whether you can sublet the rental unit\n'
          'The conditions under which the landlord can inspect the unit\n'
          'Whether you must park your car in a certain place\n'
          '1. Rental Application Before renting to you, most landlords will '
          'ask you to fill out a written rental application form. The rental '
          'application is like an application for a job or a credit card. The '
          'landlord may ask you what kind of job you have, your monthly '
          'income, and other information that shows your ability to pay the '
          'rent.\n'
          'A rental application usually asks for the following information:\n'
          'Names, addresses, and telephone numbers of your current and past '
          'employers\n'
          'Names, addresses, and telephone numbers of your current and past '
          'landlords\n'
          'Names, addresses, and telephone numbers of people who can give you '
          'a personal reference\n'
          'Your social security number\n'
          '2. Credit Checks The landlord or the landlord’s agent will probably '
          'use your rental application to check your credit history and past '
          'landlord-tenant relations. The landlord may obtain your credit '
          'report to help him or her decide whether to rent to you. If the '
          'landlord obtains your credit report, the landlord must give you a '
          'copy of the report if you request it.\n'
          '3. Application Screening Fee When you submit a rental application, '
          'the landlord may charge you an application screening fee. Legally, '
          'this fee cannot be more than the landlord’s actual out-of-pocket '
          'costs, and can never be more than $30. The landlord must give you a '
          'receipt that itemizes his or her out-of-pocket expenses in '
          'obtaining and processing the information about you. The landlord '
          'must return to you any unused portion of the fee.\n'
          '4. What is Unlawful Discrimination? It is unlawful for a landlord '
          'to refuse to rent to a tenant or to engage in any other type of '
          'discrimination on the basis of group characteristics specified by '
          'law (such as race or religion) that are not closely related to the '
          'business needs of the landlord. Under California law, it is '
          'unlawful for a landlord, managing agent, real estate broker, or '
          'salesperson to discriminate against a person because of the '
          'person’s race, color, religion, sex, marital status, national '
          'origin, ancestry, familial status, or disability. California law '
          'also prohibits discrimination because of a person’s mental or '
          'physical disability, or because of personal characteristics, such '
          'as a person’s physical appearance or sexual orientation, that are '
          'unrelated to the responsibilities of a tenant.\n'
          '5. Limited Exceptions for Single Rooms & Roommates If the owner of '
          'an owner-occupied, single-family home rents out a single room in '
          'the home to a roomer or a boarder, and there are no other roomers '
          'or boarders living in the household, the owner is not subject to '
          'the restrictions listed under unlawful discrimination. However, the '
          'owner cannot make oral or written statements, or use notices or '
          'advertisements that indicate any preference, limitation, or '
          'discrimination based on race, color, religion, sex, marital status, '
          'national origin, ancestry, familial status, or disability.\n'
          'A person in a single-family dwelling who advertises for a roommate '
          'may express a preference on the basis of gender if the roommate '
          'will share living areas (such as the kitchen, living room, or '
          'bathroom).\n'
          'The landlord may ask you about the number of people who will be '
          'living in the rental unit. However, the practical rule is this: a '
          'landlord can establish reasonable standards for the number of '
          'people per square foot in a rental unit.\n'
          '6. Landlord’s & Tenant’s Duty of Good Faith & Fair Dealing Every '
          'rental agreement and lease requires that the landlord and tenant '
          'deal with each other fairly and in good faith; in other words, you '
          'and the landlord must be honest and reasonable with each other. '
          'This duty of good faith and fair dealing is implied by law in every '
          'rental agreement and every lease, even if it is not expressly '
          'stated.\n'
          '7. How Much Money Can the Landlord Require as Security Deposit? For '
          'rental of an unfurnished rental unit, a landlord may require a '
          'maximum of two month’s rent as a security deposit. For a furnished '
          'rental unit, a landlord may require a maximum of three month’s '
          'rent. The landlord can require the tenant to pay this amount in '
          'addition to the first month’s rent. If the tenant has a lease of '
          'six months or longer the landlord may charge a security deposit of '
          'up to six months’ rent. (If the tenant has a waterbed or has a '
          'lease of six months or longer, the landlord legally may require a '
          'larger deposit. If the tenant has a waterbed, the landlord may '
          'charge an additional deposit equal to one-half month’s rent along '
          'with a reasonable fee to cover administration costs.)\n'
          '8. Pets Before signing a lease, make sure you talk with your '
          'landlord about their pet policy. It is also a good idea to ask '
          'whether an additional security deposit is required for pets.\n'
          "9. Renter's Insurance Renter’s insurance protects tenants against "
          'property losses, such as losses from theft or fire. It also '
          'protects tenants against liability (legal responsibility) for many '
          'claims or lawsuits filed by the landlord or others, alleging that '
          'the tenant has negligently (carelessly) injured another person or '
          'damaged the person’s property.\n'
          'Why You Should Consider It Carelessly causing a fire that destroys '
          'the rental unit or another tenant’s property is just one example of '
          'negligence for which you could be held legally responsible. You '
          'could be required to pay for the losses that the landlord or '
          'another tenant suffers. Renter’s insurance would pay the other '
          'party on your behalf for some or all of these losses. Your landlord '
          'probably has insurance that covers the rental unit or dwelling, but '
          'you shouldn’t assume that the landlord’s insurance would protect '
          'you. If the landlord’s insurance company pays the landlord for a '
          'loss that you cause, the insurance company may then sue you to '
          'recover what it has paid the landlord. (If you use a waterbed, the '
          'landlord can require you to have a waterbed insurance policy to '
          'cover possible property damage.) Make sure that you check with your '
          'parents to find out if you are covered under their homeowners’ '
          'insurance and what the policy covers if something happens in your '
          'rental unit.\n'
          'Adapted from Santa Clara University.'},


as you can see this chuck is way too large and adds way too much noise when it comes to generating a grounded response. It also features a nested heading and subheading structure which should be chucked accordingly in parts. 

Please evaluate this and make suggestions on how we can handle this case where a heading is followed by a subheading and some context to ensure we are preserving what is important in these chunks. 

1. Lastly, I still notice there are \n still present in all the chunks - we need to remove this

```

*What it produced:*

```
SUMMARIZED

Bug 1 — Fordham Ram 0 chunks: The [class*="sidebar"] selector in RAM_BOILERPLATE_SELECTORS matched sno-story-sidebar-mode-single on the div wrapping the entire article (line 831 of the HTML). Removing that div deleted all content before the walker even ran. Fixed by replacing the broad substring match with precise selectors (.sidebar, #sidebar, [id="sno-aside"]). Also added #sno-story-body-content and #sno-main-content to CONTENT_SELECTORS so the Ram article is targeted directly.

Bug 2 — Oversized chunks: _split_oversized() now runs on every chunk after _heading_chunk. Any chunk over MAX_CHUNK_WORDS = 300 is split into numbered parts (e.g. "Leases and Landlords (Part 1)", "(Part 2)", etc.), each carrying the parent heading in metadata.

Bug 3 — \n in chunk text: clean_text() now converts \n and \r to spaces before collapsing whitespace. The _flush() join was also changed from "\n".join(...) to " ".join(...), and the heading prefix uses [Heading] body text instead of Heading\n\nbody.

```

*What I changed or overrode:*

I had to modify both generator.py and app.py to ensure the modules were imported correctly since every iteration of ingest.py was introduced as a new file in the project, hence the reason why: old_ingest.py, new_ingest.py and newer_ingest.py in git commits

**Instance 2**

AI TOOL Usage: Claude (CodePath's Student Account), Pieces OS (https://docs.pieces.app/products/core-dependencies/pieces-os)

The second instance of my using A.I was modifying the metadata object defined by ingest.py and modifying the system prompt in generator.py to include the correct citations for sources broken up into multiple parts by heading / subheadings.

*What I gave the AI:*

```
{'metadata': {'chunk_type': 'heading_section',
               'file_name': 'Rose Hill Commuters Info - Leases and Landlords _ '
                            'Fordham.html',
               'heading': 'Rose Hill Commuters Info - Leases and Landlords',
               'source_url': 'https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/leases-and-landlords/',
               'url': 'https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/leases-and-landlords/'},
  'text': 'Rose Hill Commuters Info - Leases and Landlords\n'
          '\n'
          'The written rental agreement specifies all the terms of the '
          'agreement between you and the landlord. For example, it states the '
          'rent, the length of time between rent payments, and the landlord’s '
          'and your obligations. It may also contain clauses on pets, late '
          'fees, and length of notice.\n'
          'The length of time between rent payments is important. It '
          'determines the amount of advance notice that the landlord must give '
          'you before raising the rent, changing other terms of the tenancy, '
          'or lawfully ending the rental agreement. The length of time between '
          'rent payments also determines how much advance notice you must give '
          'to the landlord before you move out of the rental unit.\n'
          '1. Things to Remember\n'
          'A lease states the total number of months that the lease will be in '
          'effect.\n'
          'Most leases are in writing, although oral leases are legal. If the '
          'lease is for more than one year, it must be in writing.\n'
          'It is important to understand that even though the lease requires '
          'the rent to be paid monthly, you are bound by the lease until it '
          'expires.\n'
          'If you have a lease, the landlord cannot raise your rent while the '
          'lease is in effect, unless the lease expressly allows rent '
          'increases.\n'
          'The landlord usually cannot evict you during the period of the '
          'lease, except for reasons such as your damaging the property or '
          'failing to pay rent; however, check for any specific conditions in '
          'the document that may be listed as grounds for eviction.\n'
          'Even if the lease allows rent increases, the lease should specify a '
          'limit on how much and how often the rent can be raised.\n'
          'The disadvantage of a lease is that if you need to move, a lease '
          'may be difficult for you to break, especially if another tenant '
          'cannot be found to take over your lease.\n'
          'Before signing a lease, you may want to talk with a campus '
          'official, attorney, legal aid organization, or housing clinic to '
          'make sure that you understand all of the lease’s terms, your '
          'obligations, and any risks that you may face.\n'
          'There is no “standard rental agreement” or “standard lease.” '
          'Therefore, you must carefully read and understand the entire '
          'document before you sign it.\n'
          'The written rental agreement or lease should contain all of the '
          'promises that the landlord or the landlord’s agent has made to you, '
          'and should not contain anything that contradicts what the landlord '
          'or the agent told you.\n'
          'If the lease or rental agreement refers to another document, such '
          'as “tenant rules and regulations,” make sure you read a copy of it '
          'before you sign the written agreement.\n'
          'Don’t feel rushed into signing.\n'
          'It is important to obtain the signatures of all tenants involved so '
          'that your friends are just as legally bound as you.\n'
          '2. Key Items The written rental agreement or lease should contain '
          'key items, such as the following:\n'
          'The names of the landlord and the tenant\n'
          'The address of the rental unit\n'
          'The amount of the rent\n'
          'When the rent is due, to whom it is to be paid, and where it is to '
          'be paid\n'
          'The amount and purpose of the security deposit\n'
          'The amount of any late charge or returned check fee\n'
          'Whether pets are allowed\n'
          'The length of time guests are allowed to stay in the rental unit '
          'without additional charges\n'
          'The number of people allowed to live in the rental unit\n'
          'Whether attorney’s fees can be collected from the losing party in '
          'the event of a lawsuit between you and the landlord\n'
          'Who is responsible for paying utilities (gas, electric, water, and '
          'trash collection)\n'
          'Who is responsible for taking care of the yard (if there is one)\n'
          'Any promises by the landlord to make repairs, including the date by '
          'which the repairs will be completed\n'
          'The name and address of the authorized manager of the rental '
          'property and an owner (or an agent of the owner) who is authorized '
          'to receive legal notices for the owner. This information can be '
          'posted conspicuously in the building instead of being disclosed in '
          'the rental agreement or lease\n'
          'Whether you can sublet the rental unit\n'
          'The conditions under which the landlord can inspect the unit\n'
          'Whether you must park your car in a certain place\n'
          '1. Rental Application Before renting to you, most landlords will '
          'ask you to fill out a written rental application form. The rental '
          'application is like an application for a job or a credit card. The '
          'landlord may ask you what kind of job you have, your monthly '
          'income, and other information that shows your ability to pay the '
          'rent.\n'
          'A rental application usually asks for the following information:\n'
          'Names, addresses, and telephone numbers of your current and past '
          'employers\n'
          'Names, addresses, and telephone numbers of your current and past '
          'landlords\n'
          'Names, addresses, and telephone numbers of people who can give you '
          'a personal reference\n'
          'Your social security number\n'
          '2. Credit Checks The landlord or the landlord’s agent will probably '
          'use your rental application to check your credit history and past '
          'landlord-tenant relations. The landlord may obtain your credit '
          'report to help him or her decide whether to rent to you. If the '
          'landlord obtains your credit report, the landlord must give you a '
          'copy of the report if you request it.\n'
          '3. Application Screening Fee When you submit a rental application, '
          'the landlord may charge you an application screening fee. Legally, '
          'this fee cannot be more than the landlord’s actual out-of-pocket '
          'costs, and can never be more than $30. The landlord must give you a '
          'receipt that itemizes his or her out-of-pocket expenses in '
          'obtaining and processing the information about you. The landlord '
          'must return to you any unused portion of the fee.\n'
          '4. What is Unlawful Discrimination? It is unlawful for a landlord '
          'to refuse to rent to a tenant or to engage in any other type of '
          'discrimination on the basis of group characteristics specified by '
          'law (such as race or religion) that are not closely related to the '
          'business needs of the landlord. Under California law, it is '
          'unlawful for a landlord, managing agent, real estate broker, or '
          'salesperson to discriminate against a person because of the '
          'person’s race, color, religion, sex, marital status, national '
          'origin, ancestry, familial status, or disability. California law '
          'also prohibits discrimination because of a person’s mental or '
          'physical disability, or because of personal characteristics, such '
          'as a person’s physical appearance or sexual orientation, that are '
          'unrelated to the responsibilities of a tenant.\n'
          '5. Limited Exceptions for Single Rooms & Roommates If the owner of '
          'an owner-occupied, single-family home rents out a single room in '
          'the home to a roomer or a boarder, and there are no other roomers '
          'or boarders living in the household, the owner is not subject to '
          'the restrictions listed under unlawful discrimination. However, the '
          'owner cannot make oral or written statements, or use notices or '
          'advertisements that indicate any preference, limitation, or '
          'discrimination based on race, color, religion, sex, marital status, '
          'national origin, ancestry, familial status, or disability.\n'
          'A person in a single-family dwelling who advertises for a roommate '
          'may express a preference on the basis of gender if the roommate '
          'will share living areas (such as the kitchen, living room, or '
          'bathroom).\n'
          'The landlord may ask you about the number of people who will be '
          'living in the rental unit. However, the practical rule is this: a '
          'landlord can establish reasonable standards for the number of '
          'people per square foot in a rental unit.\n'
          '6. Landlord’s & Tenant’s Duty of Good Faith & Fair Dealing Every '
          'rental agreement and lease requires that the landlord and tenant '
          'deal with each other fairly and in good faith; in other words, you '
          'and the landlord must be honest and reasonable with each other. '
          'This duty of good faith and fair dealing is implied by law in every '
          'rental agreement and every lease, even if it is not expressly '
          'stated.\n'
          '7. How Much Money Can the Landlord Require as Security Deposit? For '
          'rental of an unfurnished rental unit, a landlord may require a '
          'maximum of two month’s rent as a security deposit. For a furnished '
          'rental unit, a landlord may require a maximum of three month’s '
          'rent. The landlord can require the tenant to pay this amount in '
          'addition to the first month’s rent. If the tenant has a lease of '
          'six months or longer the landlord may charge a security deposit of '
          'up to six months’ rent. (If the tenant has a waterbed or has a '
          'lease of six months or longer, the landlord legally may require a '
          'larger deposit. If the tenant has a waterbed, the landlord may '
          'charge an additional deposit equal to one-half month’s rent along '
          'with a reasonable fee to cover administration costs.)\n'
          '8. Pets Before signing a lease, make sure you talk with your '
          'landlord about their pet policy. It is also a good idea to ask '
          'whether an additional security deposit is required for pets.\n'
          "9. Renter's Insurance Renter’s insurance protects tenants against "
          'property losses, such as losses from theft or fire. It also '
          'protects tenants against liability (legal responsibility) for many '
          'claims or lawsuits filed by the landlord or others, alleging that '
          'the tenant has negligently (carelessly) injured another person or '
          'damaged the person’s property.\n'
          'Why You Should Consider It Carelessly causing a fire that destroys '
          'the rental unit or another tenant’s property is just one example of '
          'negligence for which you could be held legally responsible. You '
          'could be required to pay for the losses that the landlord or '
          'another tenant suffers. Renter’s insurance would pay the other '
          'party on your behalf for some or all of these losses. Your landlord '
          'probably has insurance that covers the rental unit or dwelling, but '
          'you shouldn’t assume that the landlord’s insurance would protect '
          'you. If the landlord’s insurance company pays the landlord for a '
          'loss that you cause, the insurance company may then sue you to '
          'recover what it has paid the landlord. (If you use a waterbed, the '
          'landlord can require you to have a waterbed insurance policy to '
          'cover possible property damage.) Make sure that you check with your '
          'parents to find out if you are covered under their homeowners’ '
          'insurance and what the policy covers if something happens in your '
          'rental unit.\n'


Here is a sample chunk output produced by ingest.py - I still notice that \n is present in the output and the nested heading and subheading structure is still included.

Evaluate how we can take chunks like this one and divide them further, I've attached my most recent implementation of ingest.py.

Guidance:

* Include logic for handling nested heading / subheading structures in chunks by chucking at the subheading.
* If one chuck gets split into many other chunks include in the metadata its part number and total number of parts relating to the original document
* modify the metadata of the chuck to include: heading / subheading structure so we can preserve the over all context of the chunk without losing out on retrieval quality

```

*What it produced:*

```
SUMMARIZED

Now I have everything I need. The key findings from the HTML:

\n issue — The sample shown is from the old ingest.py. The new one already fixes it, but the Fordham Leases page has <span class="body-lead-font"> section markers that get silently dropped (not in HEADING_TAGS or BLOCK_ELEMENTS), so text from before and after them bleeds together with no boundary.

Subheadings are <p><strong>...</strong></p> — not <h2>/<h3> tags. The current walker treats them as regular prose, so they never trigger a new chunk. 1. Things to Remember, 2. Key Items etc. all collapse into one giant block.

<span class="body-lead-font"> (e.g. B. Leases, C. Before You Sign) are section-level markers that get recursed past and thrown away.

```

*What I changed or overrode:*

With the help of Claude I fixed my implementation of ingest.py as I didn't realize that what I believed were just heading / subheading structures were actually bolded paragraphs which checks out as to why my chunks kept including this in the text object of the chunk. 

This ulimately lead to my chunks being fixed and my metadata being populated correctly by heading / subheading including attributing parts / total parts to multi-part chunks stemming from one document. 