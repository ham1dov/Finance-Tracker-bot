from typing import Literal, Union
import asyncpg
from utils.custom_functions import get_current_time
from config import DATABASE_URL_TG, CREATE_TABLES_PATH

class Database:
    def __init__(self):
        self.url = DATABASE_URL_TG
        self.pool = None

    async def connect(self):
        if self.pool is None:
            self.pool = await asyncpg.create_pool(self.url)

    async def execute(self, query: str, *args, fetch: bool = False, fetchval: bool = False, fetchrow: bool = False, execute: bool = False, executemany: bool = False):
        if self.pool is None:
            await self.connect()

        try:
            async with self.pool.acquire() as connection:
                if fetch:
                    return await connection.fetch(query, *args)
                elif fetchval:
                    return await connection.fetchval(query, *args)
                elif fetchrow:
                    return await connection.fetchrow(query, *args)
                elif execute:
                    return await connection.execute(query, *args)
                elif executemany:
                    return await connection.executemany(query, *args)
                else:
                    raise ValueError("One of fetch, fetchval, fetchrow, or execute must be specified")
        except asyncpg.exceptions.PostgresError as e:
            raise RuntimeError(f"Database query failed: {str(e)}")

    async def get_all_users(self):
        try:
            return await self.execute("SELECT * FROM users", fetch=True)
        except Exception as er:
            print('DATABASE ERROR: Error with fetching all users ---', str(er))

    async def create_tables(self):
        try:
            with open(CREATE_TABLES_PATH, 'r', encoding='utf-8') as f:
                sql_query = f.read()
            await self.execute(sql_query, execute=True)
        except Exception as er:
            print('DATABASE ERROR: Error with CREATING TABLES --- ', str(er))

    async def add_income(self, user_id:int, amount:Union[float, int], source:str, additional_info:str=None, currency:str=None):
        try:
            query = """
            INSERT INTO user_earnings(user_id, amount, currency, source, additional_info, inserted_at)
            VALUES($1, $2, $3, $4, $5, $6) RETURNING id
            """
            if not currency:
                currency = await self.execute("SELECT currency FROM users WHERE telegram_id = $1", user_id, fetchval=True)

            return await self.execute(query, user_id, amount, currency, source, additional_info, get_current_time(), fetchval=True)
        except Exception as er:
            print('DATABASE ERROR: Error with INSERTING DATA to user_earnings --- ', str(er))
            return None

    async def add_expense(self, user_id:int, amount:float, source:str, additional_info:str=None, currency:str=None):
        try:
            query = """
            INSERT INTO user_expenses(user_id, amount, currency, source, additional_info, inserted_at)
            VALUES($1, $2, $3, $4, $5, $6) RETURNING id
            """
            if not currency:
                currency = await self.execute("SELECT currency FROM users WHERE telegram_id = $1", user_id, fetchval=True)

            return await self.execute(query, user_id, amount, currency, source, additional_info, get_current_time(), fetchval=True)
        except Exception as er:
            print('DATABASE ERROR: Error with INSERTING DATA to user_expenses --- ', str(er))
            return None

    async def get_user(self, telegram_id:int):
        try:
            return await self.execute("SELECT * FROM users WHERE telegram_id = $1", telegram_id, fetchrow=True)
        except Exception as er:
            print('DATABASE ERROR: Error with fetching user info --- ', str(er))
            return None

    async def add_new_user(self, user_id:int, fullname:str,
                           sex:Literal['male', 'female'],
                           status:str,
                           language:Literal['uz', 'en', 'ru'],
                           currency:Literal['uzs', 'eur', 'usd', 'rub']):
        try:
            query = """INSERT INTO users(telegram_id, fullname, sex, social_status, language, currency)
            VALUES($1, $2, $3, $4, $5, $6)
            ON CONFLICT (telegram_id) DO NOTHING;"""
            await self.execute(query, user_id, fullname, sex, status, language, currency, execute=True)
        except Exception as er:
            print('DATABASE ERROR: Error with inserting new user to user table', str(er))

    async def delete_user(self, user_id:int):
        try:
            await self.execute("DELETE FROM users WHERE telegram_id = $1", user_id, execute=True)
            print(f"DATABASE SUCCESS: Deleting user [user_id = {user_id}] from table 'users' successfully")
        except Exception as er:
            print(f'DATABASE ERROR: Error with deleting user[user_id = {user_id}]', str(er))

    async def get_user_language(self, user_id:int):
        try:
            language = await self.execute("SELECT language FROM users WHERE telegram_id = $1", user_id, fetchval=True)
            print(f"DATABASE SUCCESS: Fetching user[{user_id}] language successfully")
            return language
        except Exception as er:
            print(f'DATABASE ERROR: Error with fetching user[{user_id}] language', str(er))
            return None

    async def set_income_additional_info(self, income_id:str, additional_info:str):
        try:
            await self.execute("UPDATE user_earnings SET additional_info = $1 WHERE id = $2", additional_info, income_id, execute=True)
            print(f'DATABASE SUCCESS: Additional info is set to income[{income_id}]')
        except Exception as er:
            print(f'DATABASE ERROR: Error with setting additional info to income[{income_id}] --- ', str(er))

    async def get_all_users_earnings(self):
        try:
            return await self.execute("SELECT * FROM user_earnings WHERE TRUE", fetch=True)
        except Exception as er:
            print('DATABASE ERROR: Error with fetching all users incomes --- ', str(er))

    async def get_all_users_expenses(self):
        try:
            return await self.execute("SELECT * FROM user_expenses WHERE TRUE", fetch=True)
        except Exception as er:
            print('DATABASE ERROR: Error with fetching all users expenses --- ', str(er))

db = Database()
