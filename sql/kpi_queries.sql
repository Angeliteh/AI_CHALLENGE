-- =====================================================
-- KPI QUERIES FOR ADS SPEND ANALYSIS
-- =====================================================

-- Query 1: CAC and ROAS by Platform (Last 30 days vs Prior 30 days)
-- This is the main query requested in the challenge

WITH date_ranges AS (
    SELECT 
        MAX(date) as max_date,
        DATE(MAX(date), '-29 days') as last_30_start,
        DATE(MAX(date), '-30 days') as prior_30_end,
        DATE(MAX(date), '-59 days') as prior_30_start
    FROM ads_spend
),

last_30_days AS (
    SELECT 
        platform,
        SUM(spend) as spend_last_30,
        SUM(conversions) as conversions_last_30,
        -- CAC = spend / conversions
        CASE 
            WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
            ELSE NULL 
        END as cac_last_30,
        -- ROAS = (conversions × 100) / spend
        CASE 
            WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
            ELSE NULL 
        END as roas_last_30
    FROM ads_spend, date_ranges
    WHERE date >= date_ranges.last_30_start
    GROUP BY platform
),

prior_30_days AS (
    SELECT 
        platform,
        SUM(spend) as spend_prior_30,
        SUM(conversions) as conversions_prior_30,
        -- CAC = spend / conversions
        CASE 
            WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
            ELSE NULL 
        END as cac_prior_30,
        -- ROAS = (conversions × 100) / spend
        CASE 
            WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
            ELSE NULL 
        END as roas_prior_30
    FROM ads_spend, date_ranges
    WHERE date >= date_ranges.prior_30_start 
      AND date <= date_ranges.prior_30_end
    GROUP BY platform
)

SELECT 
    l.platform,
    
    -- Last 30 days metrics
    ROUND(l.spend_last_30, 2) as spend_last_30,
    l.conversions_last_30,
    ROUND(l.cac_last_30, 2) as cac_last_30,
    ROUND(l.roas_last_30, 2) as roas_last_30,
    
    -- Prior 30 days metrics
    ROUND(p.spend_prior_30, 2) as spend_prior_30,
    p.conversions_prior_30,
    ROUND(p.cac_prior_30, 2) as cac_prior_30,
    ROUND(p.roas_prior_30, 2) as roas_prior_30,
    
    -- Deltas (% change)
    ROUND(
        CASE 
            WHEN p.cac_prior_30 > 0 THEN 
                ((l.cac_last_30 - p.cac_prior_30) / p.cac_prior_30) * 100
            ELSE NULL 
        END, 2
    ) as cac_change_pct,
    
    ROUND(
        CASE 
            WHEN p.roas_prior_30 > 0 THEN 
                ((l.roas_last_30 - p.roas_prior_30) / p.roas_prior_30) * 100
            ELSE NULL 
        END, 2
    ) as roas_change_pct,
    
    -- Spend change
    ROUND(
        CASE 
            WHEN p.spend_prior_30 > 0 THEN 
                ((l.spend_last_30 - p.spend_prior_30) / p.spend_prior_30) * 100
            ELSE NULL 
        END, 2
    ) as spend_change_pct

FROM last_30_days l
LEFT JOIN prior_30_days p ON l.platform = p.platform
ORDER BY l.platform;

-- =====================================================
-- Query 2: Daily KPI Trends (for analysis)
-- =====================================================

-- Daily CAC and ROAS by platform
SELECT 
    date,
    platform,
    SUM(spend) as daily_spend,
    SUM(conversions) as daily_conversions,
    ROUND(
        CASE 
            WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
            ELSE NULL 
        END, 2
    ) as daily_cac,
    ROUND(
        CASE 
            WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
            ELSE NULL 
        END, 2
    ) as daily_roas
FROM ads_spend
WHERE date >= DATE('now', '-60 days')  -- Last 60 days for context
GROUP BY date, platform
ORDER BY date DESC, platform;

-- =====================================================
-- Query 3: Overall Summary (for validation)
-- =====================================================

SELECT 
    'OVERALL' as metric_type,
    COUNT(*) as total_records,
    COUNT(DISTINCT platform) as platforms,
    COUNT(DISTINCT date) as date_range_days,
    MIN(date) as start_date,
    MAX(date) as end_date,
    ROUND(SUM(spend), 2) as total_spend,
    SUM(conversions) as total_conversions,
    ROUND(
        CASE 
            WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
            ELSE NULL 
        END, 2
    ) as overall_cac,
    ROUND(
        CASE 
            WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
            ELSE NULL 
        END, 2
    ) as overall_roas
FROM ads_spend;

-- =====================================================
-- Query 4: Platform Performance Comparison
-- =====================================================

SELECT 
    platform,
    COUNT(*) as records,
    ROUND(SUM(spend), 2) as total_spend,
    SUM(conversions) as total_conversions,
    ROUND(AVG(spend), 2) as avg_daily_spend,
    ROUND(AVG(conversions), 2) as avg_daily_conversions,
    ROUND(
        CASE 
            WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
            ELSE NULL 
        END, 2
    ) as platform_cac,
    ROUND(
        CASE 
            WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
            ELSE NULL 
        END, 2
    ) as platform_roas
FROM ads_spend
GROUP BY platform
ORDER BY total_spend DESC;
