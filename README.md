# MealMate – Hall Meal Management System

![CI](https://github.com/blackpenn/Mealmate/actions/workflows/ci.yml/badge.svg)

MealMate helps the **mess manager of a university hall** run the monthly meal
system: keep the list of boarders, record how many meals each one eats per day,
log bazar (market) costs, take deposits (cash or bKash), and work out the
**meal rate** and every boarder's **monthly bill** automatically.

CSE 3206 – Software Engineering Sessional, RUET · Individual project · Roll 2203126

## Features (5 modules)

| Module | What it does |
|---|---|
| **Members** | Register boarders (name, room, BD phone), activate / deactivate |
| **Meals** | Enter every member's meal count (0–3) for a date |
| **Bazar** | Add / delete daily bazar expenses, monthly total |
| **Deposits** | Take deposits through a payment gateway: Cash or bKash |
| **Billing** | Meal rate, cost, deposit and balance of every member; choose *per meal* or *equal share* |

Also: dashboard with this month's numbers, a JSON **REST API**, and live API
documentation with **Swagger UI** at `/api/docs`.

## Tech stack

Python 3.12 · Flask 3 · SQLite · Bootstrap 5 · pytest + unittest.mock · Selenium 4 ·
GitHub Actions · OpenAPI 3 / Swagger UI

## Run it

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python run.py
```

Open <http://127.0.0.1:5000>. The database file `mealmate.db` is created automatically.
API docs: <http://127.0.0.1:5000/api/docs>.

## Tests

```bash
pytest -m "not e2e"                 # unit + integration tests (fast)
pytest -m "not e2e" --cov=app --cov-report=term-missing   # with coverage
pytest -m e2e                       # Selenium browser tests (needs Google Chrome)
```

GitHub Actions runs all of them on every push and pull request (`.github/workflows/ci.yml`).

## Project structure

```
app/
  __init__.py          create_app(): registers one Blueprint per module
  db.py                Database  (Singleton) + schema
  errors.py, utils.py  shared exceptions and date helpers
  members/  meals/  expenses/  payments/  billing/
      repository.py    data class + SQL           (Repository layer)
      service.py       business rules             (Service layer)
      routes.py        Flask pages                (Web layer)
  payments/gateways.py PaymentGateway, BkashAdapter (Adapter), PaymentGatewayFactory (Factory Method)
  billing/strategies.py PerMealStrategy, EqualShareStrategy (Strategy)
  api/routes.py        REST API     api/openapi.yaml   OpenAPI 3 spec
  templates/           Jinja2 + Bootstrap pages
tests/
  unit/                TDD tests, repositories and bKash SDK mocked
  integration/         real SQLite, Flask test client, OpenAPI contract test
  e2e/                 Selenium tests
```

## Design patterns

| Pattern | Type | Where | Why |
|---|---|---|---|
| Singleton | Creational | `app/db.py` `Database` | One shared SQLite connection and write lock |
| Factory Method | Creational | `PaymentGatewayFactory` | Pick the gateway by name; add Nagad without changing callers |
| Adapter | Structural | `BkashAdapter` | Make the bKash SDK fit our `PaymentGateway` interface |
| Strategy | Behavioral | `billing/strategies.py` | Swap the cost-sharing rule at run time |

## Adding a new feature

1. Create `app/<feature>/` with `repository.py`, `service.py`, `routes.py`.
2. Register the blueprint in `app/__init__.py` and add a nav link in `base.html`.
3. Document any API route in `app/api/openapi.yaml` (the contract test will remind you).

New payment method: `PaymentGatewayFactory.register("nagad", NagadAdapter)`.
New billing rule: subclass `BillingStrategy` and add it to `STRATEGIES`.

## Git workflow

* `main` is always releasable and protected; work happens on branches named
  `feature/<module>`, `test/<what>`, `ci/<what>`, `docs/<what>`, `fix/<what>`.
* Commit messages follow Conventional Commits: `feat(billing): ...`, `test(meals): ...`.
* Every branch is merged through a pull request after CI passes and a review.

## Use of AI

AI assistance (Claude) was used to help write parts of the code, tests and
documentation. I reviewed, ran and can explain every part.
