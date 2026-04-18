---
title: Optimistic vs Pessimistic Locking
subtitle: Two strategies for handling concurrent writes in a database
author: pdf-learning-guide
date: 2026-04-18
cover_accent: green
---

# Optimistic vs Pessimistic Locking

When two users try to update the same row at the same time, something has to give. The database either **assumes conflict is rare and checks at the end** (optimistic), or **assumes conflict is likely and prevents it upfront** (pessimistic). Neither is better in all cases. You pick based on how often conflicts actually happen.

```callout
type: analogy
title: Everyday analogy
body: |
  **Optimistic** is like a shared Google Doc — everyone edits freely, and if two
  people type on the same line, the app flags a conflict at save time.
  **Pessimistic** is like checking out a book from a library — while you hold it,
  no one else can touch it.
```

## Optimistic locking — detect at commit

No lock is acquired. Both transactions read freely and only at commit time does the database check a version number. If your version doesn't match what's currently stored, your write is rejected and you must retry.

```sequence
title: Optimistic Locking
note: Transactions happen concurrently. Conflicts detected at commit time.
accent: green
actors:
  - id: sarah
    name: Sarah
    avatar: person-1
  - id: db
    name: Database
    icon: database
  - id: alex
    name: Alex
    avatar: person-2
messages:
  - from: sarah
    to: db
    label: Read account (no lock)
    step: 1
  - from: db
    to: alex
    label: Read account (no lock)
    step: 2
  - from: alex
    to: db
    label: "Update balance to $20\nOnly if Version = 1"
    step: 3
    style: success
  - from: db
    to: alex
    label: Saved successfully
    style: success
  - from: sarah
    to: db
    label: "Update balance to $30\nOnly if Version = 1"
    step: 4
  - from: db
    to: sarah
    label: "Update failed: version mismatch"
    style: error
```

```callout
type: tip
title: When to reach for optimistic
body: |
  **Low-conflict workloads** — read-heavy systems, collaborative tools where
  the same row is rarely edited simultaneously. You avoid lock overhead entirely
  and pay the retry cost only when conflicts actually occur.
```

## Pessimistic locking — prevent at read

The first transaction grabs an exclusive lock on the row the moment it reads. Any other transaction that tries to read or write the same row must wait until the lock is released.

```sequence
title: Pessimistic Locking
note: The first transaction locks the data. Others wait until the lock is released.
accent: blue
actors:
  - id: sarah
    name: Sarah
    avatar: person-1
  - id: db
    name: Database
    icon: database
  - id: alex
    name: Alex
    avatar: person-2
messages:
  - from: sarah
    to: db
    label: "Request to update\naccount #1 balance"
    step: 1
    style: info
  - from: db
    to: sarah
    label: Account loaded for editing (LOCKED)
    style: info
  - from: alex
    to: db
    label: Try to edit the same account
    step: 2
    style: warning
  - from: db
    to: alex
    label: "Waiting: lock not released yet"
    style: warning
  - from: sarah
    to: db
    label: Update balance to $20
    step: 3
    style: info
  - from: sarah
    to: db
    label: Commit update and release lock
    step: 4
    style: success
  - from: db
    to: alex
    label: Lock released. Your request resumes.
    style: success
```

## Side-by-side comparison

```comparison
title: Optimistic vs Pessimistic at a glance
subtitle: Pick based on expected conflict rate and tolerance for retries
columns:
  - header: Optimistic
    color: green
    icon: unlock
    rows:
      - No lock acquired during read
      - Conflict detected at commit time via version number
      - Higher throughput, zero waiting
      - On conflict, caller must retry the whole operation
      - Best for low-conflict, read-heavy workloads
      - No risk of deadlock
  - header: Pessimistic
    color: blue
    icon: lock
    rows:
      - Exclusive lock acquired at read time
      - Conflict prevented upfront (other txns block)
      - Lower throughput, callers queue behind the lock
      - No retry needed — if you got the lock, you win
      - Best for high-conflict, write-heavy workloads
      - Risk of deadlock if locks are acquired out of order
```

## When each one breaks

```callout
type: warning
title: Optimistic pitfalls
body: |
  Under heavy contention, the retry rate explodes. If 50 users try to update the
  same row per second and only one wins per round-trip, the other 49 retry,
  contend again, and the system melts. Optimistic is only *optimistic* when
  conflicts are actually rare.
```

```callout
type: danger
title: Pessimistic pitfalls
body: |
  If transaction A locks row X and waits for row Y, while transaction B locks Y
  and waits for X — both block forever. This is a **deadlock**. Real databases
  detect it and kill one of the transactions, but the operation still fails.
  Always acquire locks in a consistent order to minimise this.
```

## How it looks in code

```python
# file: optimistic_update.py
def update_balance_optimistic(account_id, new_balance):
    row = db.query(
        "SELECT balance, version FROM accounts WHERE id = ?",
        account_id,
    )
    result = db.execute(
        "UPDATE accounts SET balance = ?, version = version + 1 "
        "WHERE id = ? AND version = ?",
        new_balance, account_id, row.version,
    )
    if result.rowcount == 0:
        raise VersionMismatch("Row was updated by someone else; retry.")
```

```sql
-- file: pessimistic_update.sql
BEGIN;
SELECT balance FROM accounts WHERE id = 1 FOR UPDATE;
-- row is now locked; other SELECT FOR UPDATE calls block here
UPDATE accounts SET balance = 20 WHERE id = 1;
COMMIT;
-- lock released on COMMIT
```

## Recall quiz

```list
style: ordered
items:
  - What does "optimistic" mean in the context of database locking?
  - Which strategy uses a version column, and how is it checked at commit?
  - What error does an optimistic transaction get when another writer won the race?
  - What is a deadlock, and which locking strategy is vulnerable to it?
  - When would you deliberately choose pessimistic over optimistic?
  - What SQL keyword acquires a pessimistic row lock in PostgreSQL?
```
