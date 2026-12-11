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

    if not request_id:

        return {
            "status": "error",
            "message": "Request ID is required"
        }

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

        with connection.transaction():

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
                    DO NOTHING

                    RETURNING
                        ticket_id,
                        employee_id,
                        subject,
                        description,
                        priority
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

                replayed = result is None

                if replayed:

                    cursor.execute(
                        """
                        SELECT
                            ticket_id,
                            employee_id,
                            subject,
                            description,
                            priority
                        FROM support_tickets
                        WHERE request_id = %s
                        """,
                        (request_id,)
                    )

                    result = cursor.fetchone()

                if not result:

                    return {
                        "status": "error",
                        "message": "Unable to retrieve ticket"
                    }

                if (
                    result["employee_id"] != employee_id
                    or result["subject"] != subject
                    or result["description"] != description
                    or result["priority"] != priority
                ):

                    return {
                        "status": "error",
                        "message": "Request ID conflict"
                    }

    return {
        "status": "success",
        "ticket_id": result["ticket_id"],
        "employee_id": result["employee_id"],
        "subject": result["subject"],
        "priority": result["priority"],
        "replayed": replayed,
        "message": (
            "Existing ticket returned"
            if replayed
            else "Support ticket created successfully"
        )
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