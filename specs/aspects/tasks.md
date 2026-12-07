# Implementation Plan: Aspects

## Overview

Carry the minimal `Aspects` into foundations unchanged, then unify the hierarchy.

## Tasks

- [x] 1. Move Aspects
  - [x] 1.1 Import `ccai/aspects` with history from `codecraftai-interfaces`
    - _Requirements: 1.1, 1.2_

- [x] 2. Unify the hierarchy (phase 4 of the consolidation plan)
  - [x] 2.1 Make `ccai.interop.aspects.Aspects` and `AspectsCmd` subclass this class
    - _Requirements: 2.1, 2.2_
  - [x] 2.2 Subclass-relationship test in interop
    - _Requirements: 2.1_

- [x] 3. Move the command aspects and `ISystemContext` below interop (D64, 1.5.0)
  - [x] 3.1 `ccai/aspects/aspectscmd.py` and `ccai/interfaces/isystemcontext.py`
    - _Requirements: 3.1, 3.2, 3.4_
  - [x] 3.2 Process-wide default logger factory hook
    - _Requirements: 3.3_
  - [ ] 3.3 interop 1.8.0 re-exports the foundations objects and installs `getEnhancedLogger`
    - _Requirements: 3.1, 3.3_
