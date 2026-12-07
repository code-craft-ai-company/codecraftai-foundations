# Design Document — Aspects

## Overview

`ccai.aspects.aspects.Aspects` is the root of the suite's aspects hierarchy. Domain packages
subclass it with keyword-only constructors that forward the base fields and add their own.

## Design Decisions

1. **Unchanged on the move** — the class and its import path are exactly what interfaces
   shipped, so no consumer changes.
2. **Root of one hierarchy** — the richer interop `Aspects` becomes a subclass (consolidation
   phase 4), ending the situation where two unrelated classes shared the name.
3. **`eq=False` and `Freezable`** — a default dataclass compares by field and sets `__hash__`
   to `None`, which would make every subclass unhashable and change interop semantics. Aspects
   objects are behaviour carriers checked against shared defaults, so identity equality is the
   right semantics. The base inherits `Freezable` so every subclass shares one freeze mechanism,
   but it never freezes itself: freezing must follow the most-derived class's last assignment.
   Leaf classes call `freeze()` at the end of `__init__`; defaults are `Aspects().freeze()`.

4. **Command aspects in foundations (D64, 1.5.0)** — `ActionPattern`, `LoggingPattern`, the
   `DEFAULT_*` constants, the command `Aspects`, `AspectsCmd`, `DEFAULT_ASPECTS` and
   `DEFAULT_CMD_ASPECTS` moved unchanged from `ccai.interop.aspects` to `ccai.aspects.aspectscmd`,
   and `ISystemContext` to `ccai.interfaces.isystemcontext`, so `codecraftai-protocol-ssh` can stop
   depending on interop. Interop re-exports the same objects. The command class keeps the name
   `Aspects` because the inherited dataclass `repr` prints the class name.
5. **Default logger hook** — interop defaulted `logger` to `getEnhancedLogger()` from xmodules,
   which foundations cannot import. `set_default_logger_factory` installs a process-wide factory
   (interop installs `getEnhancedLogger` at import); without one the root `logging.Logger` is used.
   Installing a factory also refreshes the logger of the two module defaults, which are created
   when foundations is imported, before any factory can be installed.

## Components and Interfaces

```
source/packages/ccai/aspects/__init__.py
source/packages/ccai/aspects/aspects.py       Aspects
source/packages/ccai/aspects/aspectscmd.py    ActionPattern, LoggingPattern, Aspects, AspectsCmd, defaults, logger hook
source/packages/ccai/interfaces/isystemcontext.py  ISystemContext
source/tests/ccai_tests/interfaces/test_aspects.py
source/tests/ccai_tests/interfaces/test_aspectscmd.py
source/tests/ccai_tests/interfaces/test_isystemcontext.py
```

## Testing Strategy

The existing tests cover defaults and overrides. Phase 4 adds a suite-level test in interop
asserting `issubclass(ccai.interop.aspects.Aspects, ccai.aspects.aspects.Aspects)`.
