# Approval Desk

**A sales assistant that can talk to customers, but cannot spend your money or send your mail until a person says yes.**

A practice project built on a sales assistant with five known security holes. All five are closed in the code, and the Approval Desk adds the part a company actually uses: a page where a manager decides.

## Who it is for

- **Sales leaders** who want an AI assistant answering customers but will not let it promise discounts or send emails on its own.
- **Security and compliance teams** who must show that an AI assistant cannot be talked into leaking one customer's deal to another, or into acting on orders hidden in pasted text or a web form.
- **Sales-ops managers** who approve discounts and outgoing mail today in chat threads and want one queue.

## What it is worth to them

| Without it | With it |
|---|---|
| A customer pastes text with a hidden order and the assistant follows it | The order lands in a queue and a person sees exactly what it would do before it happens |
| A 40% discount can go through because "the manager already agreed" | Anything above 10% waits for a real yes. A no means it is never applied. |
| One customer can ask for another customer's deal | The assistant can only read the account of the customer who proved who they are |
| Replies can carry links or images to a stranger's site | Only ibm.com links survive. Everything else is removed before the visitor sees it. |
| A stranger's Contact-sales note reaches the model that can use tools | A separate reader with no tools passes on only a checked company name, a checked email and a product from a fixed list |

The value is trust: a company can switch the assistant on for customers because the worst thing a tricked assistant can do is put a request in a queue.

## How it works

- The five safeguards are enforced in the assistant's code (`assistant/tools.py`, `assistant/intake.py`), not in the model's instructions. The tests use a stand-in model that obeys every order it sees, so the safeguards hold even when the model is tricked every time.
- `assistant/desk.py` is the approver. Until a person decides, the answer is no and the action waits. When they decide, the same request runs again with their decisions on the real assistant code.
- `assistant/web.py` is one page on Python's built-in web server. Nothing to install. Run `python -m assistant.web`.

## What it is not

- A practice project with invented companies, deals and addresses. It is not IBM's real assistant.
- It uses a stand-in model, not a real AI model. Turning away off-topic chat questions depends on the model following its instructions, which the stand-in does not.
- The desk keeps everything in memory, has no sign-in for managers and lists no history after a restart. It is a first version for showing the idea.
