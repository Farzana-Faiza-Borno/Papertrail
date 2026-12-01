# Design

## Architecture (layers)
```
Browser / API client
        │
   FastAPI routes (app/main.py)           ← HTTP + validation (Pydantic)
        │
   Services (app/services.py)             ← business rules
        │            │
 Repositories     EventBus ──► Observers ──► Notifier (Factory) ──► EmailAdapter / InApp
 (app/repositories.py)
        │
     SQLite
```
Services receive repositories and the bus through their constructors (dependency injection), which is what
makes mocking easy.

## UML class diagram
Paste into any Mermaid renderer (GitHub renders it automatically) and export an image for your report.

```mermaid
classDiagram
    class Paper {
        +int id
        +str title
        +str venue
        +int year
        +list~str~ authors
        +PaperStatus status
    }
    class Deadline { +int id +int paper_id +str label +date due_date }
    class Task { +int id +int paper_id +str title +str assignee +bool done }
    class ReviewComment { +int id +int paper_id +str reviewer +str comment +bool addressed }
    class PaperStatus { <<enumeration>> IDEA DRAFTING SUBMITTED UNDER_REVIEW REVISION ACCEPTED REJECTED }

    class PaperService { +create_paper() +change_status() +list_papers() }
    class DeadlineService { +add_deadline() +upcoming() +send_reminders() }
    class TaskService { +add_task() +complete_task() +progress() }
    class ReviewService { +add_comment() +mark_addressed() +unaddressed_count() }

    class PaperRepository
    class DeadlineRepository
    class TaskRepository
    class ReviewRepository

    class EventBus { +subscribe() +unsubscribe() +publish() }
    class Observer { <<interface>> +update(event) }
    class NotificationObserver { +update(event) }
    class Notifier { <<interface>> +send() }
    class InAppNotifier
    class EmailNotifier
    class EmailAdapter { +send_mail() }
    class NotifierFactory { +create(kind) }

    class CitationFormatter { <<interface>> +format(paper) }
    class IEEEFormatter
    class APAFormatter
    class CitationExporter { +export(paper) +set_formatter() }

    class ResearchArea { +int id +str name +str description +list~str~ keywords }
    class Literature { +int id +str title +str topic +int year +str pub_type +str works +str results +str limitations +float relevance +str verdict }
    class LiteratureService { +create_area() +analyze_pdf() +ranked() }
    class PdfTextReader { +read(bytes) }
    class InfoExtractor { <<interface>> +extract(sections) }
    class HeuristicExtractor
    class LLMExtractor
    class RelevanceScorer { +score(area, text) }
    class AreaRepository
    class LiteratureRepository

    ResearchArea "1" o-- "*" Literature
    LiteratureService --> PdfTextReader
    LiteratureService --> InfoExtractor
    LiteratureService --> RelevanceScorer
    LiteratureService --> AreaRepository
    LiteratureService --> LiteratureRepository
    InfoExtractor <|.. HeuristicExtractor
    InfoExtractor <|.. LLMExtractor

    class Conference { +int id +str name +str url +date abstract_deadline +date paper_deadline +date event_date +bool interested }
    class ConferenceService { +add_conference() +list_conferences() +due_items() }
    class ConferenceRepository
    class DueItem { +str kind +str title +str label +date due_date +int days_left +to_event() }
    class ReminderService { +due_soon() +run() }
    class ReminderLog { +already_sent() +mark_sent() }
    class ReviewParser { +parse_reviews(text) }
    class DocumentReader { +read_document_text() }

    ConferenceService --> ConferenceRepository
    ReminderService --> DeadlineService
    ReminderService --> ConferenceService
    ReminderService --> EventBus : publishes
    ReminderService --> ReminderLog
    ReminderService ..> DueItem
    ReviewService ..> ReviewParser
    DocumentReader ..> PdfTextReader

    Paper --> PaperStatus
    Paper "1" o-- "*" Deadline
    Paper "1" o-- "*" Task
    Paper "1" o-- "*" ReviewComment

    PaperService --> PaperRepository
    DeadlineService --> DeadlineRepository
    TaskService --> TaskRepository
    ReviewService --> ReviewRepository
    PaperService --> EventBus
    DeadlineService --> EventBus
    ReviewService --> EventBus

    EventBus o-- Observer
    Observer <|.. NotificationObserver
    NotificationObserver --> Notifier
    Notifier <|.. InAppNotifier
    Notifier <|.. EmailNotifier
    EmailNotifier --> EmailAdapter
    NotifierFactory ..> Notifier : creates

    CitationFormatter <|.. IEEEFormatter
    CitationFormatter <|.. APAFormatter
    CitationExporter --> CitationFormatter
```

## Design patterns: problem, solution, rejected alternative
| Pattern | Problem it solves | Rejected alternative and why |
|---------|-------------------|------------------------------|
| **Observer** (behavioral) | Status changes, reviews and deadlines must trigger notifications without services knowing about email/in-app code. | Services calling the notifier directly: every new reaction (e.g. Slack) would require editing the service; tight coupling and harder tests. |
| **Strategy** (behavioral) | Citation format must be swappable (IEEE, APA, later MLA). | `if style == "ieee" … elif …` block: violates open/closed; each new style edits tested code. |
| **Factory** (creational) | Callers need a notifier by name without knowing constructors. | Creating `EmailNotifier()` everywhere: configuration duplicated, harder to change. |
| **Adapter** (structural) | `smtplib` is an awkward external API and can't run in tests. | Calling smtplib inside `EmailNotifier`: untestable without a real mail server. |
| **Strategy** (2nd use) | Paper info can be extracted by free rules now or by an AI later. | One function with a mode flag and if/else: every new method edits the pipeline. |
| **Adapter** (2nd use) | The pypdf API must be isolated so PDF reading can be mocked. | Calling pypdf inside the service: tests would need real PDFs. |
| **Observer** (reused) | The background reminders publish the same `DEADLINE_NEAR` event for papers and conferences; the existing notification observer reacts with no change. | A separate reminder-sending code path: duplicates notification logic. |
| **Repository** (structural/architectural) | Keep SQL in one place so services stay pure and mockable. | SQL inside services: logic and storage mixed; tests need a database. |

Categories covered: **creational** (Factory), **structural** (Adapter, Repository), **behavioral** (Observer, Strategy).

## Data model (SQLite)
`papers(id, title, venue, year, authors[JSON], status)` ·
`deadlines(id, paper_id→papers, label, due_date)` ·
`tasks(id, paper_id→papers, title, assignee, done)` ·
`reviews(id, paper_id→papers, reviewer, comment, addressed)` ·
`conferences(id, name, url, abstract_deadline, paper_deadline, event_date, interested)` ·
`reminder_log(key, sent_on)` ·
`research_areas(id, name, description, keywords[JSON])` ·
`literature(id, area_id→research_areas, title, topic, year, pub_type, works, results, limitations, relevance, verdict, matched_keywords[JSON], source_filename)`
