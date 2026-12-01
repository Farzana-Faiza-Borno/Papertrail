# PaperTrail - Simple Guide: Design Patterns, Testing and the New Tool

Keep it simple: for the viva you only need three things - **design patterns**, **tests**, and **one new tool**. Everything else in the project is extra.

## 0. Two things to confirm with your instructor (from the lab manual)
1. **Language.** The sessional labs used C++ and Google Test. The Lab 6 manual says the project may be "C++ or another approved language", and the Lab 2 sheet says "any programming language". PaperTrail is Python, so ask for approval in writing (a short message is enough). pytest plays the same role as GTest (table in section 2).
2. **What counts as "new".** Selenium and CI are listed in the marking scheme as sessional techniques, so they do not count as your new tool. Your new tool is **OpenAPI / Swagger** (it is on the lab sheet's list and was not practiced in the labs).

## 1. Design patterns (simple)
| Pattern | Category | Lab link | Where in PaperTrail |
|---------|----------|----------|---------------------|
| Strategy | Behavioral | Lab 4 | `app/citation.py` (IEEE / APA), `app/extractors.py` |
| Adapter | Structural | Lab 3 | `EmailAdapter` in `app/notifiers.py`, `PdfTextReader` in `app/pdf_reader.py` |
| Observer | Behavioral | Lab 3 group list | `app/events.py` + `NotificationObserver` |
| Factory (simple factory) | Creational | Lab 3 group list | `NotifierFactory` in `app/notifiers.py` |
Extra supporting idea (not a GoF pattern): Repository (`app/repositories.py`) keeps SQL in one place.
That is 4 patterns from 3 categories (lab needs 3 patterns from 2 categories).

### 1.1 Strategy (follows your Lab 4 ShippingStrategy)
* **Intent:** make algorithms interchangeable. **Problem:** the citation style must change (IEEE, APA, later MLA). **Normal way is poor:** one big `if style == "ieee" ... elif ...` that must be edited for every new style.
* **Structure:** `CitationFormatter` (interface) <- `IEEEFormatter`, `APAFormatter`; `CitationExporter` (context) holds one formatter. Same as Lab 4: ShippingStrategy <- FlatRate/PerItem, ShoppingCart.
```python
exporter = CitationExporter(IEEEFormatter())
print(exporter.export(paper))
exporter.set_formatter(APAFormatter())      # behaviour changes at run time, no if/else
print(exporter.export(paper))
```
* **Flow:** `export(paper)` -> calls `self.formatter.format(paper)` -> returns text.
* **Advantages:** open/closed (add MLA = new class), easy tests. **Limitation:** more small classes.
* **Real life:** payment methods, sorting options, shipping costs. **Rejected alternative:** if/else block.

### 1.2 Adapter (follows your Lab 3 Modern/Legacy printer)
* **Intent:** make an awkward interface fit the interface we want. **Problem:** our system expects `Notifier.send(recipient, subject, message)`, but sending email with `smtplib` needs a different sequence of calls.
* **Structure:** `Notifier` (interface) <- `EmailNotifier` -> `EmailAdapter` -> `smtplib`. (Lab 3: LegacyPrinter <- PrinterAdapter -> ModernPrinter.) The same idea is used for PDFs: `PdfTextReader` hides the `pypdf` library.
```python
EmailNotifier(EmailAdapter("mail.host", 25)).send("team", "Subject", "Body")
```
* **Flow:** `send` -> `adapter.send_mail` -> builds the message -> `smtplib.SMTP`.
* **Advantages:** the rest of the code never sees smtplib/pypdf; both can be mocked in tests. **Limitation:** one more layer.
* **Real life:** payment gateways, legacy systems, database drivers. **Rejected alternative:** calling smtplib directly inside the notifier (cannot be unit-tested without a mail server).

### 1.3 Observer
* **Intent:** when one object changes, others are told automatically. **Problem:** a status change, a new review or a deadline should create notifications, but `PaperService` should not know about notifications. **Normal way is poor:** the service calls the notifier directly; every new reaction (email, Slack) means editing the service.
* **Structure:** `EventBus` (subject) keeps a list of `Observer`s; `NotificationObserver` is one observer.
```python
class EventBus:
    def subscribe(self, observer): self._observers.append(observer)
    def publish(self, event):
        for observer in list(self._observers):
            observer.update(event)
```
* **Flow:** `PaperService.change_status` -> `bus.publish(Event(STATUS_CHANGED, ...))` -> `NotificationObserver.update` -> `InAppNotifier.send` -> shown on the home page. The background reminders reuse the same observer.
* **Advantages:** loose coupling, easy to add observers. **Limitation:** harder to trace the flow; order of observers is not guaranteed.
* **Real life:** GUI events, YouTube subscriptions, stock alerts.

### 1.4 Factory (simple factory)
`NotifierFactory.create("inapp")` or `("email")` returns the right `Notifier`, so callers never write `EmailNotifier(...)` themselves. Rejected alternative: creating notifier classes directly in many places. Honest note: this is the "simple factory" idiom, close to (but not exactly) the GoF Factory Method.

### 1.5 Code review checklist (from Lab 3)
Naming, SOLID, readability, object interaction, pattern correctness, reusability, exception handling, documentation, maintainability, efficiency. Mention which of these your code satisfies (for example: exception handling - `NotFoundError`, `ValidationError`, `InvalidTransitionError`).

## 2. Tests (simple)
### 2.1 GTest (Lab 5) vs pytest (this project)
| GTest | pytest |
|-------|--------|
| `TEST(Suite, Name) { ... }` | `def test_name(): ...` |
| `EXPECT_EQ(a, b)` | `assert a == b` |
| `ASSERT_EQ` (stops the test) | `assert` (stops the test at the first failure) |
| `EXPECT_TRUE / EXPECT_FALSE` | `assert x` / `assert not x` |
| `EXPECT_DOUBLE_EQ` | `assert x == pytest.approx(y)` |
| `EXPECT_THROW(f(), std::invalid_argument)` | `with pytest.raises(ValueError): f()` |
| `main()` with `RUN_ALL_TESTS()` | run `pytest` |
| test fixture class | `@pytest.fixture` |
| mocks (GMock) | `unittest.mock.Mock`, `patch` |

### 2.2 TDD in 3 steps (Red -> Green -> Refactor)
1. **Red:** write a test for something that does not exist yet; run it; it fails.
2. **Green:** write the smallest code that makes it pass.
3. **Refactor:** clean up while tests stay green.
Your Git history proves it: a commit `test: ...` comes before the commit `feat: ...`.

### 2.3 Normal, boundary and invalid cases (as in the Lab 5 task)
| Kind | Example from `tests/` |
|------|-----------------------|
| Normal | `IDEA -> DRAFTING` is allowed (`test_models.py`) |
| Invalid | `IDEA -> ACCEPTED` is rejected (`test_invalid_transitions`) |
| Boundary | year 1900 is rejected, blank title rejected (`test_paper_service.py`) |
| Edge | scanned PDF without text gives a clear error (`test_pdf_reader.py`) |

### 2.4 Mocks (isolating dependencies)
A mock is a fake object that records how it was called, so a test needs no database, network or file.
```python
repo = Mock(); bus = Mock()
service = PaperService(repo, bus)
service.change_status(1, PaperStatus.DRAFTING)
repo.update_status.assert_called_once_with(1, PaperStatus.DRAFTING)   # the DB was NOT really used
```
Mocked in this project: repositories, event bus, `smtplib`, `pypdf`, the optional AI function.

### 2.5 Coverage
`pytest --cov=app --cov-report=term-missing` shows how many lines the tests execute. Current result: **98 %**, 141 tests. CI fails below 85 %.

### 2.6 Failed-test demonstration (like Lab 5, section 12) - do this in your demo
1. Open `app/models.py`, function `can_transition`. Change
   `return new in ALLOWED_TRANSITIONS[current]` to `return True` (the bug).
2. Run `pytest --ignore=tests/ui`. Real result when I did this: **6 failed, 135 passed**. First failure:
```
FAILED tests/test_models.py::test_invalid_transitions[idea-accepted]
E   AssertionError: assert not True
E   where True = can_transition(<PaperStatus.IDEA: 'idea'>, <PaperStatus.ACCEPTED: 'accepted'>)
```
3. Read it: the test expected `False` for IDEA -> ACCEPTED but got `True`; the failing line points at `can_transition`.
4. Fix the line back, run again: **141 passed**.
5. Say which test caught the bug and why (the invalid-transition test).

## 3. The new tool: OpenAPI / Swagger (simple)
* **What it is:** a standard, machine-readable description of a web API (endpoints, inputs, outputs). **Swagger UI** shows it as a web page where you can try each endpoint.
* **What we did beyond a demo:** FastAPI generates the description from our code. `scripts/export_openapi.py` saves it to `docs/openapi.json`. `tests/test_openapi_contract.py` **fails if the saved file differs from the real API**, and CI checks the same. So the API documentation can never silently go out of date.
* **Alternative compared:** Postman collections (made by hand, can drift from the code).
* **Your 30-minute hands-on (write each step in `docs/learning-log.md`):**
  1. Run `uvicorn app.main:app --reload`, open `/docs`, click *Try it out* on `POST /api/papers`.
  2. Open `docs/openapi.json` and find the `paths` and `components/schemas` parts.
  3. Add a field to a Pydantic model in `app/main.py`; run `pytest`; the contract test fails (this is the lesson).
  4. Run `python scripts/export_openapi.py`, run `pytest`, it passes again; commit the new spec.
  5. Push and look at the CI check.
* **Honest limits:** OpenAPI describes the API; it does not test your business logic.

## 4. Keep the demo simple (5 minutes)
1. Add a paper, change status (Observer -> notification). 2. Show citation IEEE then APA (Strategy). 3. Show `pytest` all green, then the bug demo (section 2.6). 4. Show `/docs` and the contract test (new tool). 5. Show the CI run and your PR history.
Optional extras if time allows: conferences, review import, literature screener.

## 5. Quick viva answers
* *Why Strategy here?* To switch citation style without if/else; Lab 4 idea.
* *Adapter vs Facade?* Adapter changes one interface into another; Facade simplifies a whole subsystem.
* *What does a mock do?* Replaces a real dependency and records calls so we can assert on them.
* *What is TDD?* Test first, minimal code, refactor.
* *What did your failing-test demo show?* One broken rule was caught by the invalid-transition tests.
* *What is OpenAPI and why not Postman?* Generated from code, enforced by a test, so it cannot drift.
* *What did AI help with?* State it honestly (see `docs/ai-usage.md`).
