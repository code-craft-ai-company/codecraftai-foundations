.. _02-00-getting-started:

***************
Getting Started
***************

Installation
============

Other ``codecraftai-*`` packages depend on ``codecraftai-foundations``, which installs from PyPI:

.. code-block:: toml

    [project]
    dependencies = [
        "codecraftai-foundations>=1.0.0,<2.0.0",
    ]

For local development from a checkout:

.. code-block:: bash

    ./repository-setup/rehome-repository
    ./development/setup-environment
    .venv/bin/python-env -m unittest discover -s source/tests -p "test_*.py"

Raising a contextual error
==========================

.. code-block:: python

    from ccai.errors.exceptions import ConfigurationError

    raise ConfigurationError("The landscape file is missing a 'devices' section.")

HTTP errors carry the response
==============================

``raise_for_http_status`` raises the typed HTTP error for a status of 300 or above. Since 1.4.0 it takes
optional keyword-only ``headers`` and ``body``, and every error it raises has ``status_code``, ``headers``
and ``body`` attributes (``None`` when not given). Headers and body can hold tokens, so neither goes into
the message, ``str()`` or ``repr()``. An HTTP error constructed directly has the three attributes set to
``None``. ``retry_after_seconds`` reads ``Retry-After`` (seconds or an HTTP-date) from such an error; it
only reads the value, and whether to send again stays the caller's decision.

.. code-block:: python

    from ccai.errors.exceptions import HttpTooManyRequestsError
    from ccai.errors.raising import raise_for_http_status, retry_after_seconds

    try:
        raise_for_http_status(resp.status_code, resp.reason, url, headers=resp.headers, body=resp.content)
    except HttpTooManyRequestsError as err:
        wait_seconds = retry_after_seconds(err)    # None when the server did not say

Command runners: capabilities and secret arguments
==================================================

``ICommandRunner.run`` keeps the same signature. A runner declares extra features through an optional
``capabilities`` attribute or property holding a ``RunnerCapabilities``; ``runner_capabilities(runner)``
reads it and gives every flag ``False`` for a runner that declares nothing (or declares something of the
wrong type). Each flag promises:

- ``private_stdin``: ``stdin`` reaches the command's standard input and never appears in argv, a process
  list or a log.
- ``binary_stdin``: ``stdin`` may be ``bytes``, and ``capture_bytes=True`` fills ``RunResult.stdout_bytes``.
- ``streaming_output``: ``stream_output=True`` makes ``on_output``/``on_error`` receive chunks as they arrive.
- ``secret_args``: ``SecretArg`` argv elements are redacted in every log line.

Pass ``capture_bytes``, ``stream_output`` or ``bytes`` stdin ONLY when the runner declares the matching
flag; otherwise keep the plain path. A runner that declares a flag accepts the matching keyword with a
``False`` default.

``SecretArg`` is a ``str`` subclass. It compares, hashes and passes to ``subprocess`` like its value, and
``str()`` returns the value (``subprocess`` and ``shlex`` need it), but ``repr()`` hides it.
``redact_argv(args)`` returns a copy of argv with each ``SecretArg`` replaced by ``"***"``; runners build
their log lines from it. Wrap the whole element (``SecretArg("--password=" + pw)``): concatenating a
``SecretArg`` into another string gives a plain ``str``.

.. code-block:: python

    from ccai.interfaces.icommandrunner import SecretArg, redact_argv, runner_capabilities

    args = ["vmrun", "-gu", user, "-gp", SecretArg(password), "listProcessesInGuest", vmx]
    logger.info("running: %s", " ".join(redact_argv(args)))

    run_kwargs = {}
    if runner_capabilities(runner).binary_stdin:
        run_kwargs["capture_bytes"] = True
    result = runner.run(args, **run_kwargs)

File operators that read and write bytes implement ``ccai.interfaces.ibinaryfileoperator.IBinaryFileOperator``
(``read_bytes``, ``write_bytes``, with the same ``elevated`` keyword). ``IFileOperator`` is unchanged.
``IBinaryFileOperator`` is ``runtime_checkable``, so callers can test ``isinstance(operator,
IBinaryFileOperator)`` and keep their text path otherwise.

Schema fields with a wire name
==============================

A ``SchemaObject`` field whose serialized key is not a usable Python name declares ``wire_name``.
``to_dict`` emits that key, and ``from_dict`` reads it, falling back to the Python name so dictionaries
keyed by attribute name still load (when both keys are present the wire key wins).

.. code-block:: python

    from ccai.interfaces.schemafield import Field
    from ccai.interfaces.schemaobject import SchemaObject

    class Branch(SchemaObject):
        name = Field(str, required=True)
        links = Field(dict, required=True, wire_name="_links")

    branch = Branch.from_dict({"name": "main", "_links": {"html": "..."}})
    branch.links                # {"html": "..."}
    branch.to_dict()            # {"name": "main", "_links": {"html": "..."}}

Waiting for a condition
=======================

.. code-block:: python

    from ccai.waiting import WaitContext, wait_for_it

    def service_is_up(wctx: WaitContext):
        up = check_service()
        if not up and wctx.final_attempt:
            raise wctx.create_timeout("the service to answer on port 9040")
        return up

    wait_for_it(service_is_up, interval=0.5, timeout=30)

Deriving a domain aspects class
===============================

.. code-block:: python

    from ccai.aspects.aspects import Aspects

    class AspectsMyService(Aspects):
        def __init__(self, *, request_timeout: float = 30.0, **base):
            super().__init__(**base)
            self.request_timeout = request_timeout

Freezing a shared constant
==========================

.. code-block:: python

    from ccai.bases.freezable import Freezable

    class Settings(Freezable):
        def __init__(self, retries: int):
            super().__init__()
            self.retries = retries
            self.freeze()

    DEFAULT_SETTINGS = Settings(retries=3)
    DEFAULT_SETTINGS.retries = 5   # raises AttributeError
