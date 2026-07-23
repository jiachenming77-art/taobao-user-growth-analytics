# Taobao UserBehavior Data Dictionary

Source file: `data/raw/UserBehavior.csv`

The raw file has no header row. Use these column names when loading it:

| Column | Type | Meaning | Example |
|---|---:|---|---|
| `user_id` | integer | Anonymous user identifier | `1` |
| `item_id` | integer | Anonymous product/item identifier | `2268318` |
| `category_id` | integer | Anonymous product category identifier | `2520377` |
| `behavior_type` | string | User action type | `pv` |
| `timestamp` | integer | Unix timestamp in seconds | `1511544070` |

Behavior values:

| Value | Meaning | Business interpretation |
|---|---|---|
| `pv` | Page view | User browsed an item |
| `fav` | Favorite | User saved an item |
| `cart` | Add to cart | User showed stronger purchase intent |
| `buy` | Purchase | User completed purchase behavior |

Project grain:

- Raw grain: one user-item behavior event at one timestamp.
- User-level grain: one row per user with behavior counts and activity features.
- Category-level grain: one row per category with traffic and conversion indicators.
- Time-level grain: one row per date/hour for traffic and conversion analysis.

Important limitations:

- No product price, revenue, order amount, coupon, location, shop, or user demographic fields.
- Do not claim GMV, profit, regional differences, or coupon ROI from this dataset.
- Treat this as historical public data for method demonstration, not current Taobao business performance.
