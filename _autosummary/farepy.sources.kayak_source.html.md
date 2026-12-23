# farepy.sources.kayak_source

Kayak flight search adapter using playwright browser automation.

### Module Attributes

| [`MISSING_BROWSER`](#farepy.sources.kayak_source.MISSING_BROWSER)   | What playwright's launch error says when the browser was never installed.   |
|--------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`NO_FLIGHTS_TEXT`](#farepy.sources.kayak_source.NO_FLIGHTS_TEXT)   | What a results page says when the route has no flights.                     |
| [`BLOCKED_TEXT`](#farepy.sources.kayak_source.BLOCKED_TEXT)      | What a page that stops a robot says, whatever else it says about results.   |

### Classes

| `KayakSource`(\*[, timeout])   |    |
|--------------------------------|----|

### farepy.sources.kayak_source.BLOCKED_TEXT *= re.compile("\\\\bcaptcha|unusual traffic|access denied|\\\\brobots?\\\\b|\\\\ba bot\\\\b|\\\\bbots\\\\b|\\\\b(?:are|are you|you're) (?:a )?human\\\\b|\\\\ba real (?:\\\\w+ )?(?:user|person|human)\\\\b", re.IGNORECASE)*

What a page that stops a robot says, whatever else it says about results.

### farepy.sources.kayak_source.MISSING_BROWSER *= "Executable doesn't exist"*

What playwright’s launch error says when the browser was never installed.

### farepy.sources.kayak_source.NO_FLIGHTS_TEXT *= re.compile("\\\\bno (?:(?:matching|available|flight) )\*(?:flights|results?)\\\\b|\\\\b(?:could ?n[o']t|can ?not|can't|didn't) find any (?:\\\\w+ )?(?:flights|results?)\\\\b", re.IGNORECASE)*

What a results page says when the route has no flights. A page with no results that
does not say so is a page this scraper cannot read, or one that blocks the browser.
