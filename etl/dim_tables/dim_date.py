import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from connections import target_engine


def extract():
    dates = pd.date_range(start='2013-01-01', end='2016-12-31', freq='D')
    df = pd.DataFrame({'full_date': dates})
    return df


def transform(df):
    df['date_key']    = (df['full_date'].dt.year * 10000
                         + df['full_date'].dt.month * 100
                         + df['full_date'].dt.day)
    df['year']        = df['full_date'].dt.year
    df['quarter']     = df['full_date'].dt.quarter
    df['month']       = df['full_date'].dt.month
    df['month_name']  = df['full_date'].dt.strftime('%B')
    df['week']        = df['full_date'].dt.isocalendar().week.astype(int)
    df['day']         = df['full_date'].dt.day
    df['day_of_week'] = df['full_date'].dt.dayofweek + 1  # 1=Mon, 7=Sun
    df['day_name']    = df['full_date'].dt.strftime('%A')
    df['is_weekend']  = (df['day_of_week'] >= 6).astype(int)
    df['is_holiday']  = 0
    df['full_date']   = df['full_date'].dt.date

    df = df[['date_key', 'full_date', 'year', 'quarter', 'month', 'month_name',
             'week', 'day', 'day_of_week', 'day_name', 'is_weekend', 'is_holiday']]
    return df


def load(df):
    df.to_sql('dim_date', target_engine, if_exists='append', index=False)
    print(f"dim_date: loaded {len(df)} rows")
