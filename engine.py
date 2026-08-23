import pandas as pd

REQUIRED = ['week','city','MAU','orders','OPU','ARPU','revenue','revenue_plan','promo_spend','new_customers','repeat_customers']

def validate(df):
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f'Missing columns: {missing}')
    out = df.copy()
    out['calc_orders'] = (out.MAU * out.OPU).round().astype(int)
    out['calc_revenue'] = (out.MAU * out.ARPU).round().astype(int)
    out['order_check_diff'] = out.orders - out.calc_orders
    out['revenue_check_diff'] = out.revenue - out.calc_revenue
    return out

def analyze(df):
    d = validate(df)
    d['revenue_variance'] = d.revenue - d.revenue_plan
    d['revenue_variance_pct'] = d.revenue_variance / d.revenue_plan * 100
    d['mau_wow_pct'] = d.MAU.pct_change() * 100
    d['opu_wow_pct'] = d.OPU.pct_change() * 100
    d['arpu_wow_pct'] = d.ARPU.pct_change() * 100
    d['promo_wow_pct'] = d.promo_spend.pct_change() * 100
    d['new_customer_wow_pct'] = d.new_customers.pct_change() * 100
    d['repeat_customer_wow_pct'] = d.repeat_customers.pct_change() * 100

    latest = d.iloc[-1]
    prev = d.iloc[-2]

    signals = []
    if latest.revenue_variance_pct <= -7:
        severity = 'Critical'
    elif latest.revenue_variance_pct <= -3:
        severity = 'Concern'
    elif latest.revenue_variance_pct < 0:
        severity = 'Watch'
    else:
        severity = 'Healthy'

    # Deterministic business signals, not AI guesses.
    if latest.MAU < d.MAU.max() and latest.new_customers < d.new_customers.max():
        signals.append('Customer growth pressure: MAU and new customers are below their recent peaks.')
    if latest.ARPU < d.ARPU.iloc[0] and latest.promo_spend > d.promo_spend.iloc[0] * 1.5:
        signals.append('Monetisation pressure: ARPU has declined while promo spend is materially higher.')
    if latest.repeat_customers < d.repeat_customers.iloc[0] * 0.96:
        signals.append('Retention pressure: repeat customers have declined materially from the starting level.')
    if latest.OPU < d.OPU.iloc[0] * 0.99:
        signals.append('Frequency pressure: OPU is below the starting level.')

    # Simple driver movement from first to latest week.
    driver_changes = {
        'MAU': (latest.MAU / d.MAU.iloc[0] - 1) * 100,
        'OPU': (latest.OPU / d.OPU.iloc[0] - 1) * 100,
        'ARPU': (latest.ARPU / d.ARPU.iloc[0] - 1) * 100,
    }
    primary = min(driver_changes, key=driver_changes.get)
    primary_change = driver_changes[primary]

    if primary == 'ARPU':
        action = 'Review promotion design and target offers toward high-value/lapsed customers rather than broad discounting.'
        owner = 'Growth + CRM/Commercial'
        metric = 'ARPU and incremental revenue per promo AED'
    elif primary == 'MAU':
        action = 'Prioritise targeted acquisition and reactivation campaigns for high-value customer segments.'
        owner = 'Growth + Marketing/CRM'
        metric = 'MAU growth and incremental revenue'
    else:
        action = 'Test lifecycle interventions that increase ordering frequency among active customers.'
        owner = 'Growth + Product/CRM'
        metric = 'OPU and incremental orders per active user'

    return {
        'data': d,
        'latest': latest,
        'severity': severity,
        'signals': signals,
        'driver_changes': driver_changes,
        'primary_driver': primary,
        'primary_change': primary_change,
        'recommended_action': action,
        'owner': owner,
        'success_metric': metric,
    }

def build_llm_prompt(result):
    x = result['latest']
    return f'''You are a Growth Manager analyst for a fictional Dubai food-delivery company called DashEats.\n\nWrite a senior-management Decision Brief using ONLY the verified facts below. Do not invent causes, numbers, or data.\n\nLatest week: Week {int(x.week)}\nRevenue: AED {x.revenue:,.0f}\nRevenue plan: AED {x.revenue_plan:,.0f}\nRevenue variance: {x.revenue_variance_pct:.1f}%\nMAU: {x.MAU:,.0f}\nOPU: {x.OPU:.3f}\nARPU: AED {x.ARPU:.2f}\nPromo spend: AED {x.promo_spend:,.0f}\nNew customers: {x.new_customers:,.0f}\nRepeat customers: {x.repeat_customers:,.0f}\n\nVerified signals:\n- ''' + '\n- '.join(result['signals']) + f'''\n\nDriver movement from Week 1 to Week {int(x.week)}:\n- MAU: {result['driver_changes']['MAU']:.1f}%\n- OPU: {result['driver_changes']['OPU']:.1f}%\n- ARPU: {result['driver_changes']['ARPU']:.1f}%\n\nReturn exactly:\n1. Revenue performance (1 sentence)\n2. Three key takeaways (bullets)\n3. One recommended action\n4. Owner\n5. Success metric\nKeep it concise and decision-oriented.'''
