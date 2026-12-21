# Host-owned audit logging

The two audit helpers in [0.3.13](RELEASE_0.3.13.md) and
[0.3.14](RELEASE_0.3.14.md) forward requests to the host's
[`AbstractMemory`](../shunollo_core/memory/base.py) implementation.
Supply it with the keyword argument `memory` on every call.

This example checks the interface using a test double. It performs no I/O.

```python
from unittest.mock import create_autospec

from shunollo_core.feedback.audit_log import get_recent_audit_logs, write_audit_log
from shunollo_core.memory.base import AbstractMemory

host = create_autospec(AbstractMemory, instance=True, spec_set=True)
host.get_audit_logs.return_value = [{"action": "sample_saved", "details": "s-7"}]

write_audit_log("sample_saved", "s-7", memory=host)
host.log_audit.assert_called_once_with("sample_saved", "s-7")

records = get_recent_audit_logs(memory=host)
host.get_audit_logs.assert_called_once_with(limit=100)
assert records == [{"action": "sample_saved", "details": "s-7"}]
```

The host decides what to save, in what order and for how long. The read
helper passes the limit through and returns the host's records. The
default limit is 100. The caller sees any storage exception. Access
control, transaction boundaries and tamper resistance depend on the host.

Use a real adapter and restart it before testing durable retention. The
optional `shunollo_runtime.audit.SQLiteAuditMiddleware` records transport
observations separately. These helpers do not configure a database or
migrate any existing records.
