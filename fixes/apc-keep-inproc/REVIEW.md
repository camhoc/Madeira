# REVIEW apc-keep-inproc (laptop, written + compile-checked; not a second review)
- Only the drop path changes, and only when MADEIRA_APC_KEEP_INPROC=1, MADEIRA_APC_BUSY_QUEUE is on, and thread->alert_sync exists.
- Ordering: the server handles one request at a time, so the woken thread's next request is processed after queue_apc has put the APC on the queue.
- alert_sync is reset by thread_dequeue_apc once the user queue is empty, so the signal does not stay set after the APC runs.
- A non-alertable in-process wait is not woken (see README Risk). Not device-tested. Needs a second reader per the rules.
