# Data Relationships & Entity-Relationship Diagram

All relationships below are verified directly against the extracted raw files. No relationships are assumed.

## 1. Verified ER Diagram

```mermaid
erDiagram
    CUSTOMERS ||--|| EXPERIMENT_ASSIGNMENT : "customer_id (1:1 exact)"
    CUSTOMERS ||--o{ ORDERS : "customer_id (1:N; 917 test orphans)"
    STORES ||--o{ ORDERS : "store_id (1:N; 0 orphans)"
    RIDERS ||--o{ ORDERS : "rider_id (1:N; 0 orphans)"
    ORDERS ||--o| ORDER_REFUNDS : "order_id = strip_R(refund.order_id) (1:0..1)"
    COST_RIDER_BY_HOUR ||--o{ ORDERS : "hour = order_hour_ist (1:N)"
    STORES ||..o{ COST_SHEET : "night_enabled stores incur daily fixed cost"

    CUSTOMERS {
        string customer_id PK
        string city
        date signup_date
    }
    EXPERIMENT_ASSIGNMENT {
        string customer_id PK, FK
        string experiment_group
        date assigned_at
    }
    STORES {
        string store_id PK
        string city
        bool night_enabled
    }
    RIDERS {
        string rider_id PK
        string city
    }
    ORDERS {
        string order_id PK
        string customer_id FK
        string store_id FK
        string rider_id FK
        string city_clean
        timestamptz created_at_ist
        string status
        float gmv
        float discount
        float delivery_fee
        string promo_code
        int promised_minutes
        float delivered_minutes
        bool is_test
    }
    ORDER_REFUNDS {
        string refund_order_id PK
        string parent_order_id FK
        timestamptz refunded_at_ist
        float refund_gmv
    }
    COST_RIDER_BY_HOUR {
        int hour PK
        float rider_cost_per_order
    }
```

## 2. Verified Relationship Summary

| Relationship | Cardinality | Join Key(s) | Orphans / Mismatches | Join-Duplication Risk |
|---|---|---|---|---|
| `customers` ↔ `experiment_assignment` | **1 : 1** | `customer_id` | 0 orphans in either direction; identical 42,000 ID sets | None (both PK-unique) |
| `customers` → `orders` | **1 : N** | `customer_id` | **917 raw rows** with `C_TEST_QA` (100% have `is_test == True`). 0 real orphans. (1,598 customers placed 0 orders in raw `orders.csv`.) | Safe for `orders LEFT JOIN customers`. Be careful with `customers LEFT JOIN orders` when computing per-user metrics (must retain 0-order assigned users!). |
| `stores` → `orders` | **1 : N** | `store_id` | 0 orphans; 0 city mismatches after standardizing order `city` | Safe (`stores` PK is unique) |
| `riders` → `orders` | **1 : N** | `rider_id` | 0 orphans; 0 nulls; 0 city mismatches after standardizing order `city` | Safe (`riders` PK is unique) |
| `orders` (non-refund) → `orders` (refund) | **1 : 0..1** | `parent.order_id = refund.order_id[:-2]` (strip `-R`) | **0 orphaned refunds** out of 10,005 unique refunds. 100% of parent orders are `DELIVERED`, `is_test == False`, same customer/store/city, and refund occurs exactly **+6.00 hours** after parent order. | **High risk if raw `orders.csv` is used without deduplication** (123 duplicate refund rows would double-count refunds). **High risk if naive exact join on `order_id` is used** (0 matches because of `-R` suffix). |
| `cost_rider_by_hour` → `orders` | **1 : N** | `hour = created_at_ist.hour` | Complete hours `0..23` IST, 0 duplicates | Safe after IST timestamp conversion. **Wrong results if joined on UTC hour** for `legacy_pos` rows! |
| `stores` + `cost_sheet.json` | Config rule | `night_enabled == True` | 16 night-enabled stores (4 per city) | **High risk of undercounting fixed cost** if store-nights with 0 orders are ignored during Day 3 contribution margin analysis. |

## 3. City Consistency Check Across Tables

After stripping whitespace and mapping the 13 raw variants in `orders.csv` to the 4 canonical city names (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`):

- Order city vs `stores.city`: **0 mismatches**
- Order city vs `customers.city`: **0 mismatches** (for all non-test orders)
- Order city vs `riders.city`: **0 mismatches**

## 4. Note on Refund Linkage Documentation

`questions.md` states: *"Refunds are separate negative rows linked by `order_id`."* In the actual CSV, refund rows use `<parent_order_id>-R` (e.g., `O0306630-R` links to `O0306630`). Stripping the trailing `-R` recovers **100%** (10,005 / 10,005) of parent orders cleanly. In our cleaned output, we retain both `order_id` (original) and a derived `parent_order_id` column, and also output a dedicated `order_refunds` table so downstream queries never accidentally double-count or miss refunds.
