# AI Usage Statement

The lab sheet requires AI use to be stated and every part to be explainable in the viva.

> I used an AI assistant (Claude) to suggest the project idea, generate a starter code base, tests,
> CI workflow and documentation templates. I read and understood the code, ran all tests myself, changed
> parts to fit my needs (list them below), and wrote my own commits, PR reviews, learning log and reflection essay.

**Parts I modified/extended myself (fill in honestly):**
- …

**Viva checklist – be ready to explain:**
- Why each pattern was chosen, and what you rejected
- How `EventBus.publish` reaches `NotificationObserver` and then the notifier
- Why services take repositories in their constructors (dependency injection → mocking)
- How `patch("app.notifiers.smtplib.SMTP")` avoids real email
- How the OpenAPI contract test fails when the API changes (demo it live)
- How the status transition table works and how to add a status
