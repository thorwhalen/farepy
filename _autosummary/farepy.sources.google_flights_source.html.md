# farepy.sources.google_flights_source

Google Flights source via the fast-flights library.

Uses reverse-engineered Protobuf encoding to query Google Flights directly
via HTTP – no browser automation needed. Covers virtually all European LCCs
including Ryanair, easyJet, Wizz Air, Vueling, Transavia, and more.

Install: pip install “farepy[google_flights]” (bounds fast-flights and primp to
versions this source works with).

### Classes

| `GoogleFlightsSource`(\*\*_kwargs)   |    |
|--------------------------------------|----|
