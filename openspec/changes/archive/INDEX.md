# Archived Changes

This directory contains completed changes that have been implemented and deployed.

## Archive Naming Convention

Format: `YYYY-MM-DD-[change-id]`

Example: `2026-01-13-add-auction-allocation-simulation`

---

## Archived Changes

### 2026-01-13: `add-auction-allocation-simulation`

**Status:** ✅ Complete and Released  
**Type:** New Feature (Lite MVP)

**Summary:** Offline simulation system for auction-based paid impressions allocation.

**Key Deliverables:**
- 11 Python modules (core implementation)
- 159 test functions (comprehensive test coverage)
- 8 demo scripts (integration validation)
- CLI interface with full documentation
- 4 input CSV schemas + 4 output CSV schemas
- Complete user documentation (README, GLOSSARY, config)

**Verification:**
- ✅ Deterministic output (all CSVs identical across runs)
- ✅ Supply conservation (48/48 buckets, delta = 0)
- ✅ Budget constraints (15/15 users, 0 violations)
- ✅ All acceptance criteria passed

**Implementation:** `simulator/`

**Documentation:**
- Quick Start: `2026-01-13-add-auction-allocation-simulation/QUICKSTART.md`
- Summary: `2026-01-13-add-auction-allocation-simulation/ARCHIVE_SUMMARY.md`
- Release Check: `2026-01-13-add-auction-allocation-simulation/RELEASE_CHECK.md`
- Full Proposal: `2026-01-13-add-auction-allocation-simulation/proposal.md`

---

## Archive Structure

Each archived change contains:
- `ARCHIVE_SUMMARY.md` - What works, how to run, known limits
- `QUICKSTART.md` - 60-second getting started guide
- `RELEASE_CHECK.md` - Full verification results
- `proposal.md` - Original proposal
- `design.md` - Technical design (if applicable)
- `tasks/` - Implementation task breakdown
- `specs/` - Spec deltas (ADDED/MODIFIED/REMOVED)
- Additional change-specific documentation

---

**Last Updated:** 2026-01-13
