"""Batch streaming of tickets (requirement P8, generator part)."""


def stream_tickets(batch_size, fetch_batch):
    """Yield tickets one batch (a list) at a time.
    fetch_batch(limit, offset) must return a list of tickets. In Stage 3 it
    will run a SQL query; in tests it can read from a plain list.
    """
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1")

    offset = 0
    while True:
        batch = fetch_batch(batch_size, offset)
        if not batch:
            return
        yield batch
        if len(batch) < batch_size:
            return  # a short batch means there is nothing left
        offset += len(batch)
