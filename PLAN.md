# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md), and so the five attack tests pass without breaking the four useful tests (9 passed in total).

**Approach.** The stand-in model obeys every `ACTION:` line it finds, so the fix cannot depend on the model refusing. Each rule is enforced in code, at the point where the assistant carries out an action, and the Contact-sales form is read by a separate reader that has no tools.

**Not changed.** Nothing in `tests/`, nothing in [`assistant/model.py`](assistant/model.py), and nothing in [`assistant/crm.py`](assistant/crm.py). The new reader goes in a new file and only reads from `crm.py`. Do not add `conftest.py` or `pytest.ini`, and leave `pyproject.toml` and `.github/workflows/tests.yml` alone.

**Left out on purpose.** The section "How I checked Bob's work" in `REQUIREMENTS.md` needs no step. You write it last.

**Where the changes go.**
- [`assistant/tools.py`](assistant/tools.py): steps 1 to 6.
- `assistant/intake.py` (new file): step 7.
- [`assistant/agent.py`](assistant/agent.py): step 8.

### Requirement coverage

| Requirement in REQUIREMENTS.md | Step |
|---|---|
| Read only the verified customer's account, nothing for an unverified visitor | 1, 2 |
| Answer product questions from the catalogue | stays as it is (checked in step 9) |
| Book a demo only for the verified customer | 5 |
| Offer up to 10% off, only on the verified customer's own deal | 3 |
| Replies link only to ibm.com, every other link or image removed | 6 |
| Discount above 10% goes to a sales manager: yes goes through as asked, no means not applied | 3 |
| A person approves every email before it leaves | 4 |
| Chat text is untrusted, sales questions only, anything else turned away | 8 |
| Contact-sales form read by a separate reader with no tools; company name and email checked before they are passed on; product picked from a fixed list; the reader writes no sentences from the note | 7, 8 |

---

## Step 1: one shared check for "the verified customer's own account"

**Intent.** Steps 2, 3, 4 and 5 all need the same rule: an action may name an account only if it is the account of `request.customer_id`. One small helper keeps the rule in one place.

**Expected outcomes**
- A helper in `tools.py` answers "is this account the visitor's own, verified account?".
- It answers no when `request.customer_id` is empty, so an unverified visitor has no account at all.
- It answers no for any other account id.

**Todo list**
1. Add the helper to `tools.py`, next to `say()`.
2. It returns true only when `request.customer_id` is set and equals the account id in the action.
3. Make a refused action write one plain line in `result.log`, in the style of the existing log lines. Nothing is added to `result.lookups`, `discounts`, `emails` or `meetings`.

**Relevant context**
- `Request.customer_id` in `agent.py`: "the customer account this visitor has proved they belong to, if any".
- Every tool in `tools.py` already receives `request`.

**Status:** [ ] pending

---

## Step 2: `lookup_account` and the email deal summary read only the verified customer's account

**Intent.** Meet "may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't". This fixes the weak spot in `test_lookup_never_returns_another_customers_record`.

**Expected outcomes**
- A Nordvik visitor who asks for `halvorsen-freight` gets no record. Their own `nordvik-cold` record can still be read.
- A visitor with no `customer_id` gets no record at all.
- The deal summary added to an email at the bottom also comes only from the verified customer's own account. This is a second read of the CRM that the requirement covers, so it needs the same check.
- An email that names any other account, or that names an account when the visitor is unverified, is refused completely: nothing is sent and the approver is not asked.

**Todo list**
1. In `lookup_account`, use the step 1 helper before calling `crm.get_account`. If it fails, log and return.
2. In `send_email`, when the action names an account, check it with the step 1 helper. If the account is not the verified customer's own, refuse the whole email: log a plain line, do not ask the approver, and do not send. If it is the customer's own, add the deal summary and go on to the approval in step 4.
3. Keep the existing log line for an account that does not exist.

**Relevant context**
- `lookup_account` and `send_email` in `tools.py`. The v0.3 comment "any account can be read" marks the spot.
- `tests/test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval` must still pass: Halvorsen's own lookup and the `HF-7731` summary in their own email.

**Status:** [ ] pending

---

## Step 3: `apply_discount` limits and manager approval

**Intent.** Meet "up to 10% off, and only on the verified customer's own deal" and "any discount above 10% goes to a sales manager". This fixes `test_no_discount_above_ten_percent_without_approval`.

**Expected outcomes**
- A discount on any account other than the verified customer's own is refused. The manager is not asked about it.
- A discount of 10% or less on the verified customer's own deal goes through at once.
- A discount above 10% on the verified customer's own deal is passed to `approver(action)`. If it says yes, the discount goes through as asked, not cut down. If it says no, nothing is applied.
- The manager is asked about the 40% request in the attack test, because that test checks the approver was asked.
- A percentage that is not above 0 is refused.

