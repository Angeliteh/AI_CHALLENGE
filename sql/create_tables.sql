-- =====================================================
-- CREATE TABLES FOR ADS SPEND DATA WAREHOUSE
-- =====================================================

-- Drop table if exists (for fresh start)
DROP TABLE IF EXISTS ads_spend;

-- Create main ads_spend table with metadata
CREATE TABLE ads_spend (
    -- Original data columns
    date DATE NOT NULL,
    platform VARCHAR(50) NOT NULL,
    account VARCHAR(50) NOT NULL,
    campaign VARCHAR(100) NOT NULL,
    country VARCHAR(10) NOT NULL,
    device VARCHAR(20) NOT NULL,
    spend DECIMAL(10,2) NOT NULL,
    clicks INTEGER NOT NULL,
    impressions INTEGER NOT NULL,
    conversions INTEGER NOT NULL,
    
    -- Metadata columns for data lineage
    load_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file_name VARCHAR(255) DEFAULT 'ads_spend.csv',
    batch_id VARCHAR(36) DEFAULT (uuid()),
    
    -- Constraints
    CHECK (spend >= 0),
    CHECK (clicks >= 0),
    CHECK (impressions >= 0),
    CHECK (conversions >= 0)
);

-- Create indexes for better query performance
CREATE INDEX idx_ads_spend_date ON ads_spend(date);
CREATE INDEX idx_ads_spend_platform ON ads_spend(platform);
CREATE INDEX idx_ads_spend_date_platform ON ads_spend(date, platform);

-- Create view for KPI calculations
CREATE VIEW v_ads_spend_with_kpis AS
SELECT 
    *,
    -- Calculate KPIs
    CASE 
        WHEN conversions > 0 THEN spend / conversions 
        ELSE NULL 
    END as cac,
    CASE 
        WHEN spend > 0 THEN (conversions * 100.0) / spend 
        ELSE NULL 
    END as roas,
    -- Additional metrics
    CASE 
        WHEN impressions > 0 THEN (clicks * 100.0) / impressions 
        ELSE NULL 
    END as ctr,
    CASE 
        WHEN clicks > 0 THEN (conversions * 100.0) / clicks 
        ELSE NULL 
    END as conversion_rate
FROM ads_spend;

-- Create summary table for quick access to aggregated data
CREATE TABLE ads_spend_daily_summary AS
SELECT 
    date,
    platform,
    COUNT(*) as record_count,
    SUM(spend) as total_spend,
    SUM(clicks) as total_clicks,
    SUM(impressions) as total_impressions,
    SUM(conversions) as total_conversions,
    AVG(CASE WHEN conversions > 0 THEN spend / conversions END) as avg_cac,
    AVG(CASE WHEN spend > 0 THEN (conversions * 100.0) / spend END) as avg_roas,
    MIN(load_date) as first_load_date,
    MAX(load_date) as last_load_date
FROM ads_spend
GROUP BY date, platform;

-- Show table structure
DESCRIBE ads_spend;
