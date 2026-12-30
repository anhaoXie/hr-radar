# -*- coding: utf-8 -*-
"""薪资解析回归测试（pytest 风格、离线）。

运行：
    python -m pytest tests/test_textutil.py -q
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from radar.textutil import parse_salary


def test_cny_month_range():
    r = parse_salary("8-12K")
    assert r["unit"] == "month"
    assert r["currency"] == "CNY"
    assert (r["min"], r["max"]) == (8000.0, 12000.0)
    assert (r["month_min"], r["month_max"]) == (8000.0, 12000.0)


def test_daily_rate_converted_with_workdays():
    r = parse_salary("150-200/天")
    assert r["unit"] == "day"
    assert (r["month_min"], r["month_max"]) == (3262.5, 4350.0)


def test_hourly_english_per_hour():
    # 回归：旧实现不认 "per hour"，会把它当成年/月薪，金额原样 50-80
    r = parse_salary("$50 - $80 per hour")
    assert r["unit"] == "hour"
    assert (r["month_min"], r["month_max"]) == (8700.0, 13920.0)


def test_hourly_english_slash_hour():
    r = parse_salary("50-80 USD/hour")
    assert r["unit"] == "hour"
    assert (r["month_min"], r["month_max"]) == (8700.0, 13920.0)


def test_hourly_slash_hr():
    r = parse_salary("$50 - $80/hr")
    assert r["unit"] == "hour"


def test_hourly_chinese():
    r = parse_salary("120元/小时")
    assert r["unit"] == "hour"
    assert (r["month_min"], r["month_max"]) == (20880.0, 20880.0)


def test_monthly_english_per_month():
    r = parse_salary("8-12K per month")
    assert r["unit"] == "month"
    assert (r["min"], r["max"]) == (8000.0, 12000.0)


def test_annual_english_per_year():
    r = parse_salary("€60,000 - €80,000 per year")
    assert r["unit"] == "year"
    assert (r["month_min"], r["month_max"]) == (5000.0, 6666.67)


def test_annual_english_annually():
    r = parse_salary("$120,000 - $160,000 annually")
    assert r["unit"] == "year"
    assert (r["month_min"], r["month_max"]) == (10000.0, 13333.33)


def test_annual_chinese_wan_per_year():
    r = parse_salary("15-25万/年")
    assert r["unit"] == "year"
    assert (r["min"], r["max"]) == (150000.0, 250000.0)
    assert (r["month_min"], r["month_max"]) == (12500.0, 20833.33)


def test_month_chinese_wan_per_month():
    r = parse_salary("1.5-2万/月")
    assert r["unit"] == "month"
    assert (r["min"], r["max"]) == (15000.0, 20000.0)


def test_thirteen_months_is_recorded():
    r = parse_salary("8-12K·13薪")
    assert r["unit"] == "month"
    assert r["months_per_year"] == 13
    # 现有语义：month_min/max 是名义月薪，不按 13 薪折算（这里锁定当前行为）
    assert (r["month_min"], r["month_max"]) == (8000.0, 12000.0)


def test_negotiable():
    r = parse_salary("面议")
    assert r["negotiable"] is True
    assert r["min"] is None and r["max"] is None


def test_earlier_experience_range_is_not_mistaken_for_salary():
    # 回归：整段文本里先出现「3-5年经验」时，旧实现会把 3-5 当成年/月薪。
    for raw in ("3-5年经验，8-12K/月", "招聘10-20人，薪资 8-12K"):
        r = parse_salary(raw)
        assert r["unit"] == "month", raw
        assert (r["month_min"], r["month_max"]) == (8000.0, 12000.0), raw


def test_later_experience_range_does_not_override_salary():
    r = parse_salary("8-12K，3-5年经验")
    assert (r["min"], r["max"]) == (8000.0, 12000.0)
    assert (r["month_min"], r["month_max"]) == (8000.0, 12000.0)


def test_experience_range_does_not_beat_salary_with_daily_unit():
    # 两个区间都没有 K/万，只能靠紧随其后的「元/天」判断哪个才是薪资
    r = parse_salary("3-5年经验，300-500元/天")
    assert r["unit"] == "day"
    assert (r["min"], r["max"]) == (300.0, 500.0)


def test_usd_annual_without_unit_guessed_by_magnitude():
    r = parse_salary("$120,000 - $160,000")
    assert r["currency"] == "USD"
    assert r["unit"] == "year"


def test_reversed_range_is_normalized():
    r = parse_salary("12K-8K")
    assert (r["min"], r["max"]) == (8000.0, 12000.0)


def test_none_and_empty():
    assert parse_salary(None) is None
    assert parse_salary("") is None
    assert parse_salary(12345) is None


def test_annual_salary_with_thirteen_months_divides_by_thirteen():
    # 年薪是「一年总共发多少」：15-25万/年·13薪 只是把这笔钱分 13 次发，
    # 每月 150000/13，而不是 /12 再乘 13/12（旧公式会高估 17%）。
    r = parse_salary("15-25万/年·13薪")
    assert r["unit"] == "year"
    assert r["months_per_year"] == 13
    assert (r["month_min"], r["month_max"]) == (11538.46, 19230.77)


def test_annual_salary_without_extra_months_is_still_twelve():
    r = parse_salary("15-25万/年")
    assert r["months_per_year"] == 12
    assert (r["month_min"], r["month_max"]) == (12500.0, 20833.33)


def test_euro_salary_is_labelled_eur_not_usd():
    # 回归：旧实现把 € / £ 和 $ 一起都标成 USD，分析层按币种分组时欧元薪资
    # 就混进了 USD 桶。test_annual_english_per_year 只查了 unit 和月薪，从没查过 currency。
    r = parse_salary("€60,000 - €80,000 per year")
    assert r["currency"] == "EUR"
    assert (r["month_min"], r["month_max"]) == (5000.0, 6666.67)


def test_pound_salary_is_labelled_gbp():
    r = parse_salary("£45,000 per year")
    assert r["currency"] == "GBP"
    assert r["unit"] == "year"
    assert r["month_min"] == 3750.0


def test_euro_amount_without_unit_uses_year_like_usd():
    r = parse_salary("€60,000 - €80,000")
    assert r["currency"] == "EUR"
    assert r["unit"] == "year"