from app.database.database import pool


def find_employee(employee_id: str):

    employee_id = employee_id.strip().upper()

    with pool.connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    employee_id,
                    name,
                    department,
                    designation,
                    annual_leave_balance,
                    sick_leave_balance,
                    casual_leave_balance
                FROM employees
                WHERE employee_id = %s
                AND is_active = TRUE
                """,
                (employee_id,)
            )

            employee = cursor.fetchone()

    return employee
