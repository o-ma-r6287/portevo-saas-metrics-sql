import psycopg2
import random
from datetime import date, timedelta

random.seed(42)

conn = psycopg2.connect(dbname="portevo_metrics", user="omara-rahman", host="localhost", port=5432)
cur = conn.cursor()

# ── Constants ──────────────────────────────────────────────────────────────────
START_DATE = date(2025, 6, 23)
END_DATE   = date(2026, 6, 22)
DATE_RANGE = (END_DATE - START_DATE).days   # 364 days

CHANNELS        = ['Organic', 'Referral', 'LinkedIn', 'Email Campaign', 'Direct']
CHANNEL_WEIGHTS = [40, 20, 20, 15, 5]

USER_TYPES        = ['MPH Student', 'MPH Graduate', 'PH Professional', 'Career Changer']
USER_TYPE_WEIGHTS = [30, 35, 20, 15]

CONCENTRATIONS = [
    'Epidemiology', 'Biostatistics', 'Health Policy', 'Global Health',
    'Environmental Health', 'Community Health', 'Health Management',
    'Social & Behavioral Health',
]
CONC_WEIGHTS = [20, 12, 18, 10, 10, 12, 10, 8]

STATES = [
    'CA','NY','TX','FL','IL','PA','OH','GA','NC','MI',
    'WA','MA','AZ','CO','MN','MD','VA','OR','TN','MO',
    'WI','NJ','IN','SC','LA','KY','OK','CT','UT','IA',
]

JOB_TITLES = [
    'Epidemiologist', 'Biostatistician', 'Health Policy Analyst',
    'Public Health Analyst', 'Community Health Worker', 'Data Analyst',
    'Program Manager', 'Health Educator', 'Environmental Health Specialist',
    'Global Health Consultant', 'Healthcare Administrator', 'Research Coordinator',
]

# Referral and Email Campaign convert at 2x Organic; MPH Graduates convert at higher rates
CHANNEL_CONV = {
    'Organic':        0.07,
    'Referral':       0.15,   # ~2x Organic
    'LinkedIn':       0.08,
    'Email Campaign': 0.15,   # ~2x Organic
    'Direct':         0.08,
}
TYPE_MOD = {
    'MPH Student':     0.72,
    'MPH Graduate':    1.38,
    'PH Professional': 1.05,
    'Career Changer':  0.88,
}

SERVICE_PRICES = {
    'Full Report':       (19.00, 19.00),
    'Dashboard Service': (49.00, 149.00),
    'Data Cleaning':     (29.00,  99.00),
    'Documentation':     (29.00,  69.00),
}

def pick(choices, weights=None):
    return random.choices(choices, weights=weights, k=1)[0]

def clamp(d):
    return min(d, END_DATE)

# ── Seed 300 users ─────────────────────────────────────────────────────────────
all_users = []
for _ in range(300):
    channel  = pick(CHANNELS, CHANNEL_WEIGHTS)
    utype    = pick(USER_TYPES, USER_TYPE_WEIGHTS)
    conc     = pick(CONCENTRATIONS, CONC_WEIGHTS)
    state    = pick(STATES)
    signup   = START_DATE + timedelta(days=random.randint(0, DATE_RANGE - 1))

    p_conv    = CHANNEL_CONV[channel] * TYPE_MOD[utype]
    converted = int(random.random() < p_conv)

    conv_date = None
    if converted:
        days_remain = (END_DATE - signup).days
        if days_remain > 1:
            conv_date = signup + timedelta(days=random.randint(1, min(30, days_remain - 1)))
        else:
            converted = 0   # signed up too late to convert within window

    cur.execute(
        "INSERT INTO users (signup_date, acquisition_channel, user_type, concentration, "
        "state, converted_to_paid, conversion_date) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING user_id",
        (signup, channel, utype, conc, state, converted, conv_date),
    )
    uid = cur.fetchone()[0]
    all_users.append({'uid': uid, 'channel': channel, 'utype': utype,
                      'signup': signup, 'converted': converted, 'conv_date': conv_date})

# ── Mark top 20% of converted as high-value (revenue concentration) ────────────
converted_list = [u for u in all_users if u['converted']]
n_hv = max(1, round(len(converted_list) * 0.20))
hv_pool = converted_list[:]
random.shuffle(hv_pool)
high_value_ids = {u['uid'] for u in hv_pool[:n_hv]}

