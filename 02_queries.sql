-- Q1. Preview users
SELECT * FROM users LIMIT 10;

-- Q2. Total users and overall conversion rate
SELECT COUNT(*) AS total_users,
       SUM(converted_to_paid) AS paid_users,
       ROUND(AVG(converted_to_paid) * 100, 1) AS conversion_rate_pct
FROM users;

-- Q3. Conversion rate by acquisition channel
SELECT acquisition_channel,
       COUNT(*) AS users,
       SUM(converted_to_paid) AS converted,
       ROUND(AVG(converted_to_paid) * 100, 1) AS conversion_rate_pct
FROM users
GROUP BY acquisition_channel ORDER BY conversion_rate_pct DESC;

-- Q4. Conversion rate by user type
SELECT user_type,
       COUNT(*) AS users,
       SUM(converted_to_paid) AS converted,
       ROUND(AVG(converted_to_paid) * 100, 1) AS conversion_rate_pct
FROM users
GROUP BY user_type ORDER BY conversion_rate_pct DESC;

-- Q5. Monthly revenue trend
SELECT EXTRACT(YEAR FROM transaction_date) AS year,
       EXTRACT(MONTH FROM transaction_date) AS month,
       COUNT(*) AS transactions,
       ROUND(SUM(amount), 2) AS monthly_revenue
FROM transactions
WHERE status = 'Completed'
GROUP BY year, month ORDER BY year, month;

-- Q6. Revenue by product type
SELECT product,
       COUNT(*) AS transactions,
       ROUND(SUM(amount), 2) AS total_revenue,
       ROUND(AVG(amount), 2) AS avg_transaction
FROM transactions
WHERE status = 'Completed'
GROUP BY product ORDER BY total_revenue DESC;

-- Q7. Revenue concentration — top 20% of users
WITH user_revenue AS (
    SELECT user_id, SUM(amount) AS total_spent
    FROM transactions WHERE status = 'Completed'
    GROUP BY user_id
),
ranked AS (
    SELECT user_id, total_spent,
           NTILE(5) OVER (ORDER BY total_spent DESC) AS quintile
    FROM user_revenue
)
SELECT quintile,
       COUNT(*) AS users,
       ROUND(SUM(total_spent), 2) AS revenue,
       ROUND(SUM(total_spent) * 100.0 / SUM(SUM(total_spent)) OVER (), 1) AS revenue_pct
FROM ranked GROUP BY quintile ORDER BY quintile;

-- Q8. Paywall hit to conversion funnel
SELECT COUNT(*) AS hit_paywall,
       SUM(u.converted_to_paid) AS converted,
       ROUND(AVG(u.converted_to_paid) * 100, 1) AS conversion_rate_pct
FROM sessions s JOIN users u ON s.user_id = u.user_id
WHERE s.hit_paywall = 1;

-- Q9. Impact of report previews on conversion
SELECT reports_previewed_bucket,
       COUNT(*) AS users,
       ROUND(AVG(converted_to_paid) * 100, 1) AS conversion_rate_pct
FROM (
    SELECT u.user_id, u.converted_to_paid,
           CASE
               WHEN SUM(s.reports_previewed) = 0 THEN '0 previews'
               WHEN SUM(s.reports_previewed) = 1 THEN '1 preview'
               WHEN SUM(s.reports_previewed) >= 2 THEN '2+ previews'
           END AS reports_previewed_bucket
    FROM users u JOIN sessions s ON u.user_id = s.user_id
    GROUP BY u.user_id, u.converted_to_paid
) sub
GROUP BY reports_previewed_bucket ORDER BY conversion_rate_pct DESC;

-- Q10. Churn pattern — session count for non-converted users
SELECT session_count,
       COUNT(*) AS users
FROM (
    SELECT user_id, COUNT(*) AS session_count
    FROM sessions GROUP BY user_id
) sub
JOIN users u ON sub.user_id = u.user_id
WHERE u.converted_to_paid = 0
GROUP BY session_count ORDER BY session_count;

-- Q11. Average time to conversion (days from signup to conversion)
SELECT ROUND(AVG(conversion_date - signup_date)) AS avg_days_to_convert,
       MIN(conversion_date - signup_date) AS min_days,
       MAX(conversion_date - signup_date) AS max_days
FROM users WHERE converted_to_paid = 1;

-- Q12. Conversion rate by concentration
SELECT concentration,
       COUNT(*) AS users,
       ROUND(AVG(converted_to_paid) * 100, 1) AS conversion_rate_pct
FROM users
GROUP BY concentration ORDER BY conversion_rate_pct DESC;

-- Q13. Average revenue per paying user (ARPPU) by channel
SELECT u.acquisition_channel,
       COUNT(DISTINCT t.user_id) AS paying_users,
       ROUND(SUM(t.amount) / COUNT(DISTINCT t.user_id), 2) AS arppu
FROM transactions t JOIN users u ON t.user_id = u.user_id
WHERE t.status = 'Completed'
GROUP BY u.acquisition_channel ORDER BY arppu DESC;

-- Q14. Match score distribution on full reports
SELECT CASE
           WHEN match_score >= 80 THEN '80-100 (Strong)'
           WHEN match_score >= 60 THEN '60-79 (Good)'
           WHEN match_score >= 40 THEN '40-59 (Fair)'
           ELSE 'Below 40 (Weak)'
       END AS score_bucket,
       COUNT(*) AS reports,
       ROUND(AVG(triggered_conversion) * 100, 1) AS conversion_trigger_pct
FROM report_generations
WHERE report_type = 'Full'
GROUP BY score_bucket ORDER BY conversion_trigger_pct DESC;

-- Q15. Full product performance summary
SELECT
    (SELECT COUNT(*) FROM users) AS total_users,
    (SELECT ROUND(AVG(converted_to_paid) * 100, 1) FROM users) AS conversion_rate_pct,
    (SELECT ROUND(SUM(amount), 2) FROM transactions WHERE status = 'Completed') AS total_revenue,
    (SELECT ROUND(SUM(amount) / COUNT(DISTINCT user_id), 2) FROM transactions WHERE status = 'Completed') AS arppu,
    (SELECT ROUND(AVG(conversion_date - signup_date)) FROM users WHERE converted_to_paid = 1) AS avg_days_to_convert,
    (SELECT COUNT(*) FROM report_generations WHERE report_type = 'Full') AS full_reports_generated,
    (SELECT ROUND(AVG(match_score)) FROM report_generations WHERE report_type = 'Full') AS avg_match_score;