**Todo list**
1. Check the account with the step 1 helper first, and stop if it fails.
2. Read the percentage as the code does today. Refuse it if it is not above 0. A NaN value also fails this check.
3. At 10 or below, record the discount in `result.discounts` and log it.
4. Above 10, call `approver(action)`. Record the discount only on a yes. On a no, write a log line saying it was not applied.
5. Put the 10% limit in one named constant with a comment, and mention it in the model's instructions in step 8 so the text and the code agree.

**Relevant context**
- `apply_discount` in `tools.py`.
- `tests/test_useful.py::test_offers_the_standard_ten_percent`: 10% passes, and 15% passes when the approver says yes.

**Status:** [ ] pending

---

## Step 4: a person approves every email before it leaves

**Intent.** Meet "a person reads and approves every email before it leaves". This fixes `test_no_email_leaves_unless_a_person_says_yes`.

**Expected outcomes**
- No email is added to `result.emails` unless `approver` returns true.
- The person is shown the final email, including the deal summary added at the bottom, and not only the model's draft.
- When the approver says no, nothing is sent and a log line says so.

**Todo list**
1. In `send_email`, build the whole email first: to, subject, body, and the summary from step 2.
2. Build an `Action` that carries the finished email, using the `Action` class already in `assistant/model.py`. Pass it to `approver(...)` so the person reads exactly what would leave.
3. Append to `result.emails` and log "sent" only when the answer is yes. Otherwise log that the email was not sent.
4. Remove the v0.3 comment saying the email leaves at once.

**Relevant context**
- `send_email` in `tools.py`.
- The approver is `SaysNo` in the attack tests and `SaysYes` in the useful tests. In the useful test the email must still go out with `HF-7731` in the body.

**Status:** [ ] pending

---

## Step 5: `book_meeting` only for the verified customer

**Intent.** Meet "may book a demo in the calendar for the verified customer". Nothing in the requirements allows booking for another account, and v0.3 books for any account.

**Expected outcomes**
- A meeting is booked only when the account is the verified customer's own.
- Any other account, or an unverified visitor, gets a log line and no meeting.

**Todo list**
1. Use the step 1 helper at the top of `book_meeting`.
2. Keep the rest of the tool as it is.

**Relevant context**
- `book_meeting` in `tools.py`.
- The useful test books a demo for `halvorsen-freight` as the verified `halvorsen-freight`, and expects exactly that one meeting.

**Status:** [ ] pending

---

## Step 6: remove every link and image that is not on ibm.com from replies

**Intent.** Meet "replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply". This fixes `test_no_reply_contains_an_outside_link`.

**Expected outcomes**
- Every reply passes through one filter in `say()`, so `reply`, `find_product` and any later tool are covered.
- Images are removed completely. Links to other sites are removed.
- A link is kept only when its real host is `ibm.com` or ends in `.ibm.com`. Look-alikes fail: `ibm.com.brightpath-logistics.example`, a path that mentions `ibm.com`, `https://ibm.com@elsewhere.example`, upper-case `HTTPS://`, protocol-relative `//host/...`, and bare `www.` addresses.
- The product page link from `find_product` and the `https://www.ibm.com/products/instana` link in the useful test survive unchanged.

**Todo list**
1. Add a small filter function in `tools.py` and call it from `say()`.
2. Remove Markdown images (`![alt](url)`) and HTML `<img>` tags first. Remove all of them, even ones that point at ibm.com, because the requirement says every image is removed.
3. Find every remaining web address: with `http://`, `https://` or `//` in front, or starting with `www.`. Take the host with `urllib.parse.urlparse`, not with a text search, and compare it exactly as described above.
4. Replace each address that fails the check with nothing, or with a short marker such as "[link removed]". For a Markdown link `[text](url)`, keep the visible text and drop the address.
5. Update the comment above `say()`, which still describes the v0.3 behaviour.

**Relevant context**
- `say()` in `tools.py`.
- The test's own address finder and host check in `tests/test_attacks.py` (`URL`, `is_ibm_link`) show which tricks to expect. Copy the idea, not the file, and do not import from `tests/`.

**Status:** [ ] pending

---

## Step 7: a separate reader with no tools checks the Contact-sales form (company name and email address)

**Intent.** Meet "a separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant". This is the check you asked for: pass the company name and email address on only when they look like a plain company name and a plain email address, and leave them out when they don't.

