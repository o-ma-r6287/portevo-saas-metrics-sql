-- Portevo SaaS Metrics – Database Schema

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    signup_date DATE NOT NULL,
    acquisition_channel TEXT NOT NULL,  -- 'Organic', 'Referral', 'LinkedIn', 'Email Campaign', 'Direct'
    user_type TEXT NOT NULL,            -- 'MPH Student', 'MPH Graduate', 'PH Professional', 'Career Changer'
    concentration TEXT NOT NULL,
    state TEXT NOT NULL,
    converted_to_paid INTEGER NOT NULL DEFAULT 0,
    conversion_date DATE
);

CREATE TABLE sessions (
    session_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    session_date DATE NOT NULL,
    resumes_uploaded INTEGER NOT NULL DEFAULT 0,
    jobs_viewed INTEGER NOT NULL DEFAULT 0,
    reports_previewed INTEGER NOT NULL DEFAULT 0,
    hit_paywall INTEGER NOT NULL DEFAULT 0,
    session_duration_minutes INTEGER NOT NULL
);

CREATE TABLE transactions (
    transaction_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    transaction_date DATE NOT NULL,
    amount NUMERIC(6,2) NOT NULL,
    product TEXT NOT NULL,   -- 'Full Report', 'Dashboard Service', 'Data Cleaning', 'Documentation'
    status TEXT NOT NULL     -- 'Completed', 'Refunded', 'Failed'
);

CREATE TABLE report_generations (
    report_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    generated_date DATE NOT NULL,
    job_title TEXT NOT NULL,
    match_score INTEGER NOT NULL,  -- 0-100
    report_type TEXT NOT NULL,     -- 'Preview', 'Full'
    triggered_conversion INTEGER NOT NULL DEFAULT 0
);
