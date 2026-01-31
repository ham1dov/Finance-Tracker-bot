import os
from fastapi import APIRouter, Depends, Query, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from .web_database import get_db
from datetime import date, timedelta
from utils.security import validate_init_data

router = APIRouter(prefix="/stats", tags=["Stats"])

async def get_current_user(x_telegram_init_data: str = Header(None)):
    if not x_telegram_init_data:
        raise HTTPException(status_code=401, detail="Missing Telegram Init Data")

    user_data = validate_init_data(x_telegram_init_data, os.getenv("BOT_TOKEN"))
    if not user_data:
        raise HTTPException(status_code=401, detail="Invalid Telegram Init Data")

    return user_data

@router.get("/summary")
async def monthly_summary(
    db: AsyncSession = Depends(get_db),
    user_data: dict = Depends(get_current_user)
):
    telegram_id = user_data.get('id')
    q = text("""
        SELECT
            (SELECT COALESCE(SUM(amount),0)
             FROM user_earnings
             WHERE user_id=:uid
               AND inserted_at >= date_trunc('month', now())) AS income,
            (SELECT COALESCE(SUM(amount),0)
             FROM user_expenses
             WHERE user_id=:uid
               AND inserted_at >= date_trunc('month', now())) AS expense,
            (SELECT currency FROM users WHERE telegram_id = :uid) AS currency
    """)
    r = (await db.execute(q, {"uid": telegram_id})).first()

    return {
        "income": float(r.income),
        "expense": float(r.expense),
        "result": float(r.income - r.expense),
        "currency": r.currency or "usd"
    }

@router.get("/trend")
async def trend(
    db: AsyncSession = Depends(get_db),
    user_data: dict = Depends(get_current_user)
):
    telegram_id = user_data.get('id')
    q = text("""
        WITH months AS (
            SELECT date_trunc('month', m) as m
            FROM generate_series(
                date_trunc('month', now()) - interval '11 months',
                date_trunc('month', now()),
                interval '1 month'
            ) m
        ),
        inc AS (
            SELECT date_trunc('month', inserted_at) as m, SUM(amount) as amount
            FROM user_earnings
            WHERE user_id = :uid
            GROUP BY 1
        ),
        exp AS (
            SELECT date_trunc('month', inserted_at) as m, SUM(amount) as amount
            FROM user_expenses
            WHERE user_id = :uid
            GROUP BY 1
        )
        SELECT
            to_char(months.m, 'Mon') as month,
            COALESCE(inc.amount, 0) as income,
            COALESCE(exp.amount, 0) as expense
        FROM months
        LEFT JOIN inc ON months.m = inc.m
        LEFT JOIN exp ON months.m = exp.m
        ORDER BY months.m
    """)
    rows = (await db.execute(q, {"uid": telegram_id})).mappings().all()
    return rows

@router.get("/expenses-pie")
async def expenses_pie(
        date_from: date = Query(...),
        date_to: date = Query(...),
        db: AsyncSession = Depends(get_db),
        user_data: dict = Depends(get_current_user)
):
    telegram_id = user_data.get('id')
    dt_plus_one = date_to + timedelta(days=1)
    q = text("""
        SELECT source, SUM(amount) total
        FROM user_expenses
        WHERE user_id = :uid
          AND inserted_at >= :df
          AND inserted_at < :dt
        GROUP BY source
        ORDER BY total DESC
    """)
    rows = (await db.execute(q, {
        "uid": telegram_id,
        "df": date_from,
        "dt": dt_plus_one
    })).mappings().all()
    return rows

@router.get("/income-pie")
async def income_pie(
        date_from: date = Query(...),
        date_to: date = Query(...),
        db: AsyncSession = Depends(get_db),
        user_data: dict = Depends(get_current_user)
):
    telegram_id = user_data.get('id')
    dt_plus_one = date_to + timedelta(days=1)
    q = text("""
        SELECT source, SUM(amount) total
        FROM user_earnings
        WHERE user_id = :uid
          AND inserted_at >= :df
          AND inserted_at < :dt
        GROUP BY source
        ORDER BY total DESC
    """)
    rows = (await db.execute(q, {
        "uid": telegram_id,
        "df": date_from,
        "dt": dt_plus_one
    })).mappings().all()
    return rows
