from app.database.database import pool
from app.services.employee_service import find_employee


def create_ticket(
    employee_id: str,
    subject: str,
    description: str,
    priority: str = "medium",
    request_id: str | None = None
):

    employee_id = employee_id.strip().upper()
    priority = priority.strip().lower()
    subject = subject.strip()
    description = description.strip()

    if not find_employee(employee_id):
        return {
            "status": "error",
            "message": "Employee not found"
        }

    if priority not in ["low", "medium", "high"]:
        return {
            "status": "error",
            "message": "Invalid priority"
        }

    if not subject or len(subject) > 200:
        return {
            "status": "error",
            "message": "Invalid ticket subject"
        }

    if not description:
        return {
            "status": "error",
            "message": "Description is required"
        }

    with pool.connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO support_tickets (
                    employee_id,
                    subject,
                    description,
                    priority,
                    request_id
                )
                VALUES (%s, %s, %s, %s, %s)

                ON CONFLICT (request_id)
                DO UPDATE SET
                    request_id = EXCLUDED.request_id

                RETURNING ticket_id
                """,
                (
                    employee_id,
                    subject,
                    description,
                    priority,
                    request_id
                )
            )
         
            result = cursor.fetchone()

    return {
        "status": "success",
        "ticket_id": result["ticket_id"],
        "employee_id": employee_id,
        "subject": subject,
        "priority": priority,
        "message": "Support ticket created successfully"
    }

def get_ticket(ticket_id: int):

    with pool.connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT *
                FROM support_tickets
                WHERE ticket_id = %s
                """,
                (ticket_id,)
            )

            result = cursor.fetchone()

    if not result:
        return {
            "status": "error",
            "message": "Ticket not found"
        }

    result["created_at"] = (
        result["created_at"].isoformat()
    )

    return {
        "status": "success",
        "ticket": result
    }