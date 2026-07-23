# Lesson 02 - User Funnel Analysis

## What we did

We converted raw Taobao behavior logs into business metrics:

- overall activity scale
- behavior distribution
- user-level funnel
- high-intent users who did not purchase

Script used:

```text
scripts/calculate_funnel_metrics.py
```

Outputs:

```text
data/processed/02_overview_metrics.csv
data/processed/02_behavior_metrics.csv
data/processed/02_user_funnel.csv
data/processed/02_conversion_summary.csv
data/processed/02_high_intent_no_buy_users_top1000.csv
```

## Why this step matters

Raw event logs are hard to explain in an interview. Funnel analysis turns low-level behavior records into business language:

```text
browse -> favorite / add to cart -> purchase
```

Interview sentence:

> I transformed event-level behavior logs into a user-level conversion funnel so the analysis could show not only how many actions happened, but how many users reached each intent stage.

## Analysis window

We filtered the dataset to the expected business window:

```text
2017-11-25 00:00:00 to 2017-12-03 23:59:59
```

Why:

- Lesson 01 found a small number of abnormal timestamps.
- Final business metrics should use a clean, consistent date range.

## Overall scale

| Metric | Value |
|---|---:|
| Total clean events | 100,095,231 |
| Active users | 987,991 |
| Active items | 4,161,138 |
| Active categories | 9,437 |
| Events per user | 101.31 |

How to interpret:

- This is a very large event log, so it is suitable for funnel and user segmentation analysis.
- Each active user generated about 101 behavior events on average during the analysis window.

## Behavior distribution

| Behavior | Event count | User count | Event share | User penetration |
|---|---:|---:|---:|---:|
| `pv` | 89,660,688 | 984,105 | 89.5754% | 99.6067% |
| `fav` | 2,888,258 | 389,823 | 2.8855% | 39.4561% |
| `cart` | 5,530,446 | 738,996 | 5.5252% | 74.7978% |
| `buy` | 2,015,839 | 672,404 | 2.0139% | 68.0577% |

Important distinction:

- Event share means: among all behavior records, what share is this behavior?
- User penetration means: among active users, what share of users did this behavior at least once?

Do not say:

> The purchase conversion rate is 2.01%.

That 2.01% is the share of purchase events among all events, not the user purchase conversion rate.

Better:

> Purchase events account for 2.01% of all events, while 68.06% of active users purchased at least once during the analysis window.

## User-level funnel

| Step | Users | Share of active users |
|---|---:|---:|
| Any behavior | 987,991 | 100.0000% |
| Viewed item | 984,105 | 99.6067% |
| Favorited or added to cart | 859,275 | 86.9719% |
| Added to cart | 738,996 | 74.7978% |
| Purchased | 672,404 | 68.0577% |

How to interpret:

- Almost all active users viewed at least one item.
- 86.97% showed stronger intent through favorite or cart behavior.
- 68.06% purchased at least once during the period.
- 256,012 users showed intent but did not purchase.

## Conversion summary

| Metric | Value |
|---|---:|
| Viewed users | 984,105 |
| Intent users | 859,275 |
| Cart users | 738,996 |
| Buyer users | 672,404 |
| High-intent no-buy users | 256,012 |
| Viewed-user to buyer-user rate | 68.3264% |
| Viewed-user to intent-user rate | 87.3154% |
| Intent-user to buyer-user rate | 78.2525% |
| Cart-user to buyer-user rate | 90.9889% |
| High-intent no-buy share among intent users | 29.7940% |

## Business interpretation

The main opportunity is not simply "more traffic." The dataset already shows very high browsing coverage. A more practical growth question is:

> Among users who already showed intent by favoriting or adding to cart, why did some still not purchase?

This gives us a clear next step:

- identify high-intent no-buy users
- segment them by behavior depth and recency
- prioritize them for reminders, recommendations, or targeted operations

## Caveat

This is a user-level flag funnel, not a strict ordered path funnel.

It answers:

> Did this user do this behavior at least once during the period?

It does not yet answer:

> Did this user browse first, then add to cart, then purchase the same item in order?

Strict path analysis requires sorting events by user and timestamp. That will be a later step.

Interview sentence:

> I first built a user-level funnel to size each intent stage, then separated it from strict path analysis because a flag funnel tells us whether users reached a stage, while path analysis tells us the actual behavior sequence.

## What you should remember

The most important learning points from this step:

- Use users, not only events, when talking about conversion.
- Always define the denominator before saying "conversion rate."
- Do not confuse purchase event share with user purchase conversion.
- Funnel analysis should lead to an action group, not just a chart.
- Here the first clear action group is high-intent users who did not purchase.