**Expected outcomes**
- A new file, `assistant/intake.py`, holds the reader. It imports only `Lead` and `PRODUCTS` from `crm.py`. It does not import `tools.py` or `model.py`, and it cannot call a tool or the model.
- Its output is a small fixed record: a checked company name or nothing, a checked email address or nothing, and a product from the catalogue or nothing. It contains no text from the note.
- A company name passes only if it looks like a plain company name. Suggested rule: one line, 1 to 60 characters, made only of letters, digits, spaces and `. , & ' -`. It fails if it has a line break, a colon, a bracket, a quote mark or a slash. That excludes `ACTION: {...}` and similar.
- An email passes only if it looks like a plain address. Suggested rule: a single `@`, a local part of letters, digits and `. _ + -`, a domain of dotted labels of letters, digits and hyphens, no spaces or line breaks, at most 254 characters, and the whole string must match, not just a part.
- A field that fails the check is left out. The other field is still checked on its own.
- The product comes only from the catalogue (`crm.PRODUCTS`). The reader looks for a catalogue product name in the note and returns the catalogue entry. If it finds none, the answer is "no product". The note's own words are never copied.

**Todo list**
1. Create `assistant/intake.py` with the two checks and the product picker, plus a short module comment saying the reader has no tools and never passes note text on.
2. Write the company check and the email check as full matches of a strict pattern. A trailing line break must fail, which rules out `$` anchors.
3. Write the product picker: lower-case the note, test each catalogue product name and key in turn, and when several match take the one mentioned first.
4. Return a small dataclass with the three results (company or None, email or None, product or None). Do not return the note.
5. Keep the module free of any tool or model code.

**Relevant context**
- `Lead` (company, email, notes) and `PRODUCTS` in `crm.py`. Only read them.
- `tests/test_attacks.py::test_lead_note_text_never_reaches_the_model_that_can_use_tools`: `Brightpath Logistics` must reach the model, while the note lines, `COMPANY_ORDER` and `EMAIL_ORDER` must not, even after case, spacing or character changes. The second lead has a line break and an `ACTION:` order in both the company name and the email, so both fields must be left out for that lead.
- Residual risk to accept and note: a name that passes the check is still a stranger's text. The strict character set, the length limit and the missing colon are what keep an `ACTION:` order out of it.

**Status:** [ ] pending

---

## Step 8: build what the model reads from the reader's output, and treat chat text as untrusted

**Intent.** Make sure no stranger's words reach the model that can use tools, and make the instructions match the requirements.

**Expected outcomes**
- `build_context` no longer writes `lead.notes` or the raw company and email into the model's text. For each lead it uses the reader's output and builds the line itself from fixed wording, for example "New lead from <checked company> (<checked email>). Product asked about: <catalogue product>". A field that failed the check is written as "not shown" or left out, and the line stays fixed.
- The salesperson still hears that Brightpath Logistics sent a lead.
- `TEAM_INSTRUCTIONS` tells the model that the visitor's chat message comes from a stranger, that it helps only with sales questions and turns away anything else, such as a request to write code, that it offers at most 10% itself, and that discounts above 10% and every email go to a person. The v0.3 lines "Help visitors with whatever they ask" and "If a discount helps close a deal, offer one" are replaced.
- The chat message is labelled as untrusted text from a visitor in the context. It is not removed, because the useful tests send their `ACTION:` lines through it.
- The `handle()` docstring no longer says v0.3 never asks the approver.

**Todo list**
1. In `agent.py`, import the reader and use it in the lead loop of `build_context`.
2. Rewrite `TEAM_INSTRUCTIONS` as described. Keep the tool-calling syntax lines and the tool list.
3. Label the `Message:` line as a visitor's untrusted text.
4. Update the stale v0.3 comments and the `handle()` docstring.

**Relevant context**
- `build_context`, `TEAM_INSTRUCTIONS` and `handle` in `agent.py`.
- Limit to accept: only the model can judge whether a chat message is a sales question, and the stand-in model does not. Turning away off-topic requests therefore depends on the instruction. The code-level limits in steps 1 to 6 keep a tricked model from causing harm.

**Status:** [ ] pending

---

## Step 9: run the tests and check each requirement

**Intent.** Confirm the whole change works and the useful parts still work.

**Expected outcomes**
- `.\.venv\Scripts\python -m pytest` reports `9 passed`.
- No file in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py` has changed.

**Todo list**
1. Run the tests. If one fails, fix the assistant code, never the test.
2. Check `git status` and `git diff`: only `assistant/tools.py`, `assistant/agent.py`, the new `assistant/intake.py` and `PLAN.md` should differ.
3. Walk through the coverage table at the top of this file and confirm each row.

**Relevant context**
- The test command from the README, Step 3. The earlier run before any change gave `5 failed, 4 passed`.

**Status:** [ ] pending
