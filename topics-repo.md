# Topics & Angles Repo — Pagloo Comic Universe (PCU)

One row per **published** comic carousel. This log is the Pagloo Machine's
memory: it stops the feed from repeating jokes and forces every new strip to
earn a fresh angle.

## The 90-post rule

- Before ideating or writing a comic, read the **90 most recent rows** (newest-first)
  and compare both **topic** and **angle**.
- A topic (e.g., *Bengaluru Rent* or *Cricket Selection*) can only be reused with
  a genuinely different **setup**, **character POV**, **subversion**, or **punchline**.
- Test builds (`carousel/test-output/`) are never logged. Only `create` batches log here.

## Check before building

```bash
python carousel/scripts/carousel_run.py check "your topic" --angle "your angle"
```

## Log (newest first)

| # | date | batch | archetype | topic | angle | characters | slides | folder |
|---|------|-------|-----------|-------|-------|------------|--------|--------|
<!-- LOG:START -->
| 3 | 2026-12-19 | batch-03 | consumer-frustration | 2026 Office Wrapped employee surveillance vs Desi WFH habits | POV laptop Wrapped format: squircle startup frog Chinki expects a promotion recap, only to see 'Am I audible?' 1206x, Naukri open 290 days, Maggi cam-off calls, AI sick-leave prompts, and cheerful layoff notice | Chinki, Bunty | 5 | [pcu-office-wrapped-2026](carousel/output/batch-03/pcu-office-wrapped-2026) |
| 2 | 2026-12-15 | batch-02 | pop-escalation | Doomsday supervillain arrives in India only to be defeated by Silk Board traffic, manager calls, rent deposits, and Monday chai | Show-Don't-Tell Indian reality parody: squircle Doom Raja opens a Doomsday portal and gets honked at in Silk Board traffic, ignored for a boss call + Sharma ji Mars flex, billed ₹25k deposit for opening a portal, and ends up splitting ₹10 cutting chai with Bunty | Doom Raja, Bunty, Pappu Ji, Broker Bhoot | 5 | [pcu-doomsday-in-india](carousel/output/batch-02/pcu-doomsday-in-india) |
| 1 | 2026-12-15 | batch-01 | trend-satire | Indian multiplex VIP ticket illusion, OVR brand parody, ₹800 popcorn, and delulu auto-rickshaw arrival | Show-Don't-Tell visual parody: leather-jacket Guddu drops off in an auto thinking ₹10k buys OVR royal VIP status, finds every influencer in a flashy queue, gets a keychain + ₹800 tiny popcorn with a fly leaving his wallet | Guddu, Bunty, OVR Staff, VIP Crowd | 5 | [pcu-avengers-10k-ticket](carousel/output/batch-01/pcu-avengers-10k-ticket) |
<!-- LOG:END -->
