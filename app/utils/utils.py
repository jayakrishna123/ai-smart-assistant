from langchain_core.messages import trim_messages


def get_recent_messages(messages):

    return trim_messages(
        messages,
        max_tokens=10,
        token_counter=len,
        strategy="last",
        start_on="human",
        include_system=False,
        allow_partial=False
    )