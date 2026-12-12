# Roblox Discovery Model — Dated Operating Reference
Checked: 2026-12-12. Re-check official docs at the start of every task.

Primary source: https://create.roblox.com/docs/discovery
Related: https://create.roblox.com/docs/discovery-faq

## Recommended for You
Roblox describes a personalized two-stage process:
1. Retrieval selects a candidate subset using signals such as engagement, retention and monetization.
2. Ranking orders candidates for an individual user.
The full model, features, weights, thresholds and architecture are proprietary. Do not infer them.

Roblox states that other acquisition channels can help an experience be considered for organic discovery, but RFY ranking signals are based on users who organically joined from RFY. Separate RFY from Sponsored Ads, Search, Friends, external, Teleport and other sources.

## Current public signal grouping
| Priority in current docs | Signal | Interpretation |
|---|---|---|
| Most important | Play-through rate (PTR) | Users who play after seeing the experience in RFY |
| Most important | First-play bounce | Negative signal: users leave after a short first play |
| Most important | Play days per user | Unique play days, split D1, D2–7, D8–28 |
| Most important | Playtime per user | Playtime, split D1, D2–7, D8–28; counted RFY signal capped at 60 min/user/experience/day |
| Important | Intentional co-play days | Days returning with friends via join, invite or private server |
| Important | Qualified play sessions | Meaningful sessions filtering accidental clicks/quick bounces |
| Important | Spend days | Unique days users spend Robux |
| Important | Robux spent per user | Average Robux spent per user |

This table is a priority grouping, not disclosed percentages. The June 15, 2026 announcement described a move from 7-day to 28-day windows and replacement of QPTR with PTR plus first-play bounce. Older posts may therefore be stale.

## Explore and expand
Roblox describes an explore/expand pattern: a game may be exposed to additional cohorts; strong behavior among those users can lead to further recommendations to similar cohorts. This is not a guaranteed phase, fixed duration or entitlement.

## Impression fluctuations
Roblox identifies developer changes, Roblox-side algorithm changes, Home audience/seasonality, and competitor performance as factors affecting impressions. Check quality notices and eligibility before diagnosing a drop as a ranking penalty.

## Metadata and quality
Current official guidance: accurate metadata; original, unique imagery and naming; thumbnails that accurately reflect gameplay; distinctive updates rather than cloning trends; custom thumbnail required for Home recommendation impressions. Giveaway-led metadata, mismatched content/metadata and non-unique games may reduce exposure. Check Creator Dashboard quality/reduced-exposure notices.

## Discovery surfaces
Home RFY, Search, Discover/charts, Sponsored, Friends, Teleports, events/notifications and game details pages serve different intents. Do not confuse the in-experience RecommendationService API with Home RFY ranking.

## Analytics procedure
Creator Hub → Analytics → Acquisition → Home Recommendations. Inspect impressions/plays, PTR, first-play bounce, D1/D2–7/D8–28 play days and playtime; then inspect co-play, qualified sessions and spend signals. Compare against similar games only as context: Roblox says benchmarks do not directly affect RFY ranking.

## Official source links
- https://create.roblox.com/docs/discovery
- https://create.roblox.com/docs/discovery-faq
- https://create.roblox.com/docs/production/analytics
- https://create.roblox.com/docs/production/analytics/acquisition
- https://devforum.roblox.com/t/recommended-for-you-algorithm-improvements-that-better-value-long-term-retention/4684575
- https://devforum.roblox.com/t/how-we-are-improving-home-this-year/4502571
- https://devforum.roblox.com/t/boost-your-discovery-with-the-improved-recommended-for-you-algorithm-and-analytics-for-creators/3587441