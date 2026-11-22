# Database Schema

## concepts

Catalog of suggested values for `debits.concept`. It is used only for autocomplete in the frontend: there is **no foreign key** between `debits` and `concepts`, so renaming or deleting a concept does not change existing debits.

| field | type        | nullable | index   |
| ----- | ----------- | -------- | ------- |
| id    | integer     | no       | primary |
| name  | varchar(50) | no       | unique  |

---

## categories

| field | type        | nullable | index   |
| ----- | ----------- | -------- | ------- |
| id    | integer     | no       | primary |
| name  | varchar(50) | no       | unique  |

---

## places

| field | type         | nullable | index   |
| ----- | ------------ | -------- | ------- |
| id    | integer      | no       | primary |
| name  | varchar(100) | no       | unique  |

---

## debits

| field        | type          | nullable | index   | description                           |
| ------------ | ------------- | -------- | ------- | ------------------------------------- |
| id           | integer       | no       | primary | Unique identifier                     |
| category_id  | integer       | no       | index   | Reference to categories               |
| place_id     | integer       | yes      | index   | Reference to places (optional)        |
| concept      | varchar(255)  | yes      |         | Free text (not an FK to concepts)     |
| amount       | float         | no       |         | Expense amount                        |
| method       | enum          | no       |         | Payment method (debit, credit, cash)  |
| observations | text          | yes      |         | Optional notes                        |
| expensed_at  | date          | no       |         | When the expense occurred             |
| created_at   | datetime      | no       |         | When the record was created           |

---

## credits

| field        | type          | nullable | index   | description                 |
| ------------ | ------------- | -------- | ------- | --------------------------- |
| id           | integer       | no       | primary | Unique identifier           |
| amount       | float         | no       |         | Income amount               |
| observations | text          | yes      |         | Optional notes              |
| credited_at  | date          | no       |         | When the income occurred    |
| created_at   | datetime      | no       |         | When the record was created |