# ── Seed sessions, report_generations, transactions ───────────────────────────
for u in all_users:
    uid, signup, converted, conv_date = u['uid'], u['signup'], u['converted'], u['conv_date']
    is_hv     = uid in high_value_ids
    avail_days = (END_DATE - signup).days

    # ── Sessions ─────────────────────────────────────────────────────────────
    # Churn pattern: most unconverted drop off after 1-2 sessions
    if converted:
        n_sess = random.randint(4, 9) if is_hv else random.randint(2, 6)
    else:
        r = random.random()
        n_sess = 1 if r < 0.55 else (2 if r < 0.80 else random.randint(3, 5))

    spread = max(1, min(avail_days, 90))
    session_dates = sorted([clamp(signup + timedelta(days=random.randint(0, spread)))
                            for _ in range(n_sess)])

    # Index of the last session on or before conversion (for paywall flag)
    last_pre_conv_idx = -1
    if conv_date:
        pre = [i for i, sd in enumerate(session_dates) if sd <= conv_date]
        last_pre_conv_idx = pre[-1] if pre else -1

    for i, s_date in enumerate(session_dates):
        before_conv = (not conv_date) or (s_date <= conv_date)
        resumes_up  = random.randint(0, 2)
        jobs_viewed = random.randint(1, 10)
        previewed   = random.randint(0, 3) if before_conv else random.randint(0, 1)

        # Unconverted users who previewed are likely stuck at paywall
        # Converted users' last pre-conversion session marks the paywall hit
        if not converted and previewed > 0 and random.random() < 0.70:
            hit_pw = 1
        elif converted and i == last_pre_conv_idx:
            hit_pw = 1
        else:
            hit_pw = 0

        cur.execute(
            "INSERT INTO sessions (user_id, session_date, resumes_uploaded, jobs_viewed, "
            "reports_previewed, hit_paywall, session_duration_minutes) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (uid, s_date, resumes_up, jobs_viewed, previewed, hit_pw, random.randint(2, 45)),
        )

    # ── Report generations ────────────────────────────────────────────────────
    # Preview reports (all users) – users who preview 2+ before paywall convert at higher rates
    n_preview = random.randint(1, 3) if converted else random.randint(0, 2)

    for r in range(n_preview):
        if conv_date:
            max_offset = max(0, (conv_date - signup).days)
            r_date = clamp(signup + timedelta(days=random.randint(0, max_offset)))
        else:
            r_date = clamp(signup + timedelta(days=random.randint(0, max(1, avail_days))))

        is_trigger = converted and (r == n_preview - 1)

        cur.execute(
            "INSERT INTO report_generations (user_id, generated_date, job_title, match_score, "
            "report_type, triggered_conversion) VALUES (%s,%s,%s,%s,%s,%s)",
            (uid, r_date, pick(JOB_TITLES), random.randint(40, 90), 'Preview', int(is_trigger)),
        )

    # Full reports (converted users only, post-conversion)
    if converted and conv_date:
        n_full = random.randint(2, 5) if is_hv else random.randint(1, 2)
        days_after = (END_DATE - conv_date).days

        for _ in range(n_full):
            r_date = clamp(conv_date + timedelta(days=random.randint(0, max(0, days_after))))
            cur.execute(
                "INSERT INTO report_generations (user_id, generated_date, job_title, match_score, "
                "report_type, triggered_conversion) VALUES (%s,%s,%s,%s,%s,%s)",
                (uid, r_date, pick(JOB_TITLES), random.randint(55, 99), 'Full', 0),
            )

    # ── Transactions ──────────────────────────────────────────────────────────
    if converted and conv_date:
        # Every converted user pays $19 for their first Full Report
        cur.execute(
            "INSERT INTO transactions (user_id, transaction_date, amount, product, status) "
            "VALUES (%s,%s,%s,%s,%s)",
            (uid, conv_date, 19.00, 'Full Report', 'Completed'),
        )

        days_after = (END_DATE - conv_date).days

        if is_hv:
            # Top 20%: additional service + report purchases (revenue concentration)
            n_extra = random.randint(2, 4)
            for _ in range(n_extra):
                product = pick(
                    ['Full Report', 'Dashboard Service', 'Data Cleaning', 'Documentation'],
                    [25, 35, 25, 15],
                )
                lo, hi = SERVICE_PRICES[product]
                amount = 19.00 if product == 'Full Report' else round(random.uniform(lo, hi), 2)

                if days_after > 1:
                    t_date = clamp(conv_date + timedelta(days=random.randint(1, min(90, days_after))))
                else:
                    t_date = conv_date

                status = pick(['Completed', 'Refunded', 'Failed'], [88, 8, 4])
                cur.execute(
                    "INSERT INTO transactions (user_id, transaction_date, amount, product, status) "
                    "VALUES (%s,%s,%s,%s,%s)",
                    (uid, t_date, amount, product, status),
                )
        else:
            # Standard: 25% chance of one additional Full Report
            if random.random() < 0.25 and days_after > 7:
                t_date = clamp(conv_date + timedelta(days=random.randint(7, min(30, days_after))))
                status = 'Completed' if random.random() < 0.92 else 'Refunded'
                cur.execute(
                    "INSERT INTO transactions (user_id, transaction_date, amount, product, status) "
                    "VALUES (%s,%s,%s,%s,%s)",
                    (uid, t_date, 19.00, 'Full Report', status),
                )

conn.commit()
cur.close()
conn.close()
print("Done.")
